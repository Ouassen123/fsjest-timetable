from odoo import api, fields, models


class FsjestTeacherAvailabilityWizard(models.TransientModel):
    _name = "fsjest.teacher_availability_wizard"
    _description = "FSJEST Teacher Availability Wizard"

    _PROGRAM_COLOR_PALETTE = [
        "#FFFFFF",
        "#FDE2E2",
        "#FFF3CD",
        "#D1E7DD",
        "#CFE2FF",
        "#E2D9F3",
        "#F8D7DA",
        "#D1F2EB",
        "#E8F5E9",
        "#FFF8E1",
        "#E3F2FD",
        "#F3E5F5",
    ]

    semester_id = fields.Many2one("fsjest.semester", required=True, ondelete="cascade")
    week_pattern_id = fields.Many2one(
        "fsjest.week_pattern",
        required=True,
        ondelete="restrict",
        domain="[('semester_id', '=', semester_id)]",
    )
    teacher_id = fields.Many2one(
        "res.partner",
        required=True,
        domain=[("fsjest_is_teacher", "=", True)],
    )

    show_draft = fields.Boolean(default=True)
    show_published = fields.Boolean(default=False)
    include_dated = fields.Boolean(default=True)

    line_ids = fields.One2many(
        "fsjest.teacher_availability_line",
        "wizard_id",
    )

    @api.onchange("semester_id")
    def _onchange_semester_id(self):
        for rec in self:
            if rec.semester_id and not rec.week_pattern_id:
                rec.week_pattern_id = self.env["fsjest.week_pattern"].search(
                    [("semester_id", "=", rec.semester_id.id)], order="id", limit=1
                )

    @api.onchange(
        "semester_id",
        "week_pattern_id",
        "teacher_id",
        "show_draft",
        "show_published",
        "include_dated",
    )
    def _onchange_refresh(self):
        for rec in self:
            rec._generate_lines()

    def _format_session(self, s):
        kind = getattr(s, "session_kind", False) or ""
        room = s.room_id.display_name if getattr(s, "room_id", False) else ""
        element = s.element_id.display_name if getattr(s, "element_id", False) else (s.name or "")

        parts = [element]
        if kind:
            parts.append(kind)
        if room:
            parts.append(room)

        prefix = ""
        if getattr(s, "planning_mode", "") == "dated" and getattr(s, "date", False):
            prefix = "%s: " % (str(s.date),)

        return prefix + " - ".join([p for p in parts if p])

    def _program_bg_color(self, s):
        program = getattr(getattr(s, "element_id", False), "program_id", False)
        color_index = int(getattr(program, "color", 0) or 0)
        palette = self._PROGRAM_COLOR_PALETTE
        return palette[color_index % len(palette)]

    def _status_html(self, status, details=None):
        if status == "unavailable":
            return '<div style="background:#fde2e2;padding:4px;border-radius:4px;">Indisponible</div>'
        if status == "busy":
            text = "Occupé"
            if details:
                text = "Occupé<br/>%s" % "<br/>".join(details)
            return '<div style="background:#fff3cd;padding:4px;border-radius:4px;">%s</div>' % text
        return '<div style="background:#d1e7dd;padding:4px;border-radius:4px;">Libre</div>'

    def _generate_lines(self):
        for rec in self:
            rec.line_ids = [(5, 0, 0)]
            if not rec.semester_id or not rec.week_pattern_id or not rec.teacher_id:
                return

            weekday_values = ["0", "1", "2", "3", "4", "5"]

            slots = self.env["fsjest.time_slot"].search([], order="sequence, start_hour, id")
            SessionDraft = self.env["fsjest.session"]
            SessionPublished = self.env["fsjest.session_published"]
            AcademicDay = self.env["fsjest.academic_day"]
            Unavail = self.env["fsjest.teacher_unavailability"]

            days_by_weekday = {}
            if rec.include_dated:
                days = AcademicDay.search(
                    [
                        ("semester_id", "=", rec.semester_id.id),
                        ("week_pattern_id", "=", rec.week_pattern_id.id),
                        ("is_open", "=", True),
                    ]
                )
                for d in days:
                    days_by_weekday.setdefault(d.weekday, []).append(d.date)

            unavail_map = set(
                (u.weekday, u.time_slot_id.id)
                for u in Unavail.search(
                    [
                        ("teacher_id", "=", rec.teacher_id.id),
                        ("week_pattern_id", "=", rec.week_pattern_id.id),
                    ]
                )
            )

            line_cmds = []
            for slot in slots:
                row_vals = {"slot_id": slot.id}
                for wd in weekday_values:
                    if (wd, slot.id) in unavail_map:
                        row_vals["day_%s" % wd] = rec._status_html("unavailable")
                        continue

                    sessions = []
                    if rec.show_draft:
                        sessions += SessionDraft.search(
                            [
                                ("semester_id", "=", rec.semester_id.id),
                                ("state", "!=", "cancelled"),
                                ("planning_mode", "=", "pattern"),
                                ("week_pattern_id", "=", rec.week_pattern_id.id),
                                ("weekday", "=", wd),
                                ("slot_id", "=", slot.id),
                                ("teacher_ids", "in", [rec.teacher_id.id]),
                            ],
                            order="id",
                        )
                    if rec.show_published:
                        sessions += SessionPublished.search(
                            [
                                ("semester_id", "=", rec.semester_id.id),
                                ("state", "!=", "cancelled"),
                                ("planning_mode", "=", "pattern"),
                                ("week_pattern_id", "=", rec.week_pattern_id.id),
                                ("weekday", "=", wd),
                                ("slot_id", "=", slot.id),
                                ("teacher_ids", "in", [rec.teacher_id.id]),
                            ],
                            order="id",
                        )

                    if rec.include_dated and days_by_weekday.get(wd):
                        dates = days_by_weekday[wd]
                        if rec.show_draft:
                            sessions += SessionDraft.search(
                                [
                                    ("semester_id", "=", rec.semester_id.id),
                                    ("state", "!=", "cancelled"),
                                    ("planning_mode", "=", "dated"),
                                    ("date", "in", dates),
                                    ("slot_id", "=", slot.id),
                                    ("teacher_ids", "in", [rec.teacher_id.id]),
                                ],
                                order="date, id",
                            )
                        if rec.show_published:
                            sessions += SessionPublished.search(
                                [
                                    ("semester_id", "=", rec.semester_id.id),
                                    ("state", "!=", "cancelled"),
                                    ("planning_mode", "=", "dated"),
                                    ("date", "in", dates),
                                    ("slot_id", "=", slot.id),
                                    ("teacher_ids", "in", [rec.teacher_id.id]),
                                ],
                                order="date, id",
                            )

                    if sessions:
                        details = []
                        for s in sessions:
                            text = rec._format_session(s)
                            bg = rec._program_bg_color(s)
                            details.append(
                                '<span style="background:%s;padding:1px 3px;border-radius:4px;">%s</span>'
                                % (bg, text)
                            )
                        row_vals["day_%s" % wd] = rec._status_html("busy", details=details)
                    else:
                        row_vals["day_%s" % wd] = rec._status_html("free")

                line_cmds.append((0, 0, row_vals))

            rec.line_ids = line_cmds


class FsjestTeacherAvailabilityLine(models.TransientModel):
    _name = "fsjest.teacher_availability_line"
    _description = "FSJEST Teacher Availability Line"

    wizard_id = fields.Many2one(
        "fsjest.teacher_availability_wizard",
        required=True,
        ondelete="cascade",
    )
    slot_id = fields.Many2one("fsjest.time_slot", required=True, ondelete="cascade")

    day_0 = fields.Html()
    day_1 = fields.Html()
    day_2 = fields.Html()
    day_3 = fields.Html()
    day_4 = fields.Html()
    day_5 = fields.Html()
