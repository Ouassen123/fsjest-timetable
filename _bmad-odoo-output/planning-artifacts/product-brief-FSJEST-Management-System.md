📋 ODOO PRODUCT BRIEF

Dự án: FSJEST Management System
Phiên bản Odoo: 17.0 (Community)
Timeline: ~3 tháng (11–16 tuần), mục tiêu sẵn sàng trước kỳ học/semester tiếp theo

MODULES:
├── Core: base (Contacts), resource, calendar, mail, portal, website
├── OCA: (TBD)
└── Custom: fsjest_timetable, fsjest_portal (option), fsjest_import (option)

STAKEHOLDERS: 5
USER GROUPS: 5

---

# 1) Contexte & vision

## Vision
Digitaliser et automatiser la gestion académique pour offrir un emploi du temps dynamique, clair et sans conflits pour les étudiants et les professeurs.

## Problème
La planification manuelle entraîne:
- Chevauchements de cours (prof/salle/groupe)
- Mauvaise optimisation des salles (capacité / disponibilité)
- Manque de visibilité en temps réel
- Changements de dernière minute difficiles à gérer

## Périmètre Odoo
- Nouvelle implémentation Odoo (Odoo 17 Community)

---

# 2) Utilisateurs & parties prenantes

## Groupes utilisateurs (principaux)
| Groupe | Rôle | Écrans / fonctionnalités attendues | Volume |
|---|---|---|---:|
| Service Scolarité | Gestion centrale des données académiques | Inscriptions, groupes (TD/TP), cursus | ~10–20 |
| Responsable Planning | Création et optimisation des EDT | Générateur EDT, gestion conflits | 2–5 |
| Enseignants | Consultation + disponibilités + demandes | Mon planning, demandes d’absence/changement | ~200–400 |
| Étudiants | Consultation simple | Portail étudiant, EDT par groupe | ~5000+ |
| Logistique (Salles) | Gestion physique des salles | Salles, capacité, état | ~5 |

## Attentes & douleurs (top 3)
### Responsable Planning
- Attentes:
  - Détection automatique des chevauchements (prof dans 2 salles)
  - Optimisation des salles selon capacité
- Douleurs actuelles:
  - Erreurs humaines, saisie longue
  - Changements de dernière minute difficiles

### Enseignants
- Attentes:
  - EDT sur mobile
  - Alertes immédiates en cas de changement de salle
- Douleurs actuelles:
  - EDT papier/PDF obsolète
  - Manque de visibilité des salles libres

### Service Scolarité
- Attentes:
  - Centralisation des données (étudiants/profs/matières)
- Douleurs actuelles:
  - Données éparpillées (Excel + outils)
  - Rapports charge horaire difficiles

## Stakeholders
| Stakeholder | Intérêt / gain attendu | Influence |
|---|---|---|
| Direction (Doyen) | Pilotage, reporting performance, ROI | Haute |
| Service Scolarité | Productivité, fiabilité, réduction conflits | Haute |
| Responsable Planning | Outil central de génération/validation | Haute |
| Chefs de département | Arbitrages charge, contraintes pédagogiques | Haute |
| IT (Rida / KASH Platform) | Stabilité, sécurité, CI/CD, intégrations | Haute |

---

# 3) Exigences clés (résumé)

## Structure pédagogique
- Semestres: S1 à S6
- Modules/Éléments
- Groupes: sections CM + sous-groupes TD/TP

## Granularité planning
- Séances de 1h30 ou 2h
- Plages horaires fixes (ex: 08:30–10:00)

## Contraintes incontournables (MVP)
1. Non-chevauchement (Prof / Salle / Groupe)
2. Capacité salle >= taille groupe
3. Indisponibilités fixes des profs
4. Max 3 séances / jour / groupe
5. Réduction des “trous” (ex: éviter 4h d’attente)

## Workflow de changement
- Enseignant: demande
- Scolarité / Responsable planning: validation + publication

## Notifications
- Priorité: emails + notifications portail
- Phase 2 potentielle: WhatsApp / Telegram

## Portail / Auth
- Auth comptes Odoo standard (login email) pour le MVP

---

# 4) Module mapping & gap analysis (synthèse)

## Core (standard Odoo)
- `base` (Contacts): entités personnes
- `resource`: salles comme ressources planifiables (capacité)
- `calendar`: support d’événements (base planning)
- `mail`: notifications + activités
- `portal` + `website`: accès étudiants/enseignants

## Custom (à développer)
### `fsjest_timetable` (P1)
- Modèles: semestre, élément, groupe, séance, salle, indisponibilité, publication
- Détection conflits: prof/salle/groupe
- Règles: capacité, indispos, max/jour, anti-trous (heuristique)
- Workflow changement: demande -> validation -> publication
- Historique modifications
- Exports: PDF (P1)

### `fsjest_portal` (P1/P2)
- Vues “Mon EDT” (enseignant/étudiant)
- Vue EDT par groupe
- UX mobile-first

### `fsjest_import` (P2)
- Imports CSV/Excel + contrôles

## Gaps identifiés
- Pas de “timetabling optimizer” natif Odoo
- Nécessité d’un moteur règles/heuristique pour génération + validation
- Workflow métier et re-check conflits à implémenter

---

# 5) Scope MVP (In / Out)

## In scope (MVP)
- Référentiels académiques (semestre, modules/éléments, groupes)
- Salles & capacités
- Moteur planning + détection conflits + règles MVP
- Workflow demande/validation/publication
- Portail consultation EDT + notifications
- Export PDF

## Out of scope (MVP)
- Finance/achats/stock/crm
- SSO
- WhatsApp/Telegram (phase 2)
- Solveur d’optimisation avancé (phase 2 si besoin)

---

# 6) Hypothèses, contraintes & risques

## Hypothèses
- Données de base disponibles et nettoyées
- Plages horaires standardisées
- Utilisateurs formés

## Contraintes
- Équipe: 1 dev (Fullstack/DevOps)
- QA: validation par un utilisateur test Scolarité
- Infrastructure: Docker sur `srv-escolarite-fsjest`
- Date cible: ~3 mois

## Risques
- Qualité des données (Excel hétérogènes) impacte le MVP
- Complexité algorithmique (anti-trous, optimisation) -> nécessité d’heuristiques + contrôle humain
- Adoption: besoin d’un portail simple et rapide

---

# 7) Timeline & milestones (proposés)

## Phases
- Phase 1: Analysis & Design (2–3 semaines)
- Phase 2: Development (6–8 semaines)
- Phase 3: Testing & UAT (2–3 semaines)
- Phase 4: Training & Go-live (1–2 semaines)

## Milestones
| Milestone | Objectif | Date |
|---|---|---|
| M1 | PRD complet + modèle données + UX portail validés | TBD |
| M2 | `fsjest_timetable` (conflits + workflow + portail basique + PDF) | TBD |
| M3 | UAT OK (Scolarité + enseignants pilotes) | TBD |
| M4 | Go-live + hypercare | TBD |

---

# 8) Prochaines étapes recommandées

[1] Tạo PRD chi tiết (workflow create-odoo-prd)
[2] Phân tích Gap Analysis (workflow gap-analysis)
[3] Thiết kế kiến trúc (workflow create-odoo-addon)
[X] Quay về menu chính
