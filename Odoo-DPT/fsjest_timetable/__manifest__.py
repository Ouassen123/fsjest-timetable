{
    "name": "FSJEST Timetable",
    "version": "17.0.1.0.0",
    "category": "Education",
    "summary": "Academic timetable management (A/B week patterns, exceptions, portal, PDF)",
    "description": """
FSJEST Timetable

Academic reference data and timetable planning for Odoo 17 Community.
- Week pattern (A/B) + dated exceptions
- Teachers/Rooms/Groups scheduling
- Change requests workflow
- Portal consultation and PDF export (MVP)
""",
    "author": "Rida",
    "website": "",
    "license": "LGPL-3",
    "depends": [
        "base",
        "mail",
        "portal",
        "website",
        "calendar",
        "resource",
    ],
    "data": [
        "security/fsjest_timetable_security.xml",
        "security/ir.model.access.csv",
        "security/fsjest_timetable_rules.xml",
        "reports/fsjest_timetable_report_actions.xml",
        "reports/fsjest_timetable_report_templates.xml",
        "views/fsjest_timetable_views.xml",
        "views/fsjest_teacher_management_views.xml",
        "views/fsjest_timetable_portal.xml",
    ],
    "installable": True,
    "application": False,
    "auto_install": False,
}
