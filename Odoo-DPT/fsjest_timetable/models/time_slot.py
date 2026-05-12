from odoo import api, fields, models
from odoo.exceptions import ValidationError


class FsjestTimeSlot(models.Model):
    _name = "fsjest.time_slot"
    _description = "FSJEST Time Slot"

    name = fields.Char(required=True, index=True)
    sequence = fields.Integer(default=10)

    start_hour = fields.Float(required=True)
    end_hour = fields.Float(required=True)

    duration_minutes = fields.Integer(compute="_compute_duration_minutes", store=True)

    @api.depends("start_hour", "end_hour")
    def _compute_duration_minutes(self):
        for rec in self:
            rec.duration_minutes = int(round(max(0.0, rec.end_hour - rec.start_hour) * 60))

    @api.constrains("start_hour", "end_hour")
    def _check_standard_hours(self):
        for rec in self:
            if rec.start_hour is False or rec.end_hour is False:
                continue

            if rec.start_hour < 9.0 or rec.end_hour > 17.0:
                raise ValidationError("Les créneaux doivent être entre 09:00 et 17:00.")

            if rec.end_hour <= rec.start_hour:
                raise ValidationError("L'heure de fin doit être supérieure à l'heure de début.")

            if abs((rec.end_hour - rec.start_hour) - 1.0) > 1e-6:
                raise ValidationError("La durée d'un créneau doit être de 1 heure.")

            if abs(rec.start_hour - round(rec.start_hour)) > 1e-6 or abs(rec.end_hour - round(rec.end_hour)) > 1e-6:
                raise ValidationError("Les heures doivent être des heures pleines (ex: 9, 10, 11...).")

    @api.model
    def generate_standard_slots(self):
        existing = {
            (round(s.start_hour, 6), round(s.end_hour, 6))
            for s in self.search([("start_hour", ">=", 9.0), ("end_hour", "<=", 17.0)])
        }

        seq = 10
        to_create = []
        for h in range(9, 17):
            start = float(h)
            end = float(h + 1)
            key = (round(start, 6), round(end, 6))
            if key in existing:
                seq += 10
                continue
            to_create.append(
                {
                    "name": "%02d:00-%02d:00" % (h, h + 1),
                    "sequence": seq,
                    "start_hour": start,
                    "end_hour": end,
                }
            )
            seq += 10

        if to_create:
            self.create(to_create)
        return True

