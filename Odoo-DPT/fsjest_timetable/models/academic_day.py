from odoo import api, fields, models


class FsjestAcademicDay(models.Model):
    _name = "fsjest.academic_day"
    _description = "FSJEST Academic Day"

    date = fields.Date(required=True, index=True)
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
        compute="_compute_weekday",
        store=True,
        index=True,
    )
    semester_id = fields.Many2one("fsjest.semester", required=True, ondelete="cascade", index=True)
    week_pattern_id = fields.Many2one("fsjest.week_pattern", ondelete="restrict", index=True)
    is_open = fields.Boolean(default=True)

    @api.depends("date")
    def _compute_weekday(self):
        for rec in self:
            if rec.date:
                rec.weekday = str(fields.Date.to_date(rec.date).weekday())
            else:
                rec.weekday = False

    _sql_constraints = [
        ("uniq_day_semester", "unique(date, semester_id)", "Academic day must be unique per semester."),
    ]

