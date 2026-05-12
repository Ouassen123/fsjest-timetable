from odoo import models


class FsjestGenerateTimeSlotsWizard(models.TransientModel):
    _name = "fsjest.generate_time_slots_wizard"
    _description = "FSJEST Generate Time Slots Wizard"

    def action_generate(self, *args, **kwargs):
        self.env["fsjest.time_slot"].generate_standard_slots()
        return {"type": "ir.actions.act_window_close"}
