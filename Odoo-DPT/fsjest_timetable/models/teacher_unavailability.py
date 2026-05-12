from odoo import fields, models


class FsjestTeacherUnavailability(models.Model):
    _name = "fsjest.teacher_unavailability"
    _description = "FSJEST Teacher Unavailability"

    teacher_id = fields.Many2one("res.partner", required=True, ondelete="cascade", index=True)
    week_pattern_id = fields.Many2one("fsjest.week_pattern", required=True, ondelete="cascade", index=True)
    weekday = fields.Selection(
        [
            ("0", "Monday"),
            ("1", "Tuesday"),
            ("2", "Wednesday"),
            ("3", "Thursday"),
            ("4", "Friday"),
            ("5", "Saturday"),
            ("6", "Sunday"),
        ],
        required=True,
        index=True,
    )
    time_slot_id = fields.Many2one("fsjest.time_slot", required=True, ondelete="cascade", index=True)

    _sql_constraints = [
        (
            "uniq_teacher_pattern_weekday_slot",
            "unique(teacher_id, week_pattern_id, weekday, time_slot_id)",
            "Teacher unavailability must be unique per pattern/weekday/slot.",
        ),
    ]
