from odoo import fields, models
from odoo.exceptions import AccessError


class FsjestSemester(models.Model):
    _name = "fsjest.semester"
    _description = "FSJEST Semester"

    code = fields.Char(required=True, index=True)
    name = fields.Char(required=True, index=True)

    _sql_constraints = [
        ("uniq_semester_code", "unique(code)", "Semester code must be unique."),
    ]

    def action_export_published_xlsx(self):
        self.ensure_one()
        if not self.env.user.has_group("fsjest_timetable.group_planning_manager"):
            raise AccessError("Seuls les Planning Managers peuvent exporter en Excel.")
        return {
            "type": "ir.actions.act_url",
            "url": "/fsjest_timetable/export/published_xlsx/%s" % self.id,
            "target": "self",
        }
