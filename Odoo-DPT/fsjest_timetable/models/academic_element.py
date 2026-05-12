from odoo import api, fields, models
from odoo.exceptions import ValidationError


class FsjestAcademicElement(models.Model):
    _name = "fsjest.academic_element"
    _description = "FSJEST Academic Element"

    name = fields.Char(required=True, index=True)
    code = fields.Char(required=True, index=True)

    category = fields.Selection(
        [
            ("principal", "Principal"),
            ("large", "Large"),
            ("competitive", "Competitive"),
        ],
        required=True,
        default="principal",
        index=True,
    )

    program_id = fields.Many2one(
        "fsjest.program",
        ondelete="restrict",
        index=True,
    )

    _sql_constraints = [
        ("uniq_element_code", "unique(code)", "Academic element code must be unique."),
    ]

    @api.constrains("program_id")
    def _check_program_modules_count(self):
        for rec in self:
            if not rec.program_id:
                continue

            module_count = len(rec.program_id.module_ids)
            if module_count > 7:
                raise ValidationError("Chaque filière doit contenir au maximum 7 modules.")

            if rec.program_id.responsible_teacher_id and module_count != 7:
                raise ValidationError("Chaque filière doit avoir exactement 7 modules.")
