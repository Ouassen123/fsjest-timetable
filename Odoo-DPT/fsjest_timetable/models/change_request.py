from odoo import api, fields, models


class FsjestChangeRequest(models.Model):
    _name = "fsjest.change_request"
    _description = "FSJEST Change Request"
    _inherit = ["mail.thread", "mail.activity.mixin"]

    name = fields.Char(required=True, index=True)
    requester_id = fields.Many2one(
        "res.partner",
        required=True,
        default=lambda self: self.env.user.partner_id,
        ondelete="restrict",
        index=True,
    )

    session_id = fields.Many2one("fsjest.session", ondelete="cascade", index=True)
    reason = fields.Text(required=True)

    state = fields.Selection(
        [("to_review", "To Review"), ("approved", "Approved"), ("rejected", "Rejected"), ("applied", "Applied")],
        default="to_review",
        tracking=True,
        index=True,
        required=True,
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get("name"):
                vals["name"] = "Change Request"
        return super().create(vals_list)

