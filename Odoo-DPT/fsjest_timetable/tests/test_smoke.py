from odoo.tests.common import TransactionCase


class TestFsjestTimetableSmoke(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Semester = cls.env["fsjest.semester"]

    def test_module_models_load(self):
        self.assertEqual(self.Semester._name, "fsjest.semester")
