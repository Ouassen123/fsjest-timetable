📋 ODOO PRD SUMMARY

PRD: PRD-FSJEST-Management-System-v1.0
Version: 1.0
Date: 2026-05-02
Auteur: Rida

REQUIREMENTS:
├── Functional: 14 items
├── Technical: 15 items
└── NFR: 9 items

MODULES: base, resource, calendar, mail, portal, website, (custom) fsjest_timetable (+ fsjest_portal, fsjest_import option)
INTEGRATIONS: 3
CUSTOM DEV: 3 modules (+ PDF templates)

---

# PRD — FSJEST Management System (Odoo 17 Community)

## 1) Objectif & contexte

### 1.1 Objectif (résumé)
Développer un système de gestion académique sous Odoo 17 Community pour automatiser la planification des cours par semestres et groupes (CM/TD/TP), garantissant l'absence de conflits et une consultation fluide via un portail dédié avec export PDF.

### 1.2 Problèmes à résoudre
- Chevauchements (prof/salle/groupe) liés à la planification manuelle
- Mauvaise optimisation des salles (capacité / disponibilité)
- Manque de visibilité temps réel
- Gestion des changements de dernière minute (rattrapages/examens)

### 1.3 Périmètre
- Nouvelle implémentation Odoo 17 Community
- MVP orienté “manuel avec contrôles” (pas d’optimiseur automatique en phase 1)

---

## 2) Parties prenantes & utilisateurs

### 2.1 Stakeholders
| Stakeholder | Intérêt / gain | Influence |
|---|---|---|
| Direction (Doyen) | Pilotage, reporting, ROI | Haute |
| Service Scolarité | Fiabilité, centralisation, productivité | Haute |
| Responsable Planning | Production & publication EDT | Haute |
| Chefs de département | Arbitrages (charges/contraintes) | Haute |
| IT (Rida / KASH Platform) | Sécurité, maintenabilité, déploiement | Haute |

### 2.2 Groupes utilisateurs
| Groupe | Rôle | Besoins clés | Volume |
|---|---|---|---:|
| Service Scolarité | Administrer données académiques + valider | Paramétrage, validations, publication | ~10–20 |
| Responsable Planning | Construire l’EDT | Création séances, gestion conflits, versions | 2–5 |
| Enseignants | Consulter + demander changements | “Mon EDT”, demandes d’absence/changement | ~200–400 |
| Étudiants | Consulter | “Mon EDT”, EDT par groupe, PDF | ~5000+ |
| Logistique (Salles) | Gérer salles/capacités | Référentiel salles, état | ~5 |

---

## 3) Personas & droits (RBAC)

### 3.1 Rôles
- Super-Admin
- Admin IT
- Scolarité / Responsable planning (éditeur planning)
- Enseignant (portail)
- Étudiant (portail)
- Logistique (référentiel salles)

### 3.2 Règles clés
- Conflits (prof/salle/groupe, capacité, max/jour, indispo prof) sont **bloquants** pour Scolarité/Planning.
- Override autorisé **uniquement** à Super-Admin, avec motif obligatoire et traçabilité.

---

## 4) Parcours (user journeys) — MVP

### 4.1 Création et publication d’un EDT (Scolarité/Planning)
1. Préparer référentiels (semestre, modules/éléments, groupes, effectifs, enseignants)
2. Définir salles + capacités + indisponibilités enseignants
3. Définir slots horaires fixes + semaines types (A/B)
4. Créer séances (groupe(s) + enseignant(s) + salle + slot)
5. Validation en temps réel des règles + conflits
6. Publier une version
7. Portail: étudiants/enseignants consultent + export PDF

### 4.2 Demande de changement (enseignant)
1. Enseignant soumet une demande (motif, proposition date/slot/salle si autorisé)
2. Scolarité/Planning analyse et applique (ou refuse)
3. Re-check des conflits
4. Publication nouvelle version + notification

### 4.3 Exceptions (rattrapages / examens)
1. Création d’une séance datée (hors pattern hebdomadaire) dans la période
2. Validation règles
3. Publication + notification

---

## 5) Exigences fonctionnelles (FR)

> Format: FR-CUSTOM-xxx
> - Priorité: P1/P2/P3
> - Acceptance Criteria (GIVEN-WHEN-THEN)

### FR-CUSTOM-001: Référentiel académique
- Priorité: P1
- Acceptance Criteria:
```gherkin
GIVEN un utilisateur avec rôle Scolarité
WHEN il crée/édite semestres, modules/éléments et groupes (CM/TD/TP) avec effectifs
THEN ces données sont enregistrées, validées (champs obligatoires) et disponibles pour la planification
```

