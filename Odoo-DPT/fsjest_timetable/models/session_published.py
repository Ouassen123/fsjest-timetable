from odoo import api, fields, models
from odoo.exceptions import AccessError


class FsjestSessionPublished(models.Model):
    _name = "fsjest.session_published"
    _description = "FSJEST Published Session"

    def _check_publish_write_access(self):
        if self.env.su or self.env.context.get("fsjest_publish"):
            return
        raise AccessError("Published sessions are read-only.")

    publication_id = fields.Many2one("fsjest.publication", required=True, ondelete="cascade", index=True)
    semester_id = fields.Many2one(related="publication_id.semester_id", store=True, index=True)

    name = fields.Char(index=True)
    element_id = fields.Many2one("fsjest.academic_element", ondelete="restrict", index=True)

    session_kind = fields.Selection(
        [("course", "Course"), ("td", "TD"), ("exam", "Exam")],
        default="course",
        required=True,
        index=True,
    )

    teacher_ids = fields.Many2many("res.partner", relation="fsjest_session_pub_teacher_rel")
    group_ids = fields.Many2many("fsjest.group", relation="fsjest_session_pub_group_rel")
    room_id = fields.Many2one("fsjest.room", ondelete="restrict", index=True)

    planning_mode = fields.Selection([("pattern", "Pattern"), ("dated", "Dated")], required=True, index=True)

    week_pattern_id = fields.Many2one("fsjest.week_pattern", ondelete="restrict", index=True)
    weekday = fields.Selection(
        [("0", "Monday"), ("1", "Tuesday"), ("2", "Wednesday"), ("3", "Thursday"), ("4", "Friday"), ("5", "Saturday"), ("6", "Sunday")],
        index=True,
    )
    slot_id = fields.Many2one("fsjest.time_slot", ondelete="restrict", index=True)

    date = fields.Date(index=True)

    date_start = fields.Datetime(index=True)
    date_end = fields.Datetime(index=True)

    override_conflict = fields.Boolean()
    override_reason = fields.Text()

    state = fields.Selection(
        [("draft", "Draft"), ("to_publish", "To Publish"), ("cancelled", "Cancelled")],
        default="draft",
        index=True,
        required=True,
    )

    @api.model_create_multi
    def create(self, vals_list):
        self._check_publish_write_access()
        return super().create(vals_list)

    def write(self, vals):
        self._check_publish_write_access()
        return super().write(vals)

    def unlink(self):
        self._check_publish_write_access()
        return super().unlink()

