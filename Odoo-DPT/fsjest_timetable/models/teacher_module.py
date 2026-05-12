from odoo import api, fields, models
from odoo.exceptions import ValidationError


class FsjestTeacherModule(models.Model):
    _name = "fsjest.teacher_module"
    _description = "FSJEST Teacher Module"

    teacher_id = fields.Many2one(
        "res.partner",
        required=True,
        ondelete="cascade",
        index=True,
        domain=[("fsjest_is_teacher", "=", True)],
    )
    element_id = fields.Many2one(
        "fsjest.academic_element",
        required=True,
        ondelete="cascade",
        index=True,
    )
    program_id = fields.Many2one(related="element_id.program_id", store=True, index=True)

    max_hours = fields.Float(default=50.0, required=True)

    _sql_constraints = [
        (
            "uniq_teacher_module",
            "unique(teacher_id, element_id)",
            "This teacher is already linked to this module.",
        ),
    ]

    def _check_teacher_module_limit(self):
        teachers = self.mapped("teacher_id")
        if teachers:
            teachers._check_module_limit()

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        records._check_teacher_module_limit()
        return records

    def write(self, vals):
        res = super().write(vals)
        self._check_teacher_module_limit()
        return res

    def unlink(self):
        teachers = self.mapped("teacher_id")
        res = super().unlink()
        if teachers:
            teachers._check_module_limit()
        return res
