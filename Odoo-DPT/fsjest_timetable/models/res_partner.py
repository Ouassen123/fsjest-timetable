from datetime import timedelta

from odoo import api, fields, models
from odoo.exceptions import ValidationError


class ResPartner(models.Model):
    _inherit = "res.partner"

    fsjest_is_teacher = fields.Boolean(string="FSJEST Teacher")
    fsjest_is_student = fields.Boolean(string="FSJEST Student")

    is_teacher = fields.Boolean(
        related="fsjest_is_teacher",
        readonly=False,
        store=True,
        string="Is Teacher",
    )

    teacher_status = fields.Selection(
        [
            ("titulaire", "Titulaire"),
            ("vacataire", "Vacataire"),
        ],
        index=True,
    )
    department_id = fields.Many2one("fsjest.department", ondelete="restrict", index=True)
    weekly_quota = fields.Integer()

    academic_element_ids = fields.Many2many(
        comodel_name="fsjest.academic_element",
        relation="fsjest_teacher_element_rel",
        column1="partner_id",
        column2="element_id",
        string="Academic Elements",
    )

    teacher_module_ids = fields.One2many(
        "fsjest.teacher_module",
        "teacher_id",
        string="Modules",
    )

    allowed_curriculum_line_ids = fields.Many2many(
        comodel_name="fsjest.curriculum_line",
        relation="fsjest_teacher_curriculum_line_rel",
        column1="partner_id",
        column2="curriculum_line_id",
        string="Modules (Curriculum)",
    )

    @api.onchange("department_id")
    def _onchange_department_id_allowed_curriculum_lines(self):
        dom = [("scope", "=", "license")]
        if self.department_id:
            dom.append(("program_id.department_id", "=", self.department_id.id))
        return {"domain": {"allowed_curriculum_line_ids": dom}}

    planned_hours = fields.Float(compute="_compute_teacher_workload")
    remaining_hours = fields.Float(compute="_compute_teacher_workload")

    fsjest_group_ids = fields.Many2many(
        comodel_name="fsjest.group",
        relation="fsjest_group_student_rel",
        column1="partner_id",
        column2="group_id",
        string="FSJEST Groups",
    )

    @api.constrains("teacher_module_ids", "academic_element_ids", "fsjest_is_teacher")
    def _check_module_limit(self):
        for rec in self:
            if not rec.fsjest_is_teacher:
                continue

            elements = rec.teacher_module_ids.mapped("element_id") | rec.academic_element_ids
            if not elements:
                continue

            counts = {}
            for element in elements:
                program = element.program_id
                if not program:
                    continue
                counts[program.id] = counts.get(program.id, 0) + 1

            if not counts:
                continue

            exceeding = [
                self.env["fsjest.program"].browse(pid).display_name
                for pid, cnt in counts.items()
                if cnt > 3
            ]
            if exceeding:
                raise ValidationError(
                    "Limite de modules dépassée : un prof ne peut pas enseigner plus de 3 modules au sein d'une même filière (%s)."
                    % ", ".join(exceeding)
                )

    @api.depends("weekly_quota")
    def _compute_teacher_workload(self):
        SessionPublished = self.env["fsjest.session_published"]

        today = fields.Date.context_today(self)
        week_start = today - timedelta(days=today.weekday())
        week_end = week_start + timedelta(days=6)

        totals = {pid: 0.0 for pid in self.ids}
        teacher_partners = self.filtered(lambda p: p.fsjest_is_teacher)

        if teacher_partners:
            domain_base = [
                ("teacher_ids", "in", teacher_partners.ids),
                ("state", "!=", "cancelled"),
            ]

            sessions = SessionPublished.search(domain_base + [("planning_mode", "=", "pattern")])
            sessions |= SessionPublished.search(
                domain_base
                + [
                    ("planning_mode", "=", "dated"),
                    ("date", ">=", week_start),
                    ("date", "<=", week_end),
                ]
            )

            for s in sessions:
                duration_hours = float(s.slot_id.duration_minutes or 0) / 60.0
                if not duration_hours:
                    continue
                for t in s.teacher_ids:
                    if t.id in totals:
                        totals[t.id] += duration_hours

        for rec in self:
            planned = float(totals.get(rec.id, 0.0))
            rec.planned_hours = planned
            quota = float(rec.weekly_quota or 0)
            rec.remaining_hours = quota - planned

