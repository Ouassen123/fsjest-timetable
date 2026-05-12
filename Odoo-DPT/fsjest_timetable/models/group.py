from odoo import api, fields, models


class FsjestGroup(models.Model):
    _name = "fsjest.group"
    _description = "FSJEST Group"
    _inherit = ["mail.thread"]
    _parent_store = True

    name = fields.Char(required=True, index=True)
    code = fields.Char(index=True)
    group_type = fields.Selection(
        [("cm", "CM"), ("td", "TD"), ("tp", "TP")],
        required=True,
        default="cm",
        index=True,
    )
    semester_id = fields.Many2one("fsjest.semester", required=True, ondelete="cascade", index=True)

    parent_id = fields.Many2one("fsjest.group", index=True, ondelete="restrict")
    parent_path = fields.Char(index=True, unaccent=False)
    parent_left = fields.Integer(index=True)
    parent_right = fields.Integer(index=True)
    child_ids = fields.One2many("fsjest.group", "parent_id")

    size = fields.Integer(required=True, default=0)

    student_count = fields.Integer(compute="_compute_student_count", store=True, index=True)

    student_partner_ids = fields.Many2many(
        comodel_name="res.partner",
        relation="fsjest_group_student_rel",
        column1="group_id",
        column2="partner_id",
        string="Students",
    )

    @api.depends("student_partner_ids")
    def _compute_student_count(self):
        for rec in self:
            rec.student_count = len(rec.student_partner_ids)

    def get_published_report_data(self):
        self.ensure_one()
        SessionPublished = self.env["fsjest.session_published"]

        sessions = SessionPublished.search(
            [
                ("semester_id", "=", self.semester_id.id),
                ("group_ids", "in", [self.id]),
            ]
        )

        sessions_pattern = sessions.filtered(lambda s: s.planning_mode == "pattern")
        sessions_dated = sessions.filtered(lambda s: s.planning_mode == "dated")

        week_patterns = sessions_pattern.mapped("week_pattern_id")
        week_patterns = week_patterns.sorted(lambda wp: (wp.code or "", wp.name or ""))

        slots = self.env["fsjest.time_slot"].search([], order="sequence, start_hour, id")

        weekdays = [
            ("0", "Lundi"),
            ("1", "Mardi"),
            ("2", "Mercredi"),
            ("3", "Jeudi"),
            ("4", "Vendredi"),
            ("5", "Samedi"),
        ]

        matrix = {}
        for wp in week_patterns:
            matrix[wp.id] = {}
            for slot in slots:
                matrix[wp.id][slot.id] = {}
                for wd, _label in weekdays:
                    matrix[wp.id][slot.id][wd] = SessionPublished.browse()

        for s in sessions_pattern:
            if not s.week_pattern_id or s.weekday is False or not s.slot_id:
                continue
            if s.weekday not in dict(weekdays):
                continue
            if s.week_pattern_id.id not in matrix:
                continue
            matrix[s.week_pattern_id.id][s.slot_id.id][s.weekday] |= s

        dated_rows = []
        for s in sessions_dated.sorted(lambda r: (r.date or fields.Date.today(), r.slot_id.sequence or 0, r.id)):
            if not s.date or not s.slot_id:
                continue
            py_date = fields.Date.to_date(s.date)
            wd = str(py_date.weekday())
            labels = {k: v for k, v in weekdays}
            dated_rows.append(
                {
                    "record": s,
                    "weekday": wd,
                    "weekday_label": labels.get(wd, wd),
                }
            )

        return {
            "week_patterns": week_patterns,
            "slots": slots,
            "weekdays": weekdays,
            "matrix": matrix,
            "dated_rows": dated_rows,
        }