### FR-CUSTOM-002: Gestion enseignants + indisponibilités
- Priorité: P1
- Acceptance Criteria:
```gherkin
GIVEN un enseignant avec une indisponibilité enregistrée
WHEN un utilisateur Planning tente de planifier une séance sur ce créneau
THEN le système bloque la sauvegarde et affiche la raison de conflit
```

### FR-CUSTOM-003: Gestion des salles (capacité / état)
- Priorité: P1
- Acceptance Criteria:
```gherkin
GIVEN une salle avec capacité N et un groupe avec effectif M
WHEN un planificateur affecte ce groupe à cette salle
THEN si M > N la sauvegarde est bloquée et le conflit est enregistré
```

### FR-CUSTOM-004: Slots horaires fixes + calendrier de semestre
- Priorité: P1
- Acceptance Criteria:
```gherkin
GIVEN des plages horaires fixes configurées et une période de semestre active
WHEN un planificateur crée une séance
THEN la séance doit correspondre à un slot valide et à une période autorisée
```

### FR-CUSTOM-005: Création/édition d’une séance
- Priorité: P1
- Acceptance Criteria:
```gherkin
GIVEN des enseignants, groupes, salles et slots existants
WHEN un planificateur crée une séance avec teacher_ids, group_ids, room_id et slot
THEN la séance est persistée et visible dans les vues planning (brouillon)
```

### FR-CUSTOM-006: Détection conflits prof/salle/groupe + override Super-Admin
- Priorité: P1
- Acceptance Criteria:
```gherkin
GIVEN deux séances qui se chevauchent sur un même enseignant OU une même salle OU un même groupe
WHEN un planificateur (Scolarité/Planning) tente de sauvegarder la seconde séance
THEN le système bloque la sauvegarde et détaille le conflit

GIVEN un conflit détecté
WHEN un Super-Admin choisit de passer outre avec un motif
THEN la séance est sauvegardée, le motif est requis, et l’override est tracé (auteur/date)
```

### FR-CUSTOM-007: Règle max 3 séances/jour/groupe
- Priorité: P1
- Acceptance Criteria:
```gherkin
GIVEN un groupe ayant déjà 3 séances planifiées le même jour
WHEN un planificateur tente d’ajouter une 4ème séance
THEN le système bloque la sauvegarde et indique la règle violée
```

### FR-CUSTOM-008: Indicateur “anti-trous” (heuristique)
- Priorité: P1
- Acceptance Criteria:
```gherkin
GIVEN un planning (brouillon ou publié) pour un groupe
WHEN le planificateur consulte l’analyse de qualité
THEN le système calcule et affiche les “trous” significatifs et les séances concernées
```

### FR-CUSTOM-009: Workflow demande de changement (enseignant → validation)
- Priorité: P1
- Acceptance Criteria:
```gherkin
GIVEN un enseignant portail authentifié
WHEN il soumet une demande de changement avec motif
THEN la demande est créée avec statut "to_review" et visible par Scolarité/Planning

GIVEN une demande en attente
WHEN Scolarité/Planning approuve et applique un changement
THEN le système re-valide les conflits, met à jour la séance, et prépare une publication
```

### FR-CUSTOM-010: Publication versionnée + historique
- Priorité: P1
- Acceptance Criteria:
```gherkin
GIVEN un ensemble de séances en brouillon
WHEN Scolarité/Planning publie l’EDT
THEN une version publiée est créée, horodatée, et consultable (version courante + historique)
```

### FR-CUSTOM-011: Portail “Mon EDT” (étudiant/enseignant) + vue par groupe
- Priorité: P1
- Acceptance Criteria:
```gherkin
GIVEN un étudiant authentifié (portail)
WHEN il ouvre "Mon EDT"
THEN il voit uniquement les séances du/des groupe(s) qui lui sont assignés sur la version publiée

GIVEN un enseignant authentifié
WHEN il ouvre "Mon EDT"
THEN il voit uniquement les séances où il est affecté (y compris co-enseignement)
```

### FR-CUSTOM-012: Notifications (email + portail)
- Priorité: P1
- Acceptance Criteria:
```gherkin
GIVEN une nouvelle version publiée qui modifie des séances
WHEN la publication est confirmée
THEN les utilisateurs impactés reçoivent une notification portail et un email
```

