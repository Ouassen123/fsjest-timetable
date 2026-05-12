from odoo import api, fields, models


class FsjestTeacherPaymentWizard(models.TransientModel):
    _name = "fsjest.teacher_payment_wizard"
    _description = "FSJEST Teacher Payment Wizard"

    scope = fields.Selection(
        [("license", "Licence"), ("master", "Master")],
        required=True,
        default="license",
        index=True,
    )

    program_id = fields.Many2one(
        "fsjest.program",
        ondelete="restrict",
    )
    master_id = fields.Many2one(
        "fsjest.master",
        ondelete="restrict",
    )
    semester_id = fields.Many2one(
        "fsjest.semester",
        required=True,
        ondelete="restrict",
    )
    department_id = fields.Many2one(
        "fsjest.department",
        ondelete="restrict",
        string="Department (optional)",
    )

    line_ids = fields.One2many(
        "fsjest.teacher_payment_line",
        "wizard_id",
        string="Lines",
    )

    total_amount = fields.Float(compute="_compute_totals")

    @api.depends("line_ids.amount_total")
    def _compute_totals(self):
        for wiz in self:
            wiz.total_amount = sum(wiz.line_ids.mapped("amount_total"))

    def _get_rate(self, teacher, teaching_type):
        Rate = self.env["fsjest.teacher_rate"].sudo()
        rate = Rate.search(
            [
                ("active", "=", True),
                ("teaching_type", "=", teaching_type),
                ("teacher_id", "=", teacher.id),
            ],
            limit=1,
        )
        if rate:
            return rate.rate
        if teacher.teacher_status:
            rate = Rate.search(
                [
                    ("active", "=", True),
                    ("teaching_type", "=", teaching_type),
                    ("teacher_status", "=", teacher.teacher_status),
                    ("teacher_id", "=", False),
                ],
                limit=1,
            )
            if rate:
                return rate.rate
        return 0.0

    def action_generate(self):
        self.ensure_one()
        self.line_ids.unlink()

        if self.scope == "license" and not self.program_id:
            return
        if self.scope == "master" and not self.master_id:
            return

        Assignment = self.env["fsjest.teaching_assignment"].sudo()
        domain = [
            ("curriculum_line_id.scope", "=", self.scope),
            ("curriculum_line_id.semester_id", "=", self.semester_id.id),
        ]
        if self.scope == "license":
            domain.append(("curriculum_line_id.program_id", "=", self.program_id.id))
        else:
            domain.append(("curriculum_line_id.master_id", "=", self.master_id.id))
        if self.department_id:
            domain.append(("teacher_id.department_id", "=", self.department_id.id))

        assignments = Assignment.search(domain)
        if not assignments:
            return {
                "type": "ir.actions.client",
                "tag": "display_notification",
                "params": {
                    "title": "No payment lines generated",
                    "message": "No teaching assignments found for the selected scope/program/master and semester.",
                    "sticky": False,
                },
            }

        totals = {}
        for a in assignments:
            t = a.teacher_id
            if not t:
                continue
            if t.id not in totals:
                totals[t.id] = {
                    "teacher": t,
                    "hours_course": 0.0,
                    "hours_td": 0.0,
                }
            totals[t.id]["hours_course"] += a.hours_course or 0.0
            totals[t.id]["hours_td"] += a.hours_td or 0.0

        lines_vals = []
        for data in totals.values():
            teacher = data["teacher"]
            hours_course = data["hours_course"]
            hours_td = data["hours_td"]

            rate_course = self._get_rate(teacher, "course")
            rate_td = self._get_rate(teacher, "td")

            amount_course = hours_course * rate_course
            amount_td = hours_td * rate_td

            lines_vals.append(
                {
                    "wizard_id": self.id,
                    "teacher_id": teacher.id,
                    "hours_course": hours_course,
                    "hours_td": hours_td,
                    "rate_course": rate_course,
                    "rate_td": rate_td,
                    "amount_course": amount_course,
                    "amount_td": amount_td,
                }
            )

        if lines_vals:
            self.env["fsjest.teacher_payment_line"].create(lines_vals)

        return {
            "type": "ir.actions.act_window",
            "res_model": "fsjest.teacher_payment_wizard",
            "view_mode": "form",
            "res_id": self.id,
            "target": "current",
        }


class FsjestTeacherPaymentLine(models.TransientModel):
    _name = "fsjest.teacher_payment_line"
    _description = "FSJEST Teacher Payment Line"

    wizard_id = fields.Many2one(
        "fsjest.teacher_payment_wizard",
        required=True,
        ondelete="cascade",
        index=True,
    )

    teacher_id = fields.Many2one(
        "res.partner",
        required=True,
        ondelete="restrict",
        index=True,
    )
    teacher_status = fields.Selection(related="teacher_id.teacher_status", store=True)

    hours_course = fields.Float(string="Cours")
    hours_td = fields.Float(string="TD")

    rate_course = fields.Float(string="Rate Cours")
    rate_td = fields.Float(string="Rate TD")

    amount_course = fields.Float(string="Amount Cours")
    amount_td = fields.Float(string="Amount TD")

    amount_total = fields.Float(compute="_compute_amount_total", store=True)

    @api.depends("amount_course", "amount_td")
    def _compute_amount_total(self):
        for rec in self:
            rec.amount_total = (rec.amount_course or 0.0) + (rec.amount_td or 0.0)
