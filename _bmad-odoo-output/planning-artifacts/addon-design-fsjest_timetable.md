# Addon Design — fsjest_timetable

## 1) Scope
Addon Odoo 17 Community pour gérer le référentiel académique et la planification hebdomadaire (semaine type A/B + exceptions), avec détection de conflits prof/salle/groupe, workflow de changement, portail et export PDF.

## 2) Dépendances
- base
- mail
- portal
- website
- calendar
- resource

## 3) Modèles (résumé)
- fsjest.semester
- fsjest.academic_element
- fsjest.group (_parent_store)
- fsjest.room (_inherits resource.resource)
- fsjest.time_slot
- fsjest.week_pattern
- fsjest.academic_day
- fsjest.session (draft)
- fsjest.publication
- fsjest.session_published (snapshot)
- fsjest.change_request

## 4) Conventions
- Odoo 17: pas d’attrs/states, utiliser invisible="...".
- OCA structure.

## 5) Performance (orientations)
- Index composite pour pattern: (semester_id, planning_mode, week_pattern_id, weekday, slot_id)
- Index M2M: rel teacher/group
- (Phase 2) GiST/tsrange pour exceptions datées

## 6) Sécurité
- Groupes: super admin, planning, logistics, teacher portal, student portal
- Record rules: published sessions filtrées pour portail