### FR-CUSTOM-013: Export PDF
- Priorité: P1
- Acceptance Criteria:
```gherkin
GIVEN une version publiée et un filtre (par groupe / par enseignant)
WHEN l’utilisateur déclenche l’export PDF
THEN le PDF est généré via wkhtmltopdf et reflète strictement la version publiée et la période sélectionnée
```

### FR-CUSTOM-014: Reporting basique
- Priorité: P2
- Acceptance Criteria:
```gherkin
GIVEN un semestre sélectionné
WHEN un utilisateur habilité consulte les rapports
THEN il voit la charge horaire par enseignant et l’occupation des salles avec filtres
```

---

## 6) Exigences de données (high-level)

### 6.1 Modèle (conceptuel)
- Semestre
- Module/Élément
- Groupe (CM/TD/TP) + effectif
- Enseignant
- Salle + capacité
- Slot horaire
- Séance (session)
  - `teacher_ids` Many2many (co-enseignement)
  - `group_ids` Many2many (fusion de groupes)
  - `room_id` Many2one
  - Pattern semaine type A/B + exceptions datées
- Demande de changement
- Publication / version

---

## 7) Exigences techniques (TR)

### 7.1 Odoo configuration
| ID | Exigence | Détails |
|---|---|---|
| TR-001 | Odoo | 17.0 Community |
| TR-002 | PostgreSQL | 16 |
| TR-003 | Python | 3.10+ |
| TR-004 | Déploiement | Docker sur `srv-escolarite-fsjest` |
| TR-005 | HTTPS | Caddy (`fsjest-caddy`) + Let’s Encrypt |
| TR-006 | Email | SMTP sortant configuré |
| TR-007 | PDF | wkhtmltopdf dans l’image Docker |
| TR-008 | Filestore | Volume persistant sur stockage rapide (SSD recommandé) |

### 7.2 Custom development
| ID | Module | Complexity | Effort |
|---|---|---|---|
| TR-DEV-001 | fsjest_timetable | Haute | 25–40 jours |
| TR-DEV-002 | fsjest_portal (option MVP) | Moyenne | 10–15 jours |
| TR-DEV-003 | fsjest_import (P2) | Moyenne | 5–10 jours |
| TR-DEV-004 | PDF templates | Moyenne | 5–8 jours |

### 7.3 Integrations
| ID | Système | Méthode | Description |
|---|---|---|---|
| TR-INT-001 | SMTP | SMTP | Notifications email |
| TR-INT-002 | Imports | Fichiers | CSV/Excel référentiels |
| TR-INT-003 | (Phase 2) WhatsApp/Telegram | API | Alertes urgentes |

---

## 8) NFR (non-fonctionnel)
| ID | Type | Exigence |
|---|---|---|
| NFR-001 | Performance | Portail/EDT < 2s; validation conflits < 500ms cas courant |
| NFR-002 | Charge | 5000+ étudiants, 200–400 enseignants |
| NFR-003 | Disponibilité | 99.5% hors maintenances |
| NFR-004 | Sécurité | HTTPS obligatoire |
| NFR-005 | 2FA | Obligatoire pour Admin et Scolarité dès MVP |
| NFR-006 | RBAC | Permissions strictes + séparation rôles |
| NFR-007 | Traçabilité | Historique versions + audit overrides |
| NFR-008 | Sauvegarde | Backup DB + filestore + procédure restauration |
| NFR-009 | Maintenabilité | Standards Odoo 17 + OCA; tests minimaux sur règles conflits |

---

## 9) Scope, exclusions, risques

### 9.1 In scope (MVP)
- Planning hebdomadaire récurrent (A/B) + exceptions datées
- Workflow de changement + publication versionnée
- Portail + notifications + export PDF

### 9.2 Out of scope (MVP)
- Optimisation automatique/solveur
- WhatsApp/Telegram
- Modules business (sale/purchase/account/stock)

### 9.3 Risques
- Données sources hétérogènes (qualité import)
- Volume PDF (I/O) → filestore sur SSD + éventuel batch
- Complexité règles (anti-trous) → heuristique + visibilité violations

---

## 10) Planning (macro)
- Phase 1: Analysis & Design (2–3 semaines)
- Phase 2: Development (6–8 semaines)
- Phase 3: Testing & UAT (2–3 semaines)
- Phase 4: Training & Go-live (1–2 semaines)

---

## 11) Checklist PRD
- [ ] Tất cả FR có Acceptance Criteria
- [ ] Technical requirements đầy đủ
- [ ] NFR được xác định
- [ ] Stakeholders review
