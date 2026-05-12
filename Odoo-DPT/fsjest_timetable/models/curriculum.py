from odoo import api, fields, models
from odoo.exceptions import ValidationError


class FsjestCurriculumLine(models.Model):
    _name = "fsjest.curriculum_line"
    _description = "FSJEST Curriculum Line"

    code = fields.Char(index=True)
    name = fields.Char(required=True, index=True)

    scope = fields.Selection(
        [("license", "Licence"), ("master", "Master")],
        required=True,
        default="license",
        index=True,
    )

    program_id = fields.Many2one(
        "fsjest.program",
        ondelete="cascade",
        index=True,
    )
    department_id = fields.Many2one(
        related="program_id.department_id",
        store=True,
        index=True,
        readonly=True,
    )
    master_id = fields.Many2one(
        "fsjest.master",
        ondelete="cascade",
        index=True,
    )
    semester_id = fields.Many2one(
        "fsjest.semester",
        required=True,
        ondelete="restrict",
        index=True,
    )

    hours_course = fields.Float(string="Cours", default=0.0)
    hours_td = fields.Float(string="Travaux Dirigés", default=0.0)
    hours_eval = fields.Float(string="Évaluation des connaissances", default=0.0)

    hours_total = fields.Float(compute="_compute_hours_total", store=True)

    assignment_ids = fields.One2many(
        "fsjest.teaching_assignment",
        "curriculum_line_id",
        string="Assignments",
    )

    _sql_constraints = [
        (
            "uniq_curriculum_line",
            "unique(program_id, semester_id, code)",
            "This discipline already exists for this program and semester.",
        )
    ]

    @api.model
    def name_search(self, name="", args=None, operator="ilike", limit=100):
        args = list(args or [])

        scope = self.env.context.get("fsjest_scope")
        if scope:
            args.append(("scope", "=", scope))

        dept_id = self.env.context.get("fsjest_department_id")
        if dept_id:
            args.append(("department_id", "=", dept_id))

        return super().name_search(name=name, args=args, operator=operator, limit=limit)

    @api.constrains("scope", "program_id", "master_id")
    def _check_scope_target(self):
        for rec in self:
            if rec.scope == "license" and not rec.program_id:
                raise ValidationError("Program is required for Licence curriculum lines.")
            if rec.scope == "master" and not rec.master_id:
                raise ValidationError("Master is required for Master curriculum lines.")

    @api.constrains("scope", "program_id", "master_id", "semester_id", "code", "name")
    def _check_duplicate_curriculum_line(self):
        for rec in self:
            if not rec.semester_id or not rec.code:
                continue
            dom = [
                ("id", "!=", rec.id),
                ("scope", "=", rec.scope),
                ("semester_id", "=", rec.semester_id.id),
                ("code", "=", rec.code),
            ]
            if rec.scope == "license" and rec.program_id:
                dom.append(("program_id", "=", rec.program_id.id))
            elif rec.scope == "master" and rec.master_id:
                dom.append(("master_id", "=", rec.master_id.id))
            else:
                continue
            if self.search_count(dom):
                raise ValidationError("This discipline already exists for this target and semester.")

    @api.depends("hours_course", "hours_td", "hours_eval")
    def _compute_hours_total(self):
        for rec in self:
            rec.hours_total = (rec.hours_course or 0.0) + (rec.hours_td or 0.0) + (rec.hours_eval or 0.0)


