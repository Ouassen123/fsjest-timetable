from odoo import fields, models


class FsjestDepartment(models.Model):
    _name = "fsjest.department"
    _description = "FSJEST Department"

    name = fields.Char(required=True, index=True)
    code = fields.Char(index=True)
    active = fields.Boolean(default=True)
