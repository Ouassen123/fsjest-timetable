from odoo import api, fields, models


class FsjestRoom(models.Model):
    _name = "fsjest.room"
    _description = "FSJEST Room"
    _inherits = {"resource.resource": "resource_id"}
    _order = "name"

    resource_id = fields.Many2one(
        "resource.resource",
        required=True,
        ondelete="cascade",
    )

    @api.model_create_multi
    def create(self, vals_list):
        Resource = self.env["resource.resource"]
        for vals in vals_list:
            if not vals.get("resource_id"):
                resource_vals = {}
                resource_vals["name"] = vals.get("name") or "Room"
                vals["resource_id"] = Resource.create(resource_vals).id
        return super().create(vals_list)

    room_type = fields.Selection(
        [("salle", "Salle"), ("amphi", "Amphi")],
        default="salle",
        required=True,
        index=True,
    )

    state = fields.Selection(
        [("available", "Available"), ("maintenance", "Maintenance"), ("closed", "Closed")],
        default="available",
        required=True,
        index=True,
    )
    location = fields.Char()

    capacity = fields.Integer(default=0, index=True)
