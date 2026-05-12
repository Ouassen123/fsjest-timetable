from datetime import timedelta

from odoo import fields, models


class FsjestDemoMasterDataWizard(models.TransientModel):
    _name = "fsjest.demo_master_data_wizard"
    _description = "FSJEST Demo Master Data Wizard"

    academic_year = fields.Char(required=True, default="2025-2026")
    students_per_master = fields.Integer(default=25, required=True)

    def _get_or_create(self, model, domain, vals):
        rec = self.env[model].search(domain, limit=1)
        if rec:
            rec.write(vals)
            return rec, False
        return self.env[model].create(vals), True

    def action_generate(self):
        self.ensure_one()

        created = {
            "departments": 0,
            "masters": 0,
            "students": 0,
            "registrations": 0,
        }

        Department = self.env["fsjest.department"]
        Master = self.env["fsjest.master"]
        Partner = self.env["res.partner"]
        MasterStudent = self.env["fsjest.master_student"]
        MasterSession = self.env["fsjest.master_session"]
        Semester = self.env["fsjest.semester"]
        WeekPattern = self.env["fsjest.week_pattern"]
        Slot = self.env["fsjest.time_slot"]
        Room = self.env["fsjest.room"]

        dep_law, is_new = self._get_or_create(
            "fsjest.department",
            [("code", "=", "LAW")],
            {"name": "Département Droit", "code": "LAW", "active": True},
        )
        created["departments"] += 1 if is_new else 0

        dep_eco, is_new = self._get_or_create(
            "fsjest.department",
            [("code", "=", "ECO")],
            {"name": "Département Économie & Gestion", "code": "ECO", "active": True},
        )
        created["departments"] += 1 if is_new else 0

        masters_spec = [
            {
                "code": "M-DP",
                "name": "Droit Privé",
                "name_ar": "القانون الخاص",
                "department_id": dep_law.id,
                "master_type": "fundamental",
                "color": 2,
            },
            {
                "code": "M-DPU",
                "name": "Droit Public",
                "name_ar": "القانون العام",
                "department_id": dep_law.id,
                "master_type": "fundamental",
                "color": 3,
            },
            {
                "code": "M-SCES",
                "name": "Sciences criminelles et études de sécurité",
                "name_ar": "العلوم الجنائية والدراسات الأمنية",
                "department_id": dep_law.id,
                "master_type": "specialized",
                "color": 5,
            },
            {
                "code": "M-DIA",
                "name": "Droit international des affaires",
                "name_ar": "",
                "department_id": dep_law.id,
                "master_type": "specialized",
                "color": 6,
            },
            {
                "code": "M-AMO",
                "name": "Administration et management des Organisations",
                "name_ar": "",
                "department_id": dep_eco.id,
                "master_type": "fundamental",
                "color": 4,
            },
            {
                "code": "M-FAC",
                "name": "Finance, Audit et Contrôle",
                "name_ar": "",
                "department_id": dep_eco.id,
                "master_type": "continuing",
                "color": 7,
            },
            {
                "code": "M-MPGRH",
                "name": "Management public et gestion des ressources humaines",
                "name_ar": "",
                "department_id": dep_eco.id,
                "master_type": "specialized",
                "color": 8,
            },
            {
                "code": "M-IMQ",
                "name": "Ingénierie et Management de la Qualité",
                "name_ar": "",
                "department_id": dep_eco.id,
                "master_type": "specialized",
                "color": 9,
            },
            {
                "code": "M-DSEF",
                "name": "Data Science pour l'Economie et la Finance",
                "name_ar": "",
                "department_id": dep_eco.id,
                "master_type": "specialized",
                "color": 10,
            },
            {
                "code": "M-FFC",
                "name": "Finance, Fiscalité et Comptabilité",
                "name_ar": "",
                "department_id": dep_eco.id,
                "master_type": "part_time",
                "color": 11,
            },
        ]

        master_records = self.env["fsjest.master"]
        for spec in masters_spec:
            vals = {
                "name": spec["name"],
                "name_ar": spec["name_ar"],
                "code": spec["code"],
                "academic_year": self.academic_year,
                "department_id": spec["department_id"],
                "master_type": spec["master_type"],
                "active": True,
                "color": spec.get("color", 0),
            }
            m, is_new = self._get_or_create(
                "fsjest.master",
                [("code", "=", spec["code"]), ("academic_year", "=", self.academic_year)],
                vals,
            )
            created["masters"] += 1 if is_new else 0
            master_records |= m

        students_needed_total = max(int(self.students_per_master or 0), 0) * len(master_records)
        existing_students = Partner.search([("fsjest_is_student", "=", True)], limit=students_needed_total)
        missing = students_needed_total - len(existing_students)

        new_students = self.env["res.partner"]
        offset = len(existing_students)
        for i in range(1, missing + 1):
            num = offset + i
            email = "mstudent%04d@example.com" % num
            s, is_new = self._get_or_create(
                "res.partner",
                [("email", "=", email)],
                {"name": "Master Student %04d" % num, "email": email, "fsjest_is_student": True},
            )
            created["students"] += 1 if is_new else 0
            new_students |= s

        students = existing_students | new_students

        today = fields.Date.context_today(self)
        pay_date = fields.Date.to_date(today)

        idx = 0
        for m in master_records.sorted(lambda r: r.code):
            batch = students[idx : idx + int(self.students_per_master or 0)]
            idx += int(self.students_per_master or 0)
            for j, p in enumerate(batch):
                dom = [("master_id", "=", m.id), ("partner_id", "=", p.id)]
                existing = MasterStudent.search(dom, limit=1)
                vals = {
                    "master_id": m.id,
                    "partner_id": p.id,
                    "payment_date": pay_date if (j % 3 != 0) else False,
                }
                if existing:
                    existing.write(vals)
                else:
                    MasterStudent.create(vals)
                    created["registrations"] += 1

        sem = Semester.search([("code", "=", "S1")], limit=1)
        if sem:
            wp = WeekPattern.search([("semester_id", "=", sem.id)], order="id", limit=1)
            Slot.generate_standard_slots()
            slots = Slot.search([], order="sequence, start_hour, id")
            room = Room.search([("state", "=", "available")], order="room_type desc, name", limit=1)
            teacher = Partner.search([("fsjest_is_teacher", "=", True)], order="id", limit=1)

            if wp and slots and room and teacher:
                for k, m in enumerate(master_records.sorted(lambda r: r.code)[:6]):
                    weekday = str(k % 6)
                    slot = slots[k % len(slots)]
                    dom = [
                        ("master_id", "=", m.id),
                        ("semester_id", "=", sem.id),
                        ("planning_mode", "=", "pattern"),
                        ("week_pattern_id", "=", wp.id),
                        ("weekday", "=", weekday),
                        ("slot_id", "=", slot.id),
                    ]
                    existing = MasterSession.search(dom, limit=1)
                    vals = {
                        "name": "Séance %s" % (m.name,),
                        "master_id": m.id,
                        "semester_id": sem.id,
                        "teacher_ids": [(6, 0, [teacher.id])],
                        "room_id": room.id,
                        "planning_mode": "pattern",
                        "week_pattern_id": wp.id,
                        "weekday": weekday,
                        "slot_id": slot.id,
                        "state": "draft",
                    }
                    if existing:
                        existing.write(vals)
                    else:
                        MasterSession.create(vals)

        msg = (
            "Demo masters generated. Departments: %(departments)s, Masters: %(masters)s, "
            "Students created: %(students)s, Registrations: %(registrations)s" % created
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
