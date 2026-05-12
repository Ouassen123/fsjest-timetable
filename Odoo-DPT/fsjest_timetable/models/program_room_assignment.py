from odoo import fields, models


class FsjestProgramRoomAssignment(models.Model):
    _name = "fsjest.program_room_assignment"
    _description = "FSJEST Program Room Assignment"

    program_id = fields.Many2one(
        "fsjest.program",
        required=True,
        ondelete="cascade",
        index=True,
    )
    semester_id = fields.Many2one(
        "fsjest.semester",
        required=True,
        ondelete="cascade",
        index=True,
    )
    room_id = fields.Many2one(
        "fsjest.room",
        required=True,
        ondelete="cascade",
        index=True,
    )

    room_type = fields.Selection(related="room_id.room_type", store=True, readonly=True)

    _sql_constraints = [
        (
            "uniq_program_semester_room",
            "unique(program_id, semester_id, room_id)",
            "This room is already assigned to this program for this semester.",
        )
    ]
