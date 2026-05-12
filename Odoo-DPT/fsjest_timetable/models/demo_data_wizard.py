from datetime import timedelta

from odoo import fields, models


class FsjestDemoDataWizard(models.TransientModel):
    _name = "fsjest.demo_data_wizard"
    _description = "FSJEST Demo Data Wizard"

    student_count = fields.Integer(default=40, required=True)

    def _get_or_create(self, model, domain, vals):
        rec = self.env[model].search(domain, limit=1)
        if rec:
            rec.write(vals)
            return rec, False
        return self.env[model].create(vals), True

    def _next_monday(self, base_date):
        wd = base_date.weekday()
        if wd == 0:
            return base_date
        return base_date + timedelta(days=(7 - wd))

    def action_generate(self):
        self.ensure_one()

        created = {
            "semesters": 0,
            "week_patterns": 0,
            "rooms": 0,
            "programs": 0,
            "elements": 0,
            "teachers": 0,
            "groups": 0,
            "students": 0,
            "days": 0,
            "sessions": 0,
            "unavail": 0,
        }

        Semester = self.env["fsjest.semester"]
        WeekPattern = self.env["fsjest.week_pattern"]
        Slot = self.env["fsjest.time_slot"]
        Room = self.env["fsjest.room"]
        Program = self.env["fsjest.program"]
        Element = self.env["fsjest.academic_element"]
        Group = self.env["fsjest.group"]
        Partner = self.env["res.partner"]
        AcademicDay = self.env["fsjest.academic_day"]
        Session = self.env["fsjest.session"]
        Unavailability = self.env["fsjest.teacher_unavailability"]

        semesters = {}
        for i in range(1, 7):
            sem_i, is_new = self._get_or_create(
                "fsjest.semester",
                [("code", "=", f"S{i}")],
                {"code": f"S{i}", "name": f"Semestre {i}"},
            )
            created["semesters"] += 1 if is_new else 0
            semesters[f"S{i}"] = sem_i

        sem = semesters["S1"]

        wp_a, is_new = self._get_or_create(
            "fsjest.week_pattern",
            [("semester_id", "=", sem.id), ("code", "=", "A")],
            {"name": "Week A", "code": "A", "semester_id": sem.id},
        )
        created["week_patterns"] += 1 if is_new else 0

        wp_b, is_new = self._get_or_create(
            "fsjest.week_pattern",
            [("semester_id", "=", sem.id), ("code", "=", "B")],
            {"name": "Week B", "code": "B", "semester_id": sem.id},
        )
        created["week_patterns"] += 1 if is_new else 0

        Slot.generate_standard_slots()
        slots = Slot.search([], order="sequence, start_hour, id")

        r1, is_new = self._get_or_create(
            "fsjest.room",
            [("name", "=", "Amphi 1")],
            {"name": "Amphi 1", "room_type": "amphi", "capacity": 250, "state": "available"},
        )
        created["rooms"] += 1 if is_new else 0

        r2, is_new = self._get_or_create(
            "fsjest.room",
            [("name", "=", "Salle A1")],
            {"name": "Salle A1", "room_type": "salle", "capacity": 40, "state": "available"},
        )
        created["rooms"] += 1 if is_new else 0

        t1, is_new = self._get_or_create(
            "res.partner",
            [("email", "=", "prof1@example.com")],
            {
                "name": "Prof 1",
                "email": "prof1@example.com",
                "fsjest_is_teacher": True,
                "teacher_status": "titulaire",
                "weekly_quota": 8,
            },
        )
        created["teachers"] += 1 if is_new else 0

        t2, is_new = self._get_or_create(
            "res.partner",
            [("email", "=", "prof2@example.com")],
            {
                "name": "Prof 2",
                "email": "prof2@example.com",
                "fsjest_is_teacher": True,
                "teacher_status": "vacataire",
                "weekly_quota": 6,
            },
        )
        created["teachers"] += 1 if is_new else 0

        t3, is_new = self._get_or_create(
            "res.partner",
            [("email", "=", "prof3@example.com")],
            {
                "name": "Prof 3",
                "email": "prof3@example.com",
                "fsjest_is_teacher": True,
                "teacher_status": "titulaire",
                "weekly_quota": 10,
            },
        )
        created["teachers"] += 1 if is_new else 0

        programs_to_create = [
            ("DPU", "Droit Public", 2),
            ("DPV", "Droit Privé", 3),
            ("SEG", "Sciences Économiques et Gestion", 4),
            ("ECOINT", "Economie internationale", 5),
            ("POLECO", "Politiques Economiques", 6),
            ("CFF", "Comptabilité, Finance et Fiscalité", 7),
            ("MRH", "Management des Ressources Humaines", 8),
            ("EPI", "Etudes politiques et internationales", 9),
            ("EAF", "Etudes administratives et financières", 10),
            ("DFA", "Droit financier et des affaires", 11),
            ("MDJ", "Métiers du droit et de la justice", 12),
        ]
        created_programs = {}
        for code, name, color in programs_to_create:
            p, is_new = self._get_or_create(
                "fsjest.program",
                [("code", "=", code)],
                {"name": name, "code": code, "active": True, "color": color},
            )
            created["programs"] += 1 if is_new else 0
            created_programs[code] = p

        p_droit = created_programs["DPU"]
        p_eco = created_programs["SEG"]

        droit_elements = []
        for i in range(1, 8):
            e, is_new = self._get_or_create(
                "fsjest.academic_element",
                [("code", "=", "DRT%02d" % i)],
                {
                    "name": "Droit - Module %s" % i,
                    "code": "DRT%02d" % i,
                    "category": "principal",
                    "program_id": p_droit.id,
                },
            )
            created["elements"] += 1 if is_new else 0
            droit_elements.append(e)

        eco_elements = []
        for i in range(1, 8):
            e, is_new = self._get_or_create(
                "fsjest.academic_element",
                [("code", "=", "ECO%02d" % i)],
                {
                    "name": "Economie - Module %s" % i,
                    "code": "ECO%02d" % i,
                    "category": "principal",
                    "program_id": p_eco.id,
                },
            )
            created["elements"] += 1 if is_new else 0
            eco_elements.append(e)

        if not p_droit.responsible_teacher_id:
            p_droit.responsible_teacher_id = t1.id
        if not p_eco.responsible_teacher_id:
            p_eco.responsible_teacher_id = t2.id

        t1.academic_element_ids = [(6, 0, droit_elements[:3].ids)]
        t2.academic_element_ids = [(6, 0, eco_elements[:3].ids)]
        t3.academic_element_ids = [(6, 0, (droit_elements[3:6] | eco_elements[3:6]).ids)]

        g_cm, is_new = self._get_or_create(
            "fsjest.group",
            [("semester_id", "=", sem.id), ("code", "=", "S1-CM")],
            {"name": "S1 - CM", "code": "S1-CM", "semester_id": sem.id, "group_type": "cm", "size": 250},
        )
        created["groups"] += 1 if is_new else 0

        g_td1, is_new = self._get_or_create(
            "fsjest.group",
            [("semester_id", "=", sem.id), ("code", "=", "S1-TD1")],
            {
                "name": "S1 - TD1",
                "code": "S1-TD1",
                "semester_id": sem.id,
                "group_type": "td",
                "size": 40,
                "parent_id": g_cm.id,
            },
        )
        created["groups"] += 1 if is_new else 0

        g_td2, is_new = self._get_or_create(
            "fsjest.group",
            [("semester_id", "=", sem.id), ("code", "=", "S1-TD2")],
            {
                "name": "S1 - TD2",
                "code": "S1-TD2",
                "semester_id": sem.id,
                "group_type": "td",
                "size": 40,
                "parent_id": g_cm.id,
            },
        )
        created["groups"] += 1 if is_new else 0

        students_to_have = max(int(self.student_count or 0), 0)
        existing_students = Partner.search([("fsjest_is_student", "=", True)], limit=students_to_have)
        missing = students_to_have - len(existing_students)

        new_students = self.env["res.partner"]
        for i in range(1, missing + 1):
            s, is_new = self._get_or_create(
                "res.partner",
                [("email", "=", "student%03d@example.com" % i)],
                {"name": "Student %03d" % i, "email": "student%03d@example.com" % i, "fsjest_is_student": True},
            )
            created["students"] += 1 if is_new else 0
            new_students |= s

        students = existing_students | new_students
        if students:
            half = len(students) // 2
            g_td1.student_partner_ids = [(6, 0, students[:half].ids)]
            g_td2.student_partner_ids = [(6, 0, students[half:].ids)]

        today = fields.Date.context_today(self)
        start = self._next_monday(fields.Date.to_date(today))

        for week_idx, wp in enumerate([wp_a, wp_b]):
            for day_offset in range(0, 6):
                date_val = start + timedelta(days=week_idx * 7 + day_offset)
                d, is_new = self._get_or_create(
                    "fsjest.academic_day",
                    [("semester_id", "=", sem.id), ("date", "=", date_val)],
                    {
                        "semester_id": sem.id,
                        "date": date_val,
                        "week_pattern_id": wp.id,
                        "is_open": True,
                    },
                )
                created["days"] += 1 if is_new else 0

        def _get_slot_by_label(label):
            return slots.filtered(lambda s: s.display_name == label)[:1]

        s_0900 = _get_slot_by_label("09:00-10:00") or slots[:1]
        s_1000 = _get_slot_by_label("10:00-11:00") or slots[1:2]
        s_1100 = _get_slot_by_label("11:00-12:00") or slots[2:3]

        def _create_pattern_session(code, name, element, teacher, group, room, weekday, slot):
            dom = [
                ("semester_id", "=", sem.id),
                ("planning_mode", "=", "pattern"),
                ("week_pattern_id", "=", wp_a.id),
                ("weekday", "=", weekday),
                ("slot_id", "=", slot.id),
                ("element_id", "=", element.id),
            ]
            existing = Session.search(dom, limit=1)
            if existing:
                existing.write(
                    {
                        "name": name,
                        "teacher_ids": [(6, 0, [teacher.id])],
                        "group_ids": [(6, 0, [group.id])],
                        "room_id": room.id,
                        "state": "draft",
                        "session_kind": "course",
                    }
                )
                return False

            Session.create(
                {
                    "name": name,
                    "semester_id": sem.id,
                    "element_id": element.id,
                    "session_kind": "course",
                    "teacher_ids": [(6, 0, [teacher.id])],
                    "group_ids": [(6, 0, [group.id])],
                    "room_id": room.id,
                    "planning_mode": "pattern",
                    "week_pattern_id": wp_a.id,
                    "weekday": weekday,
                    "slot_id": slot.id,
                    "state": "draft",
                }
            )
            return True

        if droit_elements and eco_elements and s_0900 and s_1000:
            created["sessions"] += 1 if _create_pattern_session(
                "S1-DRT-1",
                "Droit - Cours",
                droit_elements[0],
                t1,
                g_cm,
                r1,
                "0",
                s_0900,
            ) else 0

            created["sessions"] += 1 if _create_pattern_session(
                "S1-ECO-1",
                "Economie - Cours",
                eco_elements[0],
                t2,
                g_cm,
                r1,
                "1",
                s_1000,
            ) else 0

            created["sessions"] += 1 if _create_pattern_session(
                "S1-DRT-2",
                "Droit - TD",
                droit_elements[1],
                t3,
                g_td1,
                r2,
                "2",
                s_1100,
            ) else 0

        if t1 and s_1100:
            dom_unav = [
                ("teacher_id", "=", t1.id),
                ("week_pattern_id", "=", wp_a.id),
                ("weekday", "=", "2"),
                ("time_slot_id", "=", s_1100.id),
            ]
            unav = Unavailability.search(dom_unav, limit=1)
            if not unav:
                Unavailability.create(
                    {
                        "teacher_id": t1.id,
                        "week_pattern_id": wp_a.id,
                        "weekday": "2",
                        "time_slot_id": s_1100.id,
                    }
                )
                created["unavail"] += 1

        msg = (
            "Demo data generated. "
            "Semesters: %(semesters)s, WeekPatterns: %(week_patterns)s, Rooms: %(rooms)s, "
            "Programs: %(programs)s, Elements: %(elements)s, Teachers: %(teachers)s, Groups: %(groups)s, "
            "Students: %(students)s, AcademicDays: %(days)s, Sessions: %(sessions)s, Unavailabilities: %(unavail)s"
            % created
        )

        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": "FSJEST",
                "message": msg,
                "type": "success",
                "sticky": False,
            },
        }
