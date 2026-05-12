import io

from odoo import http
from odoo.exceptions import AccessError, UserError
from odoo.http import request


class FsjestTimetableExportController(http.Controller):
    @http.route(
        ["/fsjest_timetable/export/published_xlsx/<int:semester_id>"],
        type="http",
        auth="user",
        website=False,
    )
    def export_published_xlsx(self, semester_id, **kw):
        try:
            import xlsxwriter  # pylint: disable=import-error
        except Exception as exc:
            raise UserError(
                "La dépendance Python 'xlsxwriter' n'est pas installée sur le serveur."
            ) from exc

        if not request.env.user.has_group("fsjest_timetable.group_planning_manager"):
            raise AccessError("Seuls les Planning Managers peuvent exporter en Excel.")

        semester = request.env["fsjest.semester"].browse(semester_id).exists()
        if not semester:
            return request.not_found()

        sessions = request.env["fsjest.session_published"].search(
            [("semester_id", "=", semester.id)],
            order="publication_id desc, date, week_pattern_id, weekday, slot_id, id",
        )

        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {"in_memory": True})
        sheet = workbook.add_worksheet("Published Sessions")

        header_fmt = workbook.add_format({"bold": True})

        headers = [
            "Publication",
            "Semester",
            "Element",
            "Teachers",
            "Groups",
            "Room",
            "Mode",
            "Week Pattern",
            "Weekday",
            "Slot",
            "Date",
            "State",
        ]

        for col, h in enumerate(headers):
            sheet.write(0, col, h, header_fmt)

        row = 1
        weekday_labels = dict(request.env["fsjest.session"]._fields["weekday"].selection)
        for s in sessions:
            sheet.write(row, 0, s.publication_id.display_name or "")
            sheet.write(row, 1, s.semester_id.display_name or "")
            sheet.write(row, 2, s.element_id.display_name or "")
            sheet.write(row, 3, ", ".join(s.teacher_ids.mapped("display_name")))
            sheet.write(row, 4, ", ".join(s.group_ids.mapped("display_name")))
            sheet.write(row, 5, s.room_id.display_name or "")
            sheet.write(row, 6, s.planning_mode or "")
            sheet.write(row, 7, s.week_pattern_id.display_name or "")
            sheet.write(row, 8, weekday_labels.get(s.weekday, s.weekday or ""))
            sheet.write(row, 9, s.slot_id.display_name or "")
            sheet.write(row, 10, str(s.date) if s.date else "")
            sheet.write(row, 11, s.state or "")
            row += 1

        sheet.freeze_panes(1, 0)
        sheet.autofilter(0, 0, max(row - 1, 0), len(headers) - 1)

        workbook.close()
        output.seek(0)

        filename = "published_sessions_%s.xlsx" % (semester.code or semester.id)
        return request.make_response(
            output.getvalue(),
            headers=[
                (
                    "Content-Type",
                    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                ),
                ("Content-Disposition", 'attachment; filename="%s"' % filename),
            ],
        )
