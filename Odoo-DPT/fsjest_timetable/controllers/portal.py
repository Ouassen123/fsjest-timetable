from odoo import http
from odoo.http import request


class FsjestTimetablePortal(http.Controller):
    @http.route(["/fsjest/timetable"], type="http", auth="user", website=True)
    def timetable(self, **kw):
        sessions = request.env["fsjest.session_published"].search(
            [], order="semester_id, date, week_pattern_id, weekday, slot_id"
        )
        return request.render(
            "fsjest_timetable.portal_my_fsjest_timetable_page", {"sessions": sessions}
        )
