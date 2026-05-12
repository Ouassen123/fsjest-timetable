#!/usr/bin/env python3
"""
Script to create a test student portal user.
Run via: docker compose exec -T odoo python3 - <<'PY' ... (or odoo shell --execute)
"""

User = env["res.users"].sudo()
student_group = env.ref("fsjest_timetable.group_fsjest_student_portal")
portal_group = env.ref("base.group_portal")

u = User.search([("login", "=", "etudiant")], limit=1)
if u:
    u.unlink()
    print("Deleted existing user 'etudiant'")

u = User.create({
    "name": "Etudiant Test",
    "login": "etudiant",
    "email": "etudiant@example.com",
    "active": True,
    "groups_id": [(6, 0, [student_group.id, portal_group.id])],
})
u._change_password("etudiant")
print("Created student user: etudiant / etudiant")
print(f"User active: {u.active}, Groups: {u.groups_id.mapped('name')}")
