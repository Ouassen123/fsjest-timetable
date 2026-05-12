from odoo import fields, models


class FsjestWeekPattern(models.Model):
    _name = "fsjest.week_pattern"
    _description = "FSJEST Week Pattern"

    name = fields.Char(required=True, index=True)
    code = fields.Char(required=True, index=True)
    semester_id = fields.Many2one("fsjest.semester", required=True, ondelete="cascade", index=True)

