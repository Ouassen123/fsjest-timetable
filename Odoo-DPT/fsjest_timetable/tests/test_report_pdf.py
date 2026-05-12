from odoo.tests.common import TransactionCase


class TestFsjestReportPdf(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()

        cls.Semester = cls.env["fsjest.semester"]
        cls.WeekPattern = cls.env["fsjest.week_pattern"]
        cls.TimeSlot = cls.env["fsjest.time_slot"]
        cls.Room = cls.env["fsjest.room"]
        cls.Group = cls.env["fsjest.group"]
        cls.Partner = cls.env["res.partner"]
        cls.Session = cls.env["fsjest.session"]

        cls.semester = cls.Semester.create({"code": "S3", "name": "S3"})
        cls.week_pattern = cls.WeekPattern.create(
            {"name": "Week A", "code": "A3", "semester_id": cls.semester.id}
        )
        cls.slot = cls.TimeSlot.create(
            {"name": "14:00-16:00", "start_hour": 14.0, "end_hour": 16.0}
        )
        cls.room = cls.Room.create({"name": "Room 301"})
        cls.group = cls.Group.create({"name": "G3", "semester_id": cls.semester.id, "size": 30})
        cls.teacher = cls.Partner.create({"name": "Teacher 3", "fsjest_is_teacher": True})

    def test_pdf_report_generates(self):
        self.env.user.groups_id |= self.env.ref("fsjest_timetable.group_planning_manager")

        session = self.Session.create(
            {
                "semester_id": self.semester.id,
                "planning_mode": "pattern",
                "week_pattern_id": self.week_pattern.id,
                "weekday": "0",
                "slot_id": self.slot.id,
                "room_id": self.room.id,
                "teacher_ids": [(6, 0, [self.teacher.id])],
                "group_ids": [(6, 0, [self.group.id])],
            }
        )
        session.action_publish()

        content, _content_type = self.env["ir.actions.report"]._render_qweb_pdf(
            "fsjest_timetable.report_timetable_group",
            [self.group.id],
        )
        self.assertTrue(content)