class FsjestTeachingAssignment(models.Model):
    _name = "fsjest.teaching_assignment"
    _description = "FSJEST Teaching Assignment"

    curriculum_line_id = fields.Many2one(
        "fsjest.curriculum_line",
        required=True,
        ondelete="cascade",
        index=True,
    )
    scope = fields.Selection(related="curriculum_line_id.scope", store=True, index=True)
    program_id = fields.Many2one(related="curriculum_line_id.program_id", store=True, index=True)
    master_id = fields.Many2one(related="curriculum_line_id.master_id", store=True, index=True)
    semester_id = fields.Many2one(related="curriculum_line_id.semester_id", store=True, index=True)

    teacher_id = fields.Many2one(
        "res.partner",
        required=True,
        ondelete="restrict",
        index=True,
        domain=[("fsjest_is_teacher", "=", True)],
    )

    @api.constrains("teacher_id", "curriculum_line_id")
    def _check_teacher_allowed_for_curriculum_line(self):
        for rec in self:
            if not rec.teacher_id or not rec.curriculum_line_id:
                continue

            allowed = rec.teacher_id.allowed_curriculum_line_ids
            if rec.curriculum_line_id not in allowed:
                raise ValidationError(
                    "Teacher is not allowed for this module. Configure 'Modules (Curriculum)' on the teacher profile."
                )

    @api.onchange("curriculum_line_id")
    def _onchange_curriculum_line_id(self):
        if not self.curriculum_line_id:
            return {"domain": {"teacher_id": [("fsjest_is_teacher", "=", True)]}}
        return {
            "domain": {
                "teacher_id": [
                    ("fsjest_is_teacher", "=", True),
                    ("allowed_curriculum_line_ids", "in", [self.curriculum_line_id.id]),
                ]
            }
        }

    share = fields.Float(string="Share %", required=True, default=100.0)

    hours_course = fields.Float(compute="_compute_hours", store=True)
    hours_td = fields.Float(compute="_compute_hours", store=True)
    hours_eval = fields.Float(compute="_compute_hours", store=True)
    hours_total = fields.Float(compute="_compute_hours", store=True)

    _sql_constraints = [
        (
            "uniq_assignment",
            "unique(curriculum_line_id, teacher_id)",
            "This teacher is already assigned to this discipline.",
        )
    ]

    @api.constrains("share")
    def _check_share(self):
        for rec in self:
            if rec.share <= 0.0 or rec.share > 100.0:
                raise ValidationError("Share must be between 0 and 100.")

    @api.depends(
        "share",
        "curriculum_line_id.hours_course",
        "curriculum_line_id.hours_td",
        "curriculum_line_id.hours_eval",
    )
    def _compute_hours(self):
        for rec in self:
            ratio = (rec.share or 0.0) / 100.0
            course = (rec.curriculum_line_id.hours_course or 0.0) * ratio
            td = (rec.curriculum_line_id.hours_td or 0.0) * ratio
            ev = (rec.curriculum_line_id.hours_eval or 0.0) * ratio
            rec.hours_course = course
            rec.hours_td = td
            rec.hours_eval = ev
            rec.hours_total = course + td + ev


class FsjestTeacherRate(models.Model):
    _name = "fsjest.teacher_rate"
    _description = "FSJEST Teacher Rate"

    teaching_type = fields.Selection(
        [("course", "Cours"), ("td", "Travaux Dirigés")],
        required=True,
        index=True,
    )

    teacher_id = fields.Many2one(
        "res.partner",
        ondelete="cascade",
        index=True,
        domain=[("fsjest_is_teacher", "=", True)],
    )
    teacher_status = fields.Selection(
        [("titulaire", "Titulaire"), ("vacataire", "Vacataire")],
        index=True,
    )

    rate = fields.Float(required=True)
    active = fields.Boolean(default=True, index=True)

    _sql_constraints = [
        (
            "uniq_teacher_rate",
            "unique(teacher_id, teacher_status, teaching_type)",
            "A rate already exists for this combination.",
        )
    ]

    @api.constrains("teacher_id", "teacher_status")
    def _check_target(self):
        for rec in self:
            if not rec.teacher_id and not rec.teacher_status:
                raise ValidationError("You must set either a Teacher or a Teacher Status.")

    @api.constrains("teacher_id", "teacher_status", "teaching_type", "active")
    def _check_unique_active_rate(self):
        for rec in self:
            if not rec.active:
                continue
            if rec.teacher_id:
                dup = self.search(
                    [
                        ("id", "!=", rec.id),
                        ("active", "=", True),
                        ("teaching_type", "=", rec.teaching_type),
                        ("teacher_id", "=", rec.teacher_id.id),
                    ],
                    limit=1,
                )
                if dup:
                    raise ValidationError("An active teacher-specific rate already exists for this teaching type.")
            else:
                dup = self.search(
                    [
                        ("id", "!=", rec.id),
                        ("active", "=", True),
                        ("teaching_type", "=", rec.teaching_type),
                        ("teacher_id", "=", False),
                        ("teacher_status", "=", rec.teacher_status),
                    ],
                    limit=1,
                )
                if dup:
                    raise ValidationError("An active status-based rate already exists for this teaching type.")
