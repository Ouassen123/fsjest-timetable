from odoo import api, fields, models
from odoo.exceptions import ValidationError


class FsjestMasterSession(models.Model):
    _name = "fsjest.master_session"
    _description = "FSJEST Master Session"
    _inherit = ["mail.thread", "mail.activity.mixin"]

    name = fields.Char(index=True)

    master_id = fields.Many2one("fsjest.master", required=True, ondelete="cascade", index=True)
    semester_id = fields.Many2one("fsjest.semester", required=True, ondelete="cascade", index=True)

    teacher_ids = fields.Many2many("res.partner", relation="fsjest_master_session_teacher_rel")
    room_id = fields.Many2one("fsjest.room", ondelete="restrict", index=True)

    available_room_ids = fields.Many2many(
        "fsjest.room",
        compute="_compute_available_room_ids",
        string="Available Rooms",
    )

    planning_mode = fields.Selection(
        [("pattern", "Pattern"), ("dated", "Dated")],
        required=True,
        default="pattern",
        index=True,
    )

    week_pattern_id = fields.Many2one(
        "fsjest.week_pattern",
        ondelete="restrict",
        index=True,
        domain="[('semester_id', '=', semester_id)]",
    )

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
        index=True,
    )

    slot_id = fields.Many2one("fsjest.time_slot", ondelete="restrict", index=True)

    date = fields.Date(index=True)

    state = fields.Selection(
        [("draft", "Draft"), ("cancelled", "Cancelled")],
        default="draft",
        tracking=True,
        index=True,
        required=True,
    )

    override_conflict = fields.Boolean(tracking=True, default=False)
    override_reason = fields.Text()

    def _slot_label(self, week_pattern, weekday, slot):
        parts = []
        if week_pattern:
            parts.append(week_pattern.display_name)
        if weekday is not False and weekday is not None:
            parts.append(dict(self._fields["weekday"].selection).get(weekday, weekday))
        if slot:
            parts.append(slot.display_name)
        return " / ".join([p for p in parts if p])

    def _dated_slot_label(self, date, slot):
        parts = []
        if date:
            parts.append(str(date))
        if slot:
            parts.append(slot.display_name)
        return " / ".join([p for p in parts if p])

    def _exclude_id(self):
        exclude_id = False
        if self._origin and self._origin.id:
            exclude_id = self._origin.id
        elif isinstance(self.id, int) and self.id:
            exclude_id = self.id
        return exclude_id

    def _get_pattern_for_date(self, date):
        self.ensure_one()
        AcademicDay = self.env["fsjest.academic_day"]
        day = AcademicDay.search(
            [
                ("semester_id", "=", self.semester_id.id),
                ("date", "=", date),
            ],
            limit=1,
        )
        if not day or not day.week_pattern_id or day.weekday is False:
            raise ValidationError(
                "Le jour académique n'est pas configuré pour la date %s." % str(date)
            )
        return day.week_pattern_id, day.weekday

    def _intersects(self, m2m_ids, target_ids):
        return bool(set(m2m_ids) & set(target_ids))

    def _check_teacher_unavailability(self, week_pattern, weekday, slot, slot_label):
        self.ensure_one()
        if not self.teacher_ids:
            return

        Unavailability = self.env["fsjest.teacher_unavailability"]
        unav = Unavailability.search(
            [
                ("teacher_id", "in", self.teacher_ids.ids),
                ("week_pattern_id", "=", week_pattern.id),
                ("weekday", "=", weekday),
                ("time_slot_id", "=", slot.id),
            ],
            limit=1,
        )
        if unav:
            raise ValidationError(
                "Indisponibilité détectée : Le professeur %s est indisponible sur le créneau %s." % (
                    unav.teacher_id.display_name,
                    slot_label,
                )
            )

    def _raise_room_conflict(self, slot_label):
        self.ensure_one()
        raise ValidationError(
            "Conflit détecté : La salle %s est déjà réservée sur le créneau %s." % (
                self.room_id.display_name,
                slot_label,
            )
        )

    def _raise_teacher_conflict(self, teacher_id, slot_label):
        self.ensure_one()
        teacher = self.env["res.partner"].browse(teacher_id)
        raise ValidationError(
            "Conflit détecté : Le professeur %s est déjà occupé sur le créneau %s." % (
                teacher.display_name,
                slot_label,
            )
        )

    def _check_conflicts_pattern(self, week_pattern, weekday, slot):
        self.ensure_one()
        if not week_pattern or weekday is False or not slot:
            return

        slot_label = self._slot_label(week_pattern, weekday, slot)
        self._check_teacher_unavailability(week_pattern, weekday, slot, slot_label)

        exclude_id = self._exclude_id()

        teacher_ids = set(self.teacher_ids.ids)

        SessionDraft = self.env["fsjest.session"]
        SessionPublished = self.env["fsjest.session_published"]
        MasterSession = self.env["fsjest.master_session"]

        base = [
            ("semester_id", "=", self.semester_id.id),
            ("state", "!=", "cancelled"),
            ("planning_mode", "=", "pattern"),
            ("week_pattern_id", "=", week_pattern.id),
            ("weekday", "=", weekday),
            ("slot_id", "=", slot.id),
        ]

        drafts = SessionDraft.search(base)
        pubs = SessionPublished.search(base)

        ms_domain = [
            ("semester_id", "=", self.semester_id.id),
            ("state", "!=", "cancelled"),
            ("planning_mode", "=", "pattern"),
            ("week_pattern_id", "=", week_pattern.id),
            ("weekday", "=", weekday),
            ("slot_id", "=", slot.id),
        ]
        if exclude_id:
            ms_domain.insert(0, ("id", "!=", exclude_id))
        masters = MasterSession.search(ms_domain)

        candidates = drafts | pubs | masters
        for other in candidates:
            if self.room_id and getattr(other, "room_id", False) and other.room_id.id == self.room_id.id:
                self._raise_room_conflict(slot_label)
            if teacher_ids and getattr(other, "teacher_ids", False) and self._intersects(other.teacher_ids.ids, teacher_ids):
                self._raise_teacher_conflict(next(iter(set(other.teacher_ids.ids) & teacher_ids)), slot_label)

        AcademicDay = self.env["fsjest.academic_day"]
        days = AcademicDay.search(
            [
                ("semester_id", "=", self.semester_id.id),
                ("week_pattern_id", "=", week_pattern.id),
                ("weekday", "=", weekday),
                ("is_open", "=", True),
            ]
        )
        if not days:
            return

        dates = days.mapped("date")

        dated_base = [
            ("semester_id", "=", self.semester_id.id),
            ("state", "!=", "cancelled"),
            ("planning_mode", "=", "dated"),
            ("date", "in", dates),
            ("slot_id", "=", slot.id),
        ]

        drafts = SessionDraft.search(dated_base)
        pubs = SessionPublished.search(dated_base)

        ms_domain = [
            ("semester_id", "=", self.semester_id.id),
            ("state", "!=", "cancelled"),
            ("planning_mode", "=", "dated"),
            ("date", "in", dates),
            ("slot_id", "=", slot.id),
        ]
        if exclude_id:
            ms_domain.insert(0, ("id", "!=", exclude_id))
        masters = MasterSession.search(ms_domain)

        candidates = drafts | pubs | masters
        for other in candidates:
            dated_label = self._dated_slot_label(other.date, slot)
            if self.room_id and getattr(other, "room_id", False) and other.room_id.id == self.room_id.id:
                self._raise_room_conflict(dated_label)
            if teacher_ids and getattr(other, "teacher_ids", False) and self._intersects(other.teacher_ids.ids, teacher_ids):
                self._raise_teacher_conflict(next(iter(set(other.teacher_ids.ids) & teacher_ids)), dated_label)

    def _check_conflicts_dated(self, date, slot):
        self.ensure_one()
        if not date or not slot:
            return

        slot_label = self._dated_slot_label(date, slot)

        week_pattern, weekday = self._get_pattern_for_date(date)
        self._check_teacher_unavailability(week_pattern, weekday, slot, slot_label)

        exclude_id = self._exclude_id()

        teacher_ids = set(self.teacher_ids.ids)

        SessionDraft = self.env["fsjest.session"]
        SessionPublished = self.env["fsjest.session_published"]
        MasterSession = self.env["fsjest.master_session"]

        dated_base = [
            ("semester_id", "=", self.semester_id.id),
            ("state", "!=", "cancelled"),
            ("planning_mode", "=", "dated"),
            ("date", "=", date),
            ("slot_id", "=", slot.id),
        ]

        drafts = SessionDraft.search(dated_base)
        pubs = SessionPublished.search(dated_base)

        ms_domain = [
            ("semester_id", "=", self.semester_id.id),
            ("state", "!=", "cancelled"),
            ("planning_mode", "=", "dated"),
            ("date", "=", date),
            ("slot_id", "=", slot.id),
        ]
        if exclude_id:
            ms_domain.insert(0, ("id", "!=", exclude_id))
        masters = MasterSession.search(ms_domain)

        candidates = drafts | pubs | masters
        for other in candidates:
            if self.room_id and getattr(other, "room_id", False) and other.room_id.id == self.room_id.id:
                self._raise_room_conflict(slot_label)
            if teacher_ids and getattr(other, "teacher_ids", False) and self._intersects(other.teacher_ids.ids, teacher_ids):
                self._raise_teacher_conflict(next(iter(set(other.teacher_ids.ids) & teacher_ids)), slot_label)

        pattern_base = [
            ("semester_id", "=", self.semester_id.id),
            ("state", "!=", "cancelled"),
            ("planning_mode", "=", "pattern"),
            ("week_pattern_id", "=", week_pattern.id),
            ("weekday", "=", weekday),
            ("slot_id", "=", slot.id),
        ]

        drafts = SessionDraft.search(pattern_base)
        pubs = SessionPublished.search(pattern_base)

        ms_domain = [
            ("semester_id", "=", self.semester_id.id),
            ("state", "!=", "cancelled"),
            ("planning_mode", "=", "pattern"),
            ("week_pattern_id", "=", week_pattern.id),
            ("weekday", "=", weekday),
            ("slot_id", "=", slot.id),
        ]
        if exclude_id:
            ms_domain.insert(0, ("id", "!=", exclude_id))
        masters = MasterSession.search(ms_domain)

        candidates = drafts | pubs | masters
        for other in candidates:
            pattern_label = self._slot_label(week_pattern, weekday, slot)
            if self.room_id and getattr(other, "room_id", False) and other.room_id.id == self.room_id.id:
                self._raise_room_conflict(pattern_label)
            if teacher_ids and getattr(other, "teacher_ids", False) and self._intersects(other.teacher_ids.ids, teacher_ids):
                self._raise_teacher_conflict(next(iter(set(other.teacher_ids.ids) & teacher_ids)), pattern_label)

    @api.depends("semester_id", "planning_mode", "week_pattern_id", "weekday", "slot_id", "date")
    def _compute_available_room_ids(self):
        for rec in self:
            rooms = self.env["fsjest.room"].search([("state", "=", "available")])
            busy = set()

            if not rec.semester_id or not rec.slot_id:
                rec.available_room_ids = rooms
                continue

            SessionDraft = self.env["fsjest.session"]
            SessionPublished = self.env["fsjest.session_published"]
            MasterSession = self.env["fsjest.master_session"]

            exclude_id = rec._exclude_id()

            def _collect(domain, model):
                for s in model.search(domain):
                    if s.room_id:
                        busy.add(s.room_id.id)

            if rec.planning_mode == "pattern":
                if rec.week_pattern_id and rec.weekday is not False and rec.weekday is not None:
                    domain = [
                        ("semester_id", "=", rec.semester_id.id),
                        ("state", "!=", "cancelled"),
                        ("planning_mode", "=", "pattern"),
                        ("week_pattern_id", "=", rec.week_pattern_id.id),
                        ("weekday", "=", rec.weekday),
                        ("slot_id", "=", rec.slot_id.id),
                    ]
                    _collect(domain, SessionDraft)
                    _collect(domain, SessionPublished)

                    ms_domain = domain
                    if exclude_id:
                        ms_domain = [("id", "!=", exclude_id)] + ms_domain
                    _collect(ms_domain, MasterSession)

            elif rec.planning_mode == "dated" and rec.date:
                domain = [
                    ("semester_id", "=", rec.semester_id.id),
                    ("state", "!=", "cancelled"),
                    ("planning_mode", "=", "dated"),
                    ("date", "=", rec.date),
                    ("slot_id", "=", rec.slot_id.id),
                ]
                _collect(domain, SessionDraft)
                _collect(domain, SessionPublished)

                ms_domain = domain
                if exclude_id:
                    ms_domain = [("id", "!=", exclude_id)] + ms_domain
                _collect(ms_domain, MasterSession)

            rec.available_room_ids = rooms.filtered(lambda r: r.id not in busy)

    @api.constrains("planning_mode", "week_pattern_id", "weekday", "slot_id", "date")
    def _check_mode_fields(self):
        for rec in self:
            if rec.planning_mode == "pattern":
                if not rec.week_pattern_id or rec.weekday is False or not rec.slot_id:
                    raise ValidationError("Pattern sessions require week_pattern, weekday and slot.")
                if rec.weekday == "6":
                    raise ValidationError("Le planning est limité du lundi au samedi.")
            if rec.planning_mode == "dated":
                if not rec.date or not rec.slot_id:
                    raise ValidationError("Dated sessions require date and slot.")
                if fields.Date.to_date(rec.date).weekday() == 6:
                    raise ValidationError("Le planning est limité du lundi au samedi.")

    @api.constrains(
        "master_id",
        "semester_id",
        "teacher_ids",
        "room_id",
        "planning_mode",
        "week_pattern_id",
        "weekday",
        "slot_id",
        "date",
        "state",
        "override_conflict",
        "override_reason",
    )
    def _check_conflicts(self):
        for rec in self:
            if rec.state == "cancelled":
                continue

            if rec.override_conflict and not rec.override_reason:
                raise ValidationError("Un motif est obligatoire pour forcer une séance en conflit.")

            if rec.override_conflict:
                continue

            if rec.planning_mode == "pattern":
                rec._check_conflicts_pattern(rec.week_pattern_id, rec.weekday, rec.slot_id)
            elif rec.planning_mode == "dated":
                rec._check_conflicts_dated(rec.date, rec.slot_id)
