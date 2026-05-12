from odoo import api, fields, models
from odoo.exceptions import ValidationError


class FsjestProgram(models.Model):
    _name = "fsjest.program"
    _description = "FSJEST Program"

    name = fields.Char(required=True, index=True)
    code = fields.Char(required=True, index=True)
    active = fields.Boolean(default=True)

    color = fields.Integer(default=0)

    department_id = fields.Many2one(
        "fsjest.department",
        ondelete="restrict",
        index=True,
    )

    responsible_teacher_id = fields.Many2one(
        "res.partner",
        ondelete="restrict",
        index=True,
        domain=[("fsjest_is_teacher", "=", True)],
    )

    coordinator_teacher_id = fields.Many2one(
        "res.partner",
        ondelete="restrict",
        index=True,
        domain=[("fsjest_is_teacher", "=", True)],
        string="Coordonnateur",
    )

    module_ids = fields.One2many(
        "fsjest.academic_element",
        "program_id",
        string="Modules",
    )

    room_assignment_ids = fields.One2many(
        "fsjest.program_room_assignment",
        "program_id",
        string="Rooms/Amphis (by Semester)",
    )

    module_count = fields.Integer(compute="_compute_module_count", store=True)

    _sql_constraints = [
        ("uniq_program_code", "unique(code)", "Program code must be unique."),
    ]

    @api.depends("module_ids")
    def _compute_module_count(self):
        for rec in self:
            rec.module_count = len(rec.module_ids)

    @api.constrains("module_ids", "responsible_teacher_id")
    def _check_modules_count(self):
        for rec in self:
            module_count = len(rec.module_ids)
            if module_count > 7:
                raise ValidationError("Chaque filière doit contenir au maximum 7 modules.")
            if rec.responsible_teacher_id and module_count != 7:
                raise ValidationError("Chaque filière doit avoir exactement 7 modules.")
