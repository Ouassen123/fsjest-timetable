from datetime import timedelta

from odoo import api, fields, models
from odoo.exceptions import AccessError, ValidationError


class FsjestSession(models.Model):
    _name = "fsjest.session"
    _description = "FSJEST Session (Draft)"
    _inherit = ["mail.thread", "mail.activity.mixin"]

    name = fields.Char(index=True)

    semester_id = fields.Many2one("fsjest.semester", required=True, ondelete="cascade", index=True)
    element_id = fields.Many2one("fsjest.academic_element", ondelete="restrict", index=True)

    session_kind = fields.Selection(
        [("course", "Course"), ("td", "TD"), ("exam", "Exam")],
        default="course",
        required=True,
        index=True,
    )

    teacher_ids = fields.Many2many("res.partner", relation="fsjest_session_teacher_rel")
    group_ids = fields.Many2many("fsjest.group", relation="fsjest_session_group_rel")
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

    week_pattern_id = fields.Many2one("fsjest.week_pattern", ondelete="restrict", index=True)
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

    date_start = fields.Datetime(index=True)
    date_end = fields.Datetime(index=True)

    state = fields.Selection(
        [("draft", "Draft"), ("to_publish", "To Publish"), ("cancelled", "Cancelled")],
        default="draft",
        tracking=True,
        index=True,
        required=True,
    )

    is_published = fields.Boolean(default=False, tracking=True)

    override_conflict = fields.Boolean(tracking=True, default=False)
    override_reason = fields.Text()

    force_teacher_competence = fields.Boolean(
        string="Forcer la compétence",
        default=False,
        tracking=True,
    )

    def _get_teacher_module_max_hours(self, teacher, element):
        link = teacher.teacher_module_ids.filtered(lambda l: l.element_id == element)[:1]
        if link:
            return float(link.max_hours or 0.0)
        return 50.0

    def _get_teacher_module_hours(self, teacher, element, semester, exclude_session_id=None):
        """Return planned hours for (teacher, element, semester) across draft + published."""
        SessionDraft = self.env["fsjest.session"]
        SessionPublished = self.env["fsjest.session_published"]

        total = 0.0

        if semester and element and teacher:
            domain_draft = [
                ("semester_id", "=", semester.id),
                ("element_id", "=", element.id),
                ("teacher_ids", "in", teacher.id),
                ("state", "!=", "cancelled"),
                ("is_published", "=", False),
            ]
            if exclude_session_id:
                domain_draft.append(("id", "!=", exclude_session_id))
            drafts = SessionDraft.search(domain_draft)
            for s in drafts:
                total += float(s.slot_id.duration_minutes or 0) / 60.0

            pubs = SessionPublished.search(
                [
                    ("semester_id", "=", semester.id),
                    ("element_id", "=", element.id),
                    ("teacher_ids", "in", teacher.id),
                    ("state", "!=", "cancelled"),
                ]
            )
            for s in pubs:
                total += float(s.slot_id.duration_minutes or 0) / 60.0

        return total

    def _allowed_rooms_for_program_semester(self):
        self.ensure_one()
        if not self.semester_id or not self.element_id or not self.element_id.program_id:
            return self.env["fsjest.room"].search([])

        assignments = self.element_id.program_id.room_assignment_ids.filtered(
            lambda a: a.semester_id == self.semester_id
        )
        if assignments:
            return assignments.mapped("room_id")
        return self.env["fsjest.room"].search([])

    def _busy_room_ids_for_slot(self, planning_mode, slot, week_pattern=None, weekday=None, date=None):
        SessionPublished = self.env["fsjest.session_published"]
        if not self.semester_id or not slot:
            return set()

        busy = set()

        exclude_id = False
        if self._origin and self._origin.id:
            exclude_id = self._origin.id
        elif isinstance(self.id, int) and self.id:
            exclude_id = self.id

        def _collect(model, domain):
            for s in model.search(domain):
                if s.room_id:
                    busy.add(s.room_id.id)

        if planning_mode == "pattern":
            if not week_pattern or weekday is False or weekday is None:
                return set()

            _collect(
                self.env["fsjest.session"],
                ([
                    ("id", "!=", exclude_id),
                    ("semester_id", "=", self.semester_id.id),
                    ("planning_mode", "=", "pattern"),
                    ("week_pattern_id", "=", week_pattern.id),
                    ("weekday", "=", weekday),
                    ("slot_id", "=", slot.id),
                    ("state", "!=", "cancelled"),
                ] if exclude_id else [
                    ("semester_id", "=", self.semester_id.id),
                    ("planning_mode", "=", "pattern"),
                    ("week_pattern_id", "=", week_pattern.id),
                    ("weekday", "=", weekday),
                    ("slot_id", "=", slot.id),
                    ("state", "!=", "cancelled"),
                ]),
            )
            _collect(
                SessionPublished,
                [
                    ("semester_id", "=", self.semester_id.id),
                    ("planning_mode", "=", "pattern"),
                    ("week_pattern_id", "=", week_pattern.id),
                    ("weekday", "=", weekday),
                    ("slot_id", "=", slot.id),
                    ("state", "!=", "cancelled"),
                ],
            )

            AcademicDay = self.env["fsjest.academic_day"]
            days = AcademicDay.search(
                [
                    ("semester_id", "=", self.semester_id.id),
                    ("week_pattern_id", "=", week_pattern.id),
                    ("weekday", "=", weekday),
                    ("is_open", "=", True),
                ]
            )
            if days:
                _collect(
                    self.env["fsjest.session"],
                    ([
                        ("id", "!=", exclude_id),
                        ("semester_id", "=", self.semester_id.id),
                        ("planning_mode", "=", "dated"),
                        ("date", "in", days.mapped("date")),
                        ("slot_id", "=", slot.id),
                        ("state", "!=", "cancelled"),
                    ] if exclude_id else [
                        ("semester_id", "=", self.semester_id.id),
                        ("planning_mode", "=", "dated"),
                        ("date", "in", days.mapped("date")),
                        ("slot_id", "=", slot.id),
                        ("state", "!=", "cancelled"),
                    ]),
                )
                _collect(
                    SessionPublished,
                    [
                        ("semester_id", "=", self.semester_id.id),
                        ("planning_mode", "=", "dated"),
                        ("date", "in", days.mapped("date")),
                        ("slot_id", "=", slot.id),
                        ("state", "!=", "cancelled"),
                    ],
                )

        if planning_mode == "dated":
            if not date:
                return set()

            _collect(
                self.env["fsjest.session"],
                ([
                    ("id", "!=", exclude_id),
                    ("semester_id", "=", self.semester_id.id),
                    ("planning_mode", "=", "dated"),
                    ("date", "=", date),
                    ("slot_id", "=", slot.id),
                    ("state", "!=", "cancelled"),
                ] if exclude_id else [
                    ("semester_id", "=", self.semester_id.id),
                    ("planning_mode", "=", "dated"),
                    ("date", "=", date),
                    ("slot_id", "=", slot.id),
                    ("state", "!=", "cancelled"),
                ]),
            )
            _collect(
                SessionPublished,
                [
                    ("semester_id", "=", self.semester_id.id),
                    ("planning_mode", "=", "dated"),
                    ("date", "=", date),
                    ("slot_id", "=", slot.id),
                    ("state", "!=", "cancelled"),
                ],
            )

            try:
                week_pattern, weekday = self._get_pattern_for_date(date)
            except ValidationError:
                return busy
            _collect(
                self.env["fsjest.session"],
                ([
                    ("id", "!=", exclude_id),
                    ("semester_id", "=", self.semester_id.id),
                    ("planning_mode", "=", "pattern"),
                    ("week_pattern_id", "=", week_pattern.id),
                    ("weekday", "=", weekday),
                    ("slot_id", "=", slot.id),
                    ("state", "!=", "cancelled"),
                ] if exclude_id else [
                    ("semester_id", "=", self.semester_id.id),
                    ("planning_mode", "=", "pattern"),
                    ("week_pattern_id", "=", week_pattern.id),
                    ("weekday", "=", weekday),
                    ("slot_id", "=", slot.id),
                    ("state", "!=", "cancelled"),
                ]),
            )
            _collect(
                SessionPublished,
                [
                    ("semester_id", "=", self.semester_id.id),
                    ("planning_mode", "=", "pattern"),
                    ("week_pattern_id", "=", week_pattern.id),
                    ("weekday", "=", weekday),
                    ("slot_id", "=", slot.id),
                    ("state", "!=", "cancelled"),
                ],
            )

        return busy

    @api.depends("semester_id", "element_id", "planning_mode", "week_pattern_id", "weekday", "date", "slot_id")
    def _compute_available_room_ids(self):
        for rec in self:
            allowed = rec._allowed_rooms_for_program_semester()
            allowed = allowed.filtered(lambda r: r.state == "available")

            busy = set()
            if rec.slot_id:
                if rec.planning_mode == "pattern":
                    busy = rec._busy_room_ids_for_slot(
                        "pattern",
                        rec.slot_id,
                        week_pattern=rec.week_pattern_id,
                        weekday=rec.weekday,
                    )
                elif rec.planning_mode == "dated":
                    busy = rec._busy_room_ids_for_slot(
                        "dated",
                        rec.slot_id,
                        date=rec.date,
                    )

            rec.available_room_ids = allowed.filtered(lambda r: r.id not in busy)

    @api.onchange("room_id", "group_ids")
    def _onchange_room_capacity_warning(self):
        for rec in self:
            if not rec.room_id or not rec.group_ids:
                continue

            capacity = rec.room_id.capacity or 0
            if capacity <= 0:
                continue

            if not rec._is_planning_manager():
                continue

            exceeding = rec.group_ids.filtered(lambda g: (g.student_count or 0) > capacity)
            if exceeding:
                group = exceeding[0]
                return {
                    "warning": {
                        "title": "Capacité de salle",
                        "message": (
                            "Capacité insuffisante : la salle %s (capacité %s) est inférieure à l'effectif du groupe %s (%s)."
                            % (
                                rec.room_id.display_name,
                                capacity,
                                group.display_name,
                                group.student_count,
                            )
                        ),
                    }
                }

    @api.onchange(
        "teacher_ids",
        "slot_id",
        "planning_mode",
        "date",
    )
    def _onchange_teacher_workload_warning(self):
        for rec in self:
            if not rec._is_planning_manager():
                continue

            if not rec.teacher_ids or not rec.slot_id:
                continue

            duration_hours = float(rec.slot_id.duration_minutes or 0) / 60.0
            if not duration_hours:
                continue

            include_in_weekly = False
            if rec.planning_mode == "pattern":
                include_in_weekly = True
            elif rec.planning_mode == "dated" and rec.date:
                today = fields.Date.context_today(rec)
                week_start = today - timedelta(days=today.weekday())
                week_end = week_start + timedelta(days=6)
                include_in_weekly = week_start <= rec.date <= week_end

            if not include_in_weekly:
                continue

            exceeding = []
            for teacher in rec.teacher_ids:
                quota = float(teacher.weekly_quota or 0)
                if quota <= 0:
                    continue
                planned = float(teacher.planned_hours or 0.0)
                if planned + duration_hours > quota:
                    exceeding.append(
                        "%s (%s/%s h)" % (
                            teacher.display_name,
                            round(planned + duration_hours, 2),
                            round(quota, 2),
                        )
                    )

            if exceeding:
                return {
                    "warning": {
                        "title": "Quota horaire enseignant",
                        "message": "Quota dépassé pour : %s" % ", ".join(exceeding),
                    }
                }

    @api.constrains("planning_mode", "week_pattern_id", "weekday", "slot_id", "date", "date_start", "date_end")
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

    @api.constrains("semester_id", "element_id", "room_id")
    def _check_room_allowed_for_program(self):
        for rec in self:
            if not rec.room_id or not rec.semester_id or not rec.element_id or not rec.element_id.program_id:
                continue
            assignments = rec.element_id.program_id.room_assignment_ids.filtered(
                lambda a: a.semester_id == rec.semester_id
            )
            if assignments and rec.room_id not in assignments.mapped("room_id"):
                raise ValidationError(
                    "Salle non autorisée : la filière %s a des salles/amphis fixes pour %s."
                    % (rec.element_id.program_id.display_name, rec.semester_id.display_name)
                )

    def _is_super_admin(self):
        return self.env.user.has_group("fsjest_timetable.group_fsjest_super_admin")

    def _is_planning_manager(self):
        return self.env.user.has_group("fsjest_timetable.group_planning_manager")

    def _slot_label(self):
        self.ensure_one()
        parts = []
        if self.week_pattern_id:
            parts.append(self.week_pattern_id.display_name)
        if self.weekday is not False and self.weekday is not None:
            parts.append(dict(self._fields["weekday"].selection).get(self.weekday, self.weekday))
        if self.slot_id:
            parts.append(self.slot_id.display_name)
        return " / ".join([p for p in parts if p])

    def _dated_slot_label(self):
        self.ensure_one()
        parts = []
        if self.date:
            parts.append(str(self.date))
        if self.slot_id:
            parts.append(self.slot_id.display_name)
        return " / ".join([p for p in parts if p])

    def _get_pattern_for_date(self, date):
        self.ensure_one()
        AcademicDay = self.env["fsjest.academic_day"]
        day = AcademicDay.search(
            [("semester_id", "=", self.semester_id.id), ("date", "=", date)],
            limit=1,
        )
        if not day or not day.week_pattern_id or day.weekday is False:
            raise ValidationError(
                "Le jour académique n'est pas configuré pour la date %s." % str(date)
            )
        return day.week_pattern_id, day.weekday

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

    def _expanded_group_ids(self):
        self.ensure_one()
        if not self.group_ids:
            return set()

        Group = self.env["fsjest.group"]
        expanded_ids = set()

        for group in self.group_ids:
            expanded_ids.add(group.id)

            if group.parent_path:
                # Ancestors IDs are embedded in parent_path like "1/5/9/"
                ancestor_ids = [int(x) for x in group.parent_path.split("/") if x]
                expanded_ids.update(ancestor_ids)

                # Descendants have parent_path starting with this group's parent_path
                descendants = Group.search(
                    [
                        ("semester_id", "=", self.semester_id.id),
                        ("parent_path", "like", group.parent_path + "%"),
                    ]
                )
                expanded_ids.update(descendants.ids)
            else:
                # Fallback (should be rare): use nested set boundaries
                expanded = group
                expanded |= Group.search(
                    [
                        ("semester_id", "=", self.semester_id.id),
                        ("parent_left", "<=", group.parent_left),
                        ("parent_right", ">=", group.parent_right),
                    ]
                )
                expanded |= Group.search(
                    [
                        ("semester_id", "=", self.semester_id.id),
                        ("parent_left", ">=", group.parent_left),
                        ("parent_right", "<=", group.parent_right),
                    ]
                )
                expanded_ids.update(expanded.ids)

        return expanded_ids

    def _check_all_conflicts(self):
        self.ensure_one()
        if self.state == "cancelled":
            return

        if self.room_id and self.group_ids and (self.room_id.capacity or 0) > 0:
            capacity = self.room_id.capacity
            exceeding = self.group_ids.filtered(lambda g: (g.student_count or 0) > capacity)
            if exceeding and not self._is_planning_manager():
                group = exceeding[0]
                raise ValidationError(
                    "Capacité insuffisante : la salle %s (capacité %s) est inférieure à l'effectif du groupe %s (%s)." % (
                        self.room_id.display_name,
                        capacity,
                        group.display_name,
                        group.student_count,
                    )
                )

        teacher_ids = set(self.teacher_ids.ids)
        group_ids = self._expanded_group_ids()

        def _intersects(m2m_ids, target_ids):
            return bool(set(m2m_ids) & target_ids)

        def _raise_room_conflict(slot_label):
            raise ValidationError(
                "Conflit détecté : La salle %s est déjà réservée sur le créneau %s." % (
                    self.room_id.display_name,
                    slot_label,
                )
            )

        def _raise_teacher_conflict(conflicting_teacher_id, slot_label):
            teacher = self.env["res.partner"].browse(conflicting_teacher_id)
            raise ValidationError(
                "Conflit détecté : Le professeur %s est déjà occupé sur le créneau %s." % (
                    teacher.display_name,
                    slot_label,
                )
            )

        def _raise_group_conflict(conflicting_group_id, slot_label):
            group = self.env["fsjest.group"].browse(conflicting_group_id)
            raise ValidationError(
                "Conflit détecté : Le groupe %s est déjà occupé sur le créneau %s." % (
                    group.display_name,
                    slot_label,
                )
            )

        if self.planning_mode == "pattern":
            if not self.week_pattern_id or self.weekday is False or not self.slot_id:
                return

            slot_label = self._slot_label()

            self._check_teacher_unavailability(
                self.week_pattern_id,
                self.weekday,
                self.slot_id,
                slot_label,
            )

            # Pattern vs Pattern
            pattern_candidates = self.search(
                [
                    ("id", "!=", self.id),
                    ("semester_id", "=", self.semester_id.id),
                    ("planning_mode", "=", "pattern"),
                    ("week_pattern_id", "=", self.week_pattern_id.id),
                    ("weekday", "=", self.weekday),
                    ("slot_id", "=", self.slot_id.id),
                    ("state", "!=", "cancelled"),
                ]
            )
            for other in pattern_candidates:
                if self.room_id and other.room_id and self.room_id.id == other.room_id.id:
                    _raise_room_conflict(slot_label)
                if teacher_ids and _intersects(other.teacher_ids.ids, teacher_ids):
                    _raise_teacher_conflict(next(iter(set(other.teacher_ids.ids) & teacher_ids)), slot_label)
                if group_ids and _intersects(other.group_ids.ids, group_ids):
                    _raise_group_conflict(next(iter(set(other.group_ids.ids) & group_ids)), slot_label)

            # Pattern vs Dated (via academic_day pivot)
            AcademicDay = self.env["fsjest.academic_day"]
            days = AcademicDay.search(
                [
                    ("semester_id", "=", self.semester_id.id),
                    ("week_pattern_id", "=", self.week_pattern_id.id),
                    ("weekday", "=", self.weekday),
                    ("is_open", "=", True),
                ]
            )
            if not days:
                return

            dated_candidates = self.search(
                [
                    ("id", "!=", self.id),
                    ("semester_id", "=", self.semester_id.id),
                    ("planning_mode", "=", "dated"),
                    ("date", "in", days.mapped("date")),
                    ("slot_id", "=", self.slot_id.id),
                    ("state", "!=", "cancelled"),
                ]
            )
            for other in dated_candidates:
                dated_label = other._dated_slot_label()
                if self.room_id and other.room_id and self.room_id.id == other.room_id.id:
                    _raise_room_conflict(dated_label)
                if teacher_ids and _intersects(other.teacher_ids.ids, teacher_ids):
                    _raise_teacher_conflict(next(iter(set(other.teacher_ids.ids) & teacher_ids)), dated_label)
                if group_ids and _intersects(other.group_ids.ids, group_ids):
                    _raise_group_conflict(next(iter(set(other.group_ids.ids) & group_ids)), dated_label)

            return

        if self.planning_mode == "dated":
            if not self.date or not self.slot_id:
                return

            slot_label = self._dated_slot_label()

            week_pattern, weekday = self._get_pattern_for_date(self.date)
            self._check_teacher_unavailability(week_pattern, weekday, self.slot_id, slot_label)

            # Dated vs Dated
            dated_candidates = self.search(
                [
                    ("id", "!=", self.id),
                    ("semester_id", "=", self.semester_id.id),
                    ("planning_mode", "=", "dated"),
                    ("date", "=", self.date),
                    ("slot_id", "=", self.slot_id.id),
                    ("state", "!=", "cancelled"),
                ]
            )
            for other in dated_candidates:
                if self.room_id and other.room_id and self.room_id.id == other.room_id.id:
                    _raise_room_conflict(slot_label)
                if teacher_ids and _intersects(other.teacher_ids.ids, teacher_ids):
                    _raise_teacher_conflict(next(iter(set(other.teacher_ids.ids) & teacher_ids)), slot_label)
                if group_ids and _intersects(other.group_ids.ids, group_ids):
                    _raise_group_conflict(next(iter(set(other.group_ids.ids) & group_ids)), slot_label)

            # Dated vs Pattern (via academic_day pivot)
            # Dated vs Pattern (via academic_day pivot)
            pattern_candidates = self.search(
                [
                    ("id", "!=", self.id),
                    ("semester_id", "=", self.semester_id.id),
                    ("planning_mode", "=", "pattern"),
                    ("week_pattern_id", "=", week_pattern.id),
                    ("weekday", "=", weekday),
                    ("slot_id", "=", self.slot_id.id),
                    ("state", "!=", "cancelled"),
                ]
            )
            for other in pattern_candidates:
                pattern_label = other._slot_label()
                if self.room_id and other.room_id and self.room_id.id == other.room_id.id:
                    _raise_room_conflict(pattern_label)
                if teacher_ids and _intersects(other.teacher_ids.ids, teacher_ids):
                    _raise_teacher_conflict(next(iter(set(other.teacher_ids.ids) & teacher_ids)), pattern_label)
                if group_ids and _intersects(other.group_ids.ids, group_ids):
                    _raise_group_conflict(next(iter(set(other.group_ids.ids) & group_ids)), pattern_label)

            return

        return

    @api.constrains(
        "planning_mode",
        "semester_id",
        "week_pattern_id",
        "weekday",
        "slot_id",
        "date",
        "date_start",
        "date_end",
        "room_id",
        "teacher_ids",
        "group_ids",
        "override_conflict",
        "override_reason",
    )
    def _check_basic_conflicts(self):
        for rec in self:
            if rec.state == "cancelled":
                continue

            if rec.override_conflict:
                if not rec._is_planning_manager():
                    raise AccessError("Seuls les Planning Managers peuvent forcer une séance en conflit.")
                if not rec.override_reason:
                    raise ValidationError("Un motif est obligatoire pour forcer une séance en conflit.")

            if not rec.override_conflict:
                rec._check_all_conflicts()

    @api.constrains("element_id", "teacher_ids", "force_teacher_competence")
    def _check_teacher_competence(self):
        for rec in self:
            if not rec.element_id or not rec.teacher_ids:
                continue

            def _is_competent(t):
                if rec.element_id in t.teacher_module_ids.mapped("element_id"):
                    return True
                return rec.element_id in t.academic_element_ids

            invalid = rec.teacher_ids.filtered(lambda t: not _is_competent(t))
            if not invalid:
                continue

            if rec.force_teacher_competence:
                if not rec._is_planning_manager():
                    raise AccessError(
                        "Seuls les Planning Managers peuvent forcer l'attribution d'une matière à un enseignant non habilité."
                    )
                continue

            raise ValidationError(
                "Habilitation requise : Les enseignants suivants ne sont pas habilités à enseigner %s : %s"
                % (
                    rec.element_id.display_name,
                    ", ".join(invalid.mapped("display_name")),
                )
            )

    @api.constrains("semester_id", "element_id", "teacher_ids", "slot_id", "state")
    def _check_teacher_module_max_hours(self):
        for rec in self:
            if rec.state == "cancelled":
                continue
            if not rec.semester_id or not rec.element_id or not rec.teacher_ids or not rec.slot_id:
                continue

            duration_hours = float(rec.slot_id.duration_minutes or 0) / 60.0
            if not duration_hours:
                continue

            for teacher in rec.teacher_ids:
                max_hours = rec._get_teacher_module_max_hours(teacher, rec.element_id)
                if max_hours <= 0:
                    continue

                other_hours = rec._get_teacher_module_hours(
                    teacher,
                    rec.element_id,
                    rec.semester_id,
                    exclude_session_id=rec.id,
                )
                if other_hours + duration_hours > max_hours:
                    raise ValidationError(
                        "Quota module dépassé : %s dépasse %s h pour le module %s (%s/%s h)."
                        % (
                            teacher.display_name,
                            round(max_hours, 2),
                            rec.element_id.display_name,
                            round(other_hours + duration_hours, 2),
                            round(max_hours, 2),
                        )
                    )

    @api.constrains("semester_id", "planning_mode", "week_pattern_id", "weekday", "group_ids", "date")
    def _check_max_three_sessions_per_day_per_group(self):
        for rec in self:
            if not rec.group_ids or rec.state == "cancelled":
                continue

            if rec.planning_mode == "pattern":
                base_domain = [
                    ("id", "!=", rec.id),
                    ("semester_id", "=", rec.semester_id.id),
                    ("planning_mode", "=", "pattern"),
                    ("week_pattern_id", "=", rec.week_pattern_id.id),
                    ("weekday", "=", rec.weekday),
                    ("state", "!=", "cancelled"),
                ]
            else:
                if not rec.date:
                    continue
                base_domain = [
                    ("id", "!=", rec.id),
                    ("semester_id", "=", rec.semester_id.id),
                    ("planning_mode", "=", "dated"),
                    ("date", "=", rec.date),
                    ("state", "!=", "cancelled"),
                ]

            for group in rec.group_ids:
                count = self.search_count(base_domain + [("group_ids", "in", [group.id])])
                if count >= 3:
                    raise ValidationError("Max 3 sessions/day exceeded for at least one group.")

    def action_publish(self):
        if not self._is_planning_manager():
            raise AccessError("Seuls les Planning Managers peuvent publier un emploi du temps.")

        Publication = self.env["fsjest.publication"].sudo()
        SessionPublished = self.env["fsjest.session_published"].sudo().with_context(fsjest_publish=True)
        Session = self.env["fsjest.session"]

        semesters = self.mapped("semester_id")
        for semester in semesters:
            next_version = Publication._next_version(semester.id)

            SessionPublished.search([("semester_id", "=", semester.id)]).unlink()
            Publication.search([("semester_id", "=", semester.id)]).unlink()

            publication = Publication.create(
                {
                    "name": "%s v%s" % (semester.display_name, next_version),
                    "semester_id": semester.id,
                    "version": next_version,
                    "state": "published",
                    "published_at": fields.Datetime.now(),
                    "published_by": self.env.user.id,
                }
            )

            draft_sessions = Session.search(
                [("semester_id", "=", semester.id), ("state", "!=", "cancelled")]
            )

            vals_list = []
            for s in draft_sessions:
                vals_list.append(
                    {
                        "publication_id": publication.id,
                        "name": s.name,
                        "element_id": s.element_id.id,
                        "session_kind": s.session_kind,
                        "teacher_ids": [(6, 0, s.teacher_ids.ids)],
                        "group_ids": [(6, 0, s.group_ids.ids)],
                        "room_id": s.room_id.id,
                        "planning_mode": s.planning_mode,
                        "week_pattern_id": s.week_pattern_id.id,
                        "weekday": s.weekday,
                        "slot_id": s.slot_id.id,
                        "date": s.date,
                        "date_start": s.date_start,
                        "date_end": s.date_end,
                        "override_conflict": s.override_conflict,
                        "override_reason": s.override_reason,
                        "state": s.state,
                    }
                )

            if vals_list:
                SessionPublished.create(vals_list)

            if draft_sessions:
                draft_sessions.write({"is_published": True})

        return True

