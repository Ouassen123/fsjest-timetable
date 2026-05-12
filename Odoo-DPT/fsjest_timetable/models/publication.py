from odoo import api, fields, models


class FsjestPublication(models.Model):
    _name = "fsjest.publication"
    _description = "FSJEST Timetable Publication"
    _inherit = ["mail.thread"]

    name = fields.Char(required=True, index=True)
    semester_id = fields.Many2one("fsjest.semester", required=True, ondelete="cascade", index=True)
    version = fields.Integer(default=1)

    state = fields.Selection(
        [("draft", "Draft"), ("published", "Published"), ("archived", "Archived")],
        default="draft",
        tracking=True,
        index=True,
        required=True,
    )

    published_at = fields.Datetime(readonly=True)
    published_by = fields.Many2one("res.users", readonly=True)

    @api.model
    def _next_version(self, semester_id):
        last = self.search([("semester_id", "=", semester_id)], order="version desc", limit=1)
        return (last.version or 0) + 1

