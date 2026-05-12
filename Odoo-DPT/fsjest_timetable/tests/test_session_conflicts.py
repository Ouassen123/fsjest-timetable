from odoo.exceptions import ValidationError
from odoo.tests.common import TransactionCase


class TestFsjestSessionConflicts(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()

        cls.Semester = cls.env["fsjest.semester"]
        cls.WeekPattern = cls.env["fsjest.week_pattern"]
        cls.TimeSlot = cls.env["fsjest.time_slot"]
        cls.AcademicDay = cls.env["fsjest.academic_day"]
        cls.Room = cls.env["fsjest.room"]
        cls.Group = cls.env["fsjest.group"]
        cls.Partner = cls.env["res.partner"]
        cls.Session = cls.env["fsjest.session"]
        cls.Unavailability = cls.env["fsjest.teacher_unavailability"]

        cls.semester = cls.Semester.create({"code": "S1", "name": "S1"})
        cls.week_pattern = cls.WeekPattern.create(
            {"name": "Week A", "code": "A", "semester_id": cls.semester.id}
        )
        cls.slot = cls.TimeSlot.create(
            {"name": "08:00-10:00", "start_hour": 8.0, "end_hour": 10.0}
        )
        cls.room = cls.Room.create({"name": "Room 101"})
        cls.group = cls.Group.create({"name": "G1", "semester_id": cls.semester.id, "size": 30})
        cls.teacher = cls.Partner.create({"name": "Prof A"})

        cls.monday_date = "2026-05-18"
        cls.AcademicDay.create(
            {
                "date": cls.monday_date,
                "semester_id": cls.semester.id,
                "week_pattern_id": cls.week_pattern.id,
                "is_open": True,
            }
        )

    def test_pattern_conflict_same_room(self):
        self.Session.create(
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

        with self.assertRaises(ValidationError):
            self.Session.create(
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

    def test_pattern_vs_dated_conflict_same_room(self):
        self.Session.create(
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

        with self.assertRaises(ValidationError):
            self.Session.create(
                {
                    "semester_id": self.semester.id,
                    "planning_mode": "dated",
                    "date": self.monday_date,
                    "slot_id": self.slot.id,
                    "room_id": self.room.id,
                    "teacher_ids": [(6, 0, [self.teacher.id])],
                    "group_ids": [(6, 0, [self.group.id])],
                }
            )

    def test_teacher_unavailability_blocks_session(self):
        self.Unavailability.create(
            {
                "teacher_id": self.teacher.id,
                "week_pattern_id": self.week_pattern.id,
                "weekday": "0",
                "time_slot_id": self.slot.id,
            }
        )

        with self.assertRaises(ValidationError):
            self.Session.create(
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
