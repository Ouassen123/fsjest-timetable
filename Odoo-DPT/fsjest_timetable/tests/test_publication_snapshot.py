from odoo.tests.common import TransactionCase


class TestFsjestPublicationSnapshot(TransactionCase):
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
        cls.SessionPublished = cls.env["fsjest.session_published"]

        cls.semester = cls.Semester.create({"code": "S2", "name": "S2"})
        cls.week_pattern = cls.WeekPattern.create(
            {"name": "Week A", "code": "A2", "semester_id": cls.semester.id}
        )
        cls.slot = cls.TimeSlot.create(
            {"name": "10:00-12:00", "start_hour": 10.0, "end_hour": 12.0}
        )

        cls.room_1 = cls.Room.create({"name": "Room 201"})
        cls.room_2 = cls.Room.create({"name": "Room 202"})

        cls.group = cls.Group.create(
            {"name": "G2", "semester_id": cls.semester.id, "size": 30}
        )

        cls.teacher = cls.Partner.create({"name": "Teacher 2", "fsjest_is_teacher": True})

    def test_publish_snapshot_is_immutable_until_republish(self):
        self.env.user.groups_id |= self.env.ref("fsjest_timetable.group_planning_manager")

        session = self.Session.create(
            {
                "semester_id": self.semester.id,
                "planning_mode": "pattern",
                "week_pattern_id": self.week_pattern.id,
                "weekday": "0",
                "slot_id": self.slot.id,
                "room_id": self.room_1.id,
                "teacher_ids": [(6, 0, [self.teacher.id])],
                "group_ids": [(6, 0, [self.group.id])],
            }
        )

        session.action_publish()

        published = self.SessionPublished.sudo().search([("semester_id", "=", self.semester.id)])
        self.assertEqual(len(published), 1)
        self.assertEqual(published.room_id.id, self.room_1.id)
        self.assertTrue(session.is_published)

        session.write({"room_id": self.room_2.id})

        published_after_draft_change = self.SessionPublished.sudo().search(
            [("semester_id", "=", self.semester.id)]
        )
        self.assertEqual(len(published_after_draft_change), 1)
        self.assertEqual(published_after_draft_change.room_id.id, self.room_1.id)

        session.action_publish()

        published_after_republish = self.SessionPublished.sudo().search(
            [("semester_id", "=", self.semester.id)]
        )
        self.assertEqual(len(published_after_republish), 1)
        self.assertEqual(published_after_republish.room_id.id, self.room_2.id)
