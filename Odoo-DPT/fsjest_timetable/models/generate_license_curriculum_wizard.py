import re

from odoo import fields, models


class FsjestGenerateLicenseCurriculumWizard(models.TransientModel):
    _name = "fsjest.generate_license_curriculum_wizard"
    _description = "FSJEST Generate Licence Curriculum Wizard"

    overwrite_existing = fields.Boolean(default=False)

    def _get_semester(self, code):
        Semester = self.env["fsjest.semester"]
        sem = Semester.search([("code", "=", code)], limit=1)
        if sem:
            return sem

        m = re.match(r"^S(\d+)$", code or "")
        if m:
            sem = Semester.search([("name", "ilike", f"Semestre {m.group(1)}")], limit=1)
            if sem:
                return sem

        return Semester.search([("name", "=", code)], limit=1)

    def _get_teacher(self, name):
        Partner = self.env["res.partner"]
        teacher = Partner.search(
            [("name", "=", name), ("fsjest_is_teacher", "=", True)],
            limit=1,
        )
        if teacher:
            return teacher
        return Partner.create(
            {
                "name": name,
                "fsjest_is_teacher": True,
                "teacher_status": "titulaire",
            }
        )

    def _get_department(self, name):
        Department = self.env["fsjest.department"]
        dep = Department.search([("name", "=", name)], limit=1)
        if dep:
            return dep
        return Department.create({"name": name, "active": True})

    def _get_program(self, code, name=None, coordinator_name=None, department_name=None):
        Program = self.env["fsjest.program"]
        program = Program.search([("code", "=", code)], limit=1)
        if program:
            if name and program.name != name:
                program.name = name
            if coordinator_name and (self.overwrite_existing or not program.coordinator_teacher_id):
                program.coordinator_teacher_id = self._get_teacher(coordinator_name).id
            if department_name and (self.overwrite_existing or not program.department_id):
                program.department_id = self._get_department(department_name).id
            return program

        vals = {"code": code, "name": name or code, "active": True}
        if coordinator_name:
            vals["coordinator_teacher_id"] = self._get_teacher(coordinator_name).id
        if department_name:
            vals["department_id"] = self._get_department(department_name).id
        return Program.create(vals)

    def _create_or_update_line(self, program, semester, line):
        Curriculum = self.env["fsjest.curriculum_line"]
        dom = [
            ("scope", "=", "license"),
            ("program_id", "=", program.id),
            ("semester_id", "=", semester.id),
            ("code", "=", line["code"]),
        ]
        existing = Curriculum.search(dom, limit=1)
        vals = {
            "scope": "license",
            "program_id": program.id,
            "semester_id": semester.id,
            "code": line["code"],
            "name": line["name"],
        }
        if existing:
            if self.overwrite_existing:
                existing.write(vals)
                return "updated"
            return "skipped"
        Curriculum.create(vals)
        return "created"

    def action_generate(self):
        self.ensure_one()

        datasets = {
            "EPI": {
                "name": "Etudes politiques et internationales",
                "coordinator": None,
                "department": None,
                "S1": [
                    {"code": "M111", "name": "Introduction à l’étude du Droit"},
                    {"code": "M116", "name": "Théorie générale du droit constitutionnel"},
                    {"code": "M112", "name": "Introduction à l’étude du droit musulman"},
                    {"code": "M113", "name": "Introduction à la science politique"},
                    {"code": "M114", "name": "Introduction à l’économie et à la gestion"},
                    {"code": "M115", "name": "Soft Skills (Méthodologie de travail universitaire)"},
                    {"code": "M117", "name": "Langues étrangères"},
                ],
                "S2": [
                    {"code": "M125", "name": "Théorie des obligations et des contrats"},
                    {"code": "M121", "name": "Les grands systèmes constitutionnels"},
                    {"code": "M127", "name": "Droit pénal général"},
                    {"code": "M122", "name": "Introduction aux relations internationales"},
                    {"code": "M123", "name": "L’organisation administrative"},
                    {"code": "M126", "name": "Langues étrangères"},
                    {"code": "M124", "name": "Soft Skills (Culture Digitale)"},
                ],
                "S3": [
                    {"code": "M231", "name": "Droit de la famille"},
                    {"code": "M233", "name": "Droit social"},
                    {"code": "M237", "name": "Droit international public"},
                    {"code": "M234", "name": "Finance publique"},
                    {"code": "M232", "name": "L’action administrative"},
                    {"code": "M236", "name": "Langues étrangères"},
                    {"code": "M235", "name": "Culture & art skills (Histoire, art et patrimoine du Maroc)"},
                ],
                "S4": [
                    {"code": "M244", "name": "Histoires des idées politiques"},
                    {"code": "M246", "name": "Organisation judiciaire"},
                    {"code": "M241", "name": "Droit foncier"},
                    {"code": "M243", "name": "Droits de l’homme et libertés publiques"},
                    {"code": "M245", "name": "Contentieux administratif et financier"},
                    {"code": "M242", "name": "Langues étrangères"},
                    {"code": "M247", "name": "Soft skills (Développement personnel)"},
                ],
                "S5": [
                    {"code": "M354", "name": "Sociologie politique"},
                    {"code": "M355", "name": "Droit parlementaire"},
                    {"code": "M357", "name": "Théories des relations internationales"},
                    {"code": "M352", "name": "Droit des organisations internationales"},
                    {"code": "M353", "name": "Analyse politique"},
                    {"code": "M351", "name": "Langues étrangères"},
                    {"code": "M356", "name": "Digital skills"},
                ],
                "S6": [
                    {"code": "M365", "name": "Justice constitutionnelle"},
                    {"code": "M357B", "name": "Droit diplomatique et consulaire"},
                    {"code": "M366", "name": "Droit international économique"},
                    {"code": "M363", "name": "ONU et gestion des crises internationales"},
                    {"code": "M361", "name": "Intelligence artificielle et politiques publiques"},
                    {"code": "M362", "name": "Langues étrangères (français/anglais)"},
                    {"code": "M364", "name": "Soft skills"},
                ],
            },
            "EAF": {
                "name": "Etudes administratives et financières",
                "coordinator": None,
                "department": None,
                "S1": [
                    {"code": "M111", "name": "Introduction à l’étude du Droit"},
                    {"code": "M116", "name": "Théorie générale du droit constitutionnel"},
                    {"code": "M112", "name": "Introduction à l’étude du droit musulman"},
                    {"code": "M113", "name": "Introduction à la science politique"},
                    {"code": "M114", "name": "Introduction à l’économie et à la gestion"},
                    {"code": "M115", "name": "Soft Skills (Méthodologie de travail universitaire)"},
                    {"code": "M117", "name": "Langues étrangères"},
                ],
                "S2": [
                    {"code": "M125", "name": "Théorie des obligations et des contrats"},
                    {"code": "M121", "name": "Les grands systèmes constitutionnels"},
                    {"code": "M127", "name": "Droit pénal général"},
                    {"code": "M122", "name": "Introduction aux relations internationales"},
                    {"code": "M123", "name": "L’organisation administrative"},
                    {"code": "M126", "name": "Langues étrangères"},
                    {"code": "M124", "name": "Soft Skills (Culture Digitale)"},
                ],
                "S3": [
                    {"code": "M231", "name": "Droit de la famille"},
                    {"code": "M233", "name": "Droit social"},
                    {"code": "M237", "name": "Droit international public"},
                    {"code": "M234", "name": "Finance publique"},
                    {"code": "M232", "name": "L’action administrative"},
                    {"code": "M236", "name": "Langues étrangères"},
                    {"code": "M235", "name": "Culture & art skills (Histoire, art et patrimoine du Maroc)"},
                ],
                "S4": [
                    {"code": "M244", "name": "Histoires des idées politiques"},
                    {"code": "M246", "name": "Organisation judiciaire"},
                    {"code": "M241", "name": "Droit foncier"},
                    {"code": "M243", "name": "Droits de l’homme et libertés publiques"},
                    {"code": "M245", "name": "Contentieux administratif et financier"},
                    {"code": "M242", "name": "Langues étrangères"},
                    {"code": "M247", "name": "Soft skills (Développement personnel)"},
                ],
                "S5": [
                    {"code": "M351", "name": "Les marchés publics"},
                    {"code": "M356", "name": "Droit fiscal"},
                    {"code": "M353", "name": "Gouvernance des services publics"},
                    {"code": "M352", "name": "Gouvernance territoriale"},
                    {"code": "M354", "name": "Finance locale"},
                    {"code": "M357", "name": "Langues étrangères"},
                    {"code": "M355", "name": "Digital Skills"},
                ],
                "S6": [
                    {"code": "M363", "name": "Comptabilité publique"},
                    {"code": "M366", "name": "Droit gouvernant et de l’environnement"},
                    {"code": "M367", "name": "Gestion des biens publics"},
                    {"code": "M361", "name": "Audit et contrôle de finance"},
                    {"code": "M362", "name": "Intelligence artificielle et administration numérique"},
                    {"code": "M365", "name": "Langues étrangères"},
                    {"code": "M364", "name": "Droit, Climat et Citoyenneté"},
                ],
            },
            "DFA": {
                "name": "Droit financier et des affaires",
                "coordinator": "Pr. EL ALAOUI Faiza",
                "department": "Droit Privé",
                "S1": [
                    {"code": "M111", "name": "Introduction à l’étude du droit"},
                    {"code": "M112", "name": "Introduction à l’étude du droit musulman"},
                    {"code": "M113", "name": "Sociologie du droit"},
                    {"code": "M114", "name": "Introduction aux sciences politiques"},
                    {"code": "M115", "name": "Théorie générale du droit constitutionnel"},
                    {"code": "M116", "name": "Langues étrangères (anglais, français, espagnol)"},
                    {"code": "M117", "name": "Méthodologie de travail universitaire"},
                ],
                "S2": [
                    {"code": "M121", "name": "Droit commercial fondamental"},
                    {"code": "M122", "name": "Théorie générale des obligations et des contrats"},
                    {"code": "M125", "name": "Droit pénal général"},
                    {"code": "M123", "name": "Introduction aux relations internationales"},
                    {"code": "M127", "name": "L'organisation administrative"},
                    {"code": "M124", "name": "Langues étrangères"},
                    {"code": "M126", "name": "Compétences numériques"},
                ],
                "S3": [
                    {"code": "M231", "name": "Droit de la famille"},
                    {"code": "M233", "name": "Droit social"},
                    {"code": "M236", "name": "Droit pénal spécial"},
                    {"code": "M237", "name": "Finances publiques"},
                    {"code": "M234", "name": "L'action administrative"},
                    {"code": "M235", "name": "Langues étrangères"},
                    {"code": "M232", "name": "Culture and art skills"},
                ],
                "S4": [
                    {"code": "M247", "name": "Droit des sociétés"},
                    {"code": "M243", "name": "Organisation judiciaire"},
                    {"code": "M244", "name": "Droits de l'Homme et libertés publiques"},
                    {"code": "M241", "name": "Droit foncier"},
                    {"code": "M245", "name": "Contentieux administratif"},
                    {"code": "M242", "name": "Développement personnel"},
                    {"code": "M246", "name": "Langues étrangères"},
                ],
                "S5": [
                    {"code": "M352", "name": "Droit des entreprises en difficultés"},
                    {"code": "M353", "name": "Contrats nommés et bancaires"},
                    {"code": "M351", "name": "Droit des assurances"},
                    {"code": "M356", "name": "Instruments de paiement et de crédit"},
                    {"code": "M357", "name": "Droit maritime"},
                    {"code": "M355", "name": "Langues étrangères"},
                    {"code": "M354", "name": "Algorithmique et programmation en python"},
                ],
                "S6": [
                    {"code": "M367", "name": "Procédure civile"},
                    {"code": "M361", "name": "Droit de la propriété intellectuelle"},
                    {"code": "M365", "name": "Droit de la concurrence"},
                    {"code": "M366", "name": "Droit du numérique et de l'intelligence artificielle"},
                    {"code": "M363", "name": "Entrepreneuriat et startup"},
                    {"code": "M362", "name": "Langues étrangères"},
                    {"code": "M364", "name": "Droit, civisme et citoyenneté"},
                ],
            },
            "MDJ": {
                "name": "Métiers du droit et de la justice",
                "coordinator": "Pr. MASRAR Soufiane",
                "department": "Droit Privé",
                "S1": [
                    {"code": "M111", "name": "Introduction à l’étude du droit"},
                    {"code": "M112", "name": "Introduction à l’étude du droit musulman"},
                    {"code": "M113", "name": "Sociologie du droit"},
                    {"code": "M114", "name": "Introduction aux sciences politiques"},
                    {"code": "M115", "name": "Théorie générale du droit constitutionnel"},
                    {"code": "M116", "name": "Langues étrangères (anglais, français, espagnol)"},
                    {"code": "M117", "name": "Méthodologie de travail universitaire"},
                ],
                "S2": [
                    {"code": "M121", "name": "Droit commercial fondamental"},
                    {"code": "M122", "name": "Théorie générale des obligations et des contrats"},
                    {"code": "M125", "name": "Droit pénal général"},
                    {"code": "M123", "name": "Introduction aux relations internationales"},
                    {"code": "M127", "name": "L'organisation administrative"},
                    {"code": "M124", "name": "Langues étrangères"},
                    {"code": "M126", "name": "Compétences numériques"},
                ],
                "S3": [
                    {"code": "M231", "name": "Droit de la famille"},
                    {"code": "M233", "name": "Droit social"},
                    {"code": "M236", "name": "Droit pénal spécial"},
                    {"code": "M237", "name": "Finances publiques"},
                    {"code": "M234", "name": "L'action administrative"},
                    {"code": "M235", "name": "Langues étrangères"},
                    {"code": "M232", "name": "Culture and art skills"},
                ],
                "S4": [
                    {"code": "M247", "name": "Droit des sociétés"},
                    {"code": "M243", "name": "Organisation judiciaire"},
                    {"code": "M244", "name": "Droits de l'Homme et libertés publiques"},
                    {"code": "M241", "name": "Droit foncier"},
                    {"code": "M245", "name": "Contentieux administratif"},
                    {"code": "M242", "name": "Développement personnel"},
                    {"code": "M246", "name": "Langues étrangères"},
                ],
                "S5": [
                    {"code": "M357", "name": "Droit international privé"},
                    {"code": "M356", "name": "Droits réels"},
                    {"code": "M352", "name": "La responsabilité civile"},
                    {"code": "M351", "name": "Contrats nommés et bancaires"},
                    {"code": "M353", "name": "Droit de l’écologie et des énergies renouvelables"},
                    {"code": "M354", "name": "Langues Étrangères"},
                    {"code": "M355", "name": "Digital Skills II : Excel avancé"},
                ],
                "S6": [
                    {"code": "M365", "name": "Procédure civile"},
                    {"code": "M367", "name": "Procédure pénale"},
                    {"code": "M363", "name": "Droit des successions et droits patrimoniaux"},
                    {"code": "M364", "name": "Les modes alternatifs de règlement des litiges"},
                    {"code": "M362", "name": "Droit du numérique et de l'intelligence artificielle"},
                    {"code": "M361", "name": "Langues Étrangères"},
                    {"code": "M366", "name": "Droit, civisme et citoyenneté"},
                ],
            },
        }

        created = 0
        updated = 0
        skipped = 0
        missing_semesters = 0
        for program_code, data in datasets.items():
            program = self._get_program(
                program_code,
                data.get("name"),
                coordinator_name=data.get("coordinator"),
                department_name=data.get("department"),
            )
            for sem_code in ["S1", "S2", "S3", "S4", "S5", "S6"]:
                semester = self._get_semester(sem_code)
                if not semester:
                    missing_semesters += len(data.get(sem_code, []))
                    continue
                for line in data.get(sem_code, []):
                    res = self._create_or_update_line(program, semester, line)
                    if res == "created":
                        created += 1
                    elif res == "updated":
                        updated += 1
                    else:
                        skipped += 1

        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": "Licence curriculum generated",
                "message": (
                    f"Created {created} curriculum lines. "
                    f"Updated {updated}. "
                    f"Skipped {skipped} (already exists). "
                    f"Missing semesters: {missing_semesters} lines skipped."
                ),
                "sticky": False,
            },
        }
