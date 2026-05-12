from odoo import api, fields, models


class FsjestMaster(models.Model):
    _name = "fsjest.master"
    _description = "FSJEST Master"

    name = fields.Char(required=True, index=True)
    name_ar = fields.Char(index=True)
    code = fields.Char(required=True, index=True)

    academic_year = fields.Char(required=True, default="2025-2026", index=True)

    department_id = fields.Many2one("fsjest.department", ondelete="restrict", index=True, required=True)

    master_type = fields.Selection(
        [
            ("fundamental", "Fondamental"),
            ("specialized", "Spécialisé"),
            ("continuing", "Formation continue"),
            ("part_time", "Temps aménagé"),
        ],
        required=True,
        default="fundamental",
        index=True,
    )

    active = fields.Boolean(default=True)
    color = fields.Integer(default=0)

    student_ids = fields.One2many("fsjest.master_student", "master_id")
    student_count = fields.Integer(compute="_compute_student_count", store=True)

    session_ids = fields.One2many("fsjest.master_session", "master_id")
    session_count = fields.Integer(compute="_compute_session_count", store=True)

    _sql_constraints = [
        ("uniq_master_code_year", "unique(code, academic_year)", "Master code must be unique per academic year."),
    ]

    @api.depends("student_ids")
    def _compute_student_count(self):
        for rec in self:
            rec.student_count = len(rec.student_ids)

    @api.depends("session_ids")
    def _compute_session_count(self):
        for rec in self:
            rec.session_count = len(rec.session_ids)


class FsjestMasterStudent(models.Model):
    _name = "fsjest.master_student"
    _description = "FSJEST Master Student"

    master_id = fields.Many2one("fsjest.master", required=True, ondelete="cascade", index=True)
    partner_id = fields.Many2one("res.partner", required=True, ondelete="restrict", index=True)

    payment_date = fields.Date(index=True)
    is_paid = fields.Boolean(compute="_compute_is_paid", store=True)

    _sql_constraints = [
        ("uniq_master_student", "unique(master_id, partner_id)", "Student must be unique per master."),
    ]

    @api.depends("payment_date")
    def _compute_is_paid(self):
        for rec in self:
            rec.is_paid = bool(rec.payment_date)
