---
stepsCompleted: [1, 2, 3, 4, 5, 6, 7, 8]
inputDocuments:
  - c:\Users\viet\Desktop\projet 301\_bmad-odoo-output\planning-artifacts\product-brief-FSJEST-Management-System.md
  - c:\Users\viet\Desktop\projet 301\_bmad-odoo-output\planning-artifacts\prd-FSJEST-Management-System.md
  - c:\Users\viet\Desktop\projet 301\_bmad-odoo-output\planning-artifacts\addon-design-fsjest_timetable.md
workflowType: 'architecture'
project_name: 'FSJEST Management System'
user_name: 'Rida'
date: '2026-05-02'
lastStep: 8
status: 'complete'
completedAt: '2026-05-02'
---

# Architecture Decision Document

_This document builds collaboratively through step-by-step discovery. Sections are appended as we work through each architectural decision together._

## Project Context Analysis

### Requirements Overview

**Functional Requirements (architectural implications):**
- Academic master data (semesters, elements, groups with CM/TD/TP hierarchy) implies:
  - hierarchical group model (parent/child) that affects conflict validation and portal filtering
  - import pipeline (phase 2) and data integrity checks
- Planning model must support two modes:
  - weekly recurring (week pattern A/B + weekday + fixed time slot)
  - dated exceptions (make-up classes / exams)
- Conflict detection must be real-time at write-time and include:
  - room conflicts, teacher conflicts (M2M), group conflicts (M2M + ancestor/descendant rules)
  - capacity rule (room capacity vs group sizes, including merged groups)
  - max 3 sessions/day/group
  - teacher unavailability (calendar/resource availability or dedicated model)
- Publishing requires immutable, versioned history:
  - draft planning may evolve while portal shows the latest published snapshot only
- Change request workflow introduces:
  - portal write capability for teachers (limited)
  - review/approval/apply actions for planning staff
  - re-validation of conflicts on apply + notification
- Portal and PDF output are P1:
  - portal must read published data only and enforce strict record rules
  - PDF generation must be consistent with the published snapshot and performant under heavy usage

**Non-Functional Requirements (architecture drivers):**
- Performance:
  - portal response time target < 2s
  - conflict validation must be fast (write-time constraint) and designed to avoid N+1 queries
- Security:
  - HTTPS mandatory
  - 2FA mandatory for Admin & Scolarité/Planning roles
  - strict RBAC + record rules for portal users
  - override of conflicts only by Super-Admin with required reason + audit trail
- Reliability & operations:
  - Docker deployment on srv-escolarite-fsjest
  - Postgres 16 with indexing strategy suitable for pattern keys and dated ranges
  - wkhtmltopdf required for PDF generation
  - filestore on fast storage (SSD recommended) due to PDF I/O volume
  - backups for DB + filestore + restore procedure

**Scale & Complexity:**
- Primary domain: Odoo backend + portal web + reporting/PDF
- Complexity level: high (hierarchical constraints + publish snapshots + dual planning modes)
- Key components:
  - Academic reference subsystem
  - Scheduling subsystem (pattern + dated exceptions)
  - Conflict validation subsystem (SQL/index driven)
  - Publishing & snapshot subsystem
  - Portal read model + record rules
  - Notifications subsystem (SMTP + portal)
  - PDF reporting subsystem

### Technical Constraints & Dependencies

- Odoo 17 Community
- PostgreSQL 16
- Docker deployment + Caddy reverse proxy (Let’s Encrypt)
- SMTP for outbound notifications
- wkhtmltopdf for PDF
- OCA coding conventions / structure

### Cross-Cutting Concerns Identified

- Authorization & identity (2FA for privileged roles, portal segregation)
- Data integrity and lifecycle (draft vs published snapshot)
- Performance and indexing strategy (write-time conflict validation; portal read efficiency)
- Auditability (publication history, override reasoning)
- Operational readiness (backups, filestore I/O, logging/monitoring)

## Starter Template Evaluation

### Primary Technology Domain

Odoo addon development (Odoo 17 Community) with OCA-style module structure.

### Starter Options Considered

- Odoo CLI scaffolding (`odoo-bin scaffold`)
  - Provides: basic module skeleton
  - Risk: not fully aligned with OCA repository/module conventions out-of-the-box

- OCA repository template (OCA/oca-addons-repo-template) based on Copier
  - Provides: standardized repo structure, tooling, quality checks, supports Odoo 17
  - Best fit when managing a full addons repository with CI and long-term maintenance

- OCA maintainer-tools
  - Provides: README/icon/changelog generators (e.g., `oca-gen-addon-readme`, `oca-gen-addon-icon`)
  - Complements either approach for documentation/quality automation

### Selected Starter

Use the generated OCA-like module scaffold already created in `{odoo.customModulesPath}/fsjest_timetable/` as the implementation baseline for MVP.
Optionally add OCA maintainer-tools later for automated README/icon generation; consider migrating to OCA repository template (Copier) if the project evolves into a multi-addon repo.

**Rationale for Selection:**
- Minimizes overhead for a solo developer while keeping OCA-aligned structure.
- Avoids adopting a full repo template prematurely.
- Keeps upgrade path open to OCA repository template if needed.

**Reference Commands:**
- Odoo scaffolding (reference): `odoo-bin scaffold my_module /addons/`
- OCA repo template bootstrap (reference): `copier copy https://github.com/OCA/oca-addons-repo-template.git some-repo`
- OCA README generator (reference): `oca-gen-addon-readme ...`

## Core Architectural Decisions

### Decision Priority Analysis

**Critical Decisions (Block Implementation):**
- Single-model scheduling: `fsjest.session` with `planning_mode` = pattern/date (UX simplification + centralized validation)
- Publish snapshot architecture: draft sessions vs immutable published snapshot (`fsjest.session_published`) for portal/PDF and history
- Conflict validation rules (pattern/pattern, date/date, date/pattern) and hierarchical group cascade using `_parent_store`
- Security baseline: HTTPS mandatory + native TOTP 2FA mandatory for Admin and Planning/Scolarité
- Portal data access via record rules (MVP standard)

**Important Decisions (Shape Architecture):**
- Teacher unavailability modeled explicitly via `fsjest.teacher_unavailability` (MVP debuggable and import-friendly)
- PDF export strategy: synchronous generation with caching via `ir.attachment` and scope limitation
- PostgreSQL 16 indexing strategy (pattern composite indexes; phase-2 GiST/tsrange for dated sessions)

**Deferred Decisions (Post-MVP):**
- Assistive scheduling / optimization solver (phase 2)
- Portal controllers (if record-rule based access becomes slow at scale)
- Async PDF generation/job queue (if sync export causes timeouts)
- WhatsApp/Telegram notifications (phase 2)
- Advanced range-indexing for exceptions (GiST/tsrange) if needed after baseline performance observation

### Data Architecture

**Database:**
- PostgreSQL 16 (minor observed in release policy: 16.13 around Feb 2026)

**Data modeling approach:**
- Single model `fsjest.session`:
  - `planning_mode = 'pattern'` uses (semester_id, week_pattern_id, weekday, slot_id)
  - `planning_mode = 'date'` uses (date_start, date_end)
- Group hierarchy:
  - `fsjest.group` uses `_parent_store = True` (nested set: parent_left/parent_right)
  - Conflict on groups is triggered for equality OR ancestor/descendant relationship (CM parent blocks TD/TP children)

**Teacher unavailability:**
- Introduce `fsjest.teacher_unavailability` (custom model) rather than relying on resource calendars for MVP.

**Conflict validation strategy (authoritative rules):**
- Pattern vs Pattern:
  - Candidates must share (semester_id, week_pattern_id, weekday, slot_id)
  - Then detect collision on: same room OR intersecting teacher_ids OR intersecting group_ids (with ancestor/descendant expansion)
- Date vs Date:
  - Overlap test on datetime interval (date_start < other.date_end AND date_end > other.date_start)
- Date vs Pattern:
  - Map date to (week_pattern_id, weekday) using `fsjest.academic_day`
  - Compare against pattern sessions by derived keys + slot_id
- Override:
  - Conflicts are blocking for Planning/Scolarité
  - Override allowed only for Super-Admin with mandatory reason + audit trail

**Indexing strategy (baseline):**
- Composite B-tree index for pattern keys:
  - (semester_id, planning_mode, week_pattern_id, weekday, slot_id)
- Ensure M2M relation indexes for teachers and groups.
- Phase 2: consider GiST index on `tstzrange(date_start, date_end)` for dated sessions if overlap checks become hot.

### Authentication & Security

**Authentication method:**
- Odoo native authentication

**Two-Factor Authentication:**
- Native TOTP 2FA (Odoo) is required for:
  - Admin IT
  - Planning/Scolarité
- Enforcement strategy:
  - Block access to sensitive menus/actions if 2FA not enabled for the user (technical enforcement to be implemented at the Odoo security/action layer)

**Authorization patterns:**
- RBAC via security groups:
  - super_admin, planning, logistics, teacher_portal, student_portal
- Portal access via record rules on `fsjest.session_published` (read-only).

### API & Communication Patterns

- MVP stays within standard Odoo ORM + portal flows.
- External integrations limited to SMTP and import files (CSV/Excel). No public API commitment for MVP.

### Frontend Architecture

- Odoo standard backend views + portal templates.
- Defer custom SPA/frontend frameworks.

### Infrastructure & Deployment

- Docker deployment on srv-escolarite-fsjest.
- Reverse proxy: Caddy with Let’s Encrypt (HTTPS).
- SMTP configured for outbound notifications.
- PDF engine: wkhtmltopdf (Odoo 17 ecosystem typically uses 0.12.6; validate in build image).
- Storage:
  - filestore on fast disk (SSD recommended)
  - DB + filestore backups + restore procedure

### Decision Impact Analysis

**Implementation Sequence (high-level):**
1. Reference data models (semester, element, group hierarchy, room/capacity, slots, academic_day)
2. Draft sessions + validations (mode fields + base constraints)
3. Conflict engine (pattern first, then date, then date/pattern mapping)
4. Publication + snapshot copy into `session_published`
5. Portal read model + record rules
6. PDF export + caching via `ir.attachment`
7. Notifications (email + portal)
8. 2FA enforcement for privileged roles

**Cross-Component Dependencies:**
- Snapshot publication is the boundary between “draft” and “portal/PDF truth”.
- Group hierarchy design affects both conflict detection and portal filtering.
- 2FA enforcement affects menu/action exposure and operational onboarding.

## Implementation Patterns & Consistency Rules

### Pattern Categories Defined

**Critical Conflict Points Identified:**
- Naming (models, fields, XML IDs, security IDs, SQL constraints/index)
- Structure (where business logic lives, how to split XML, where tests go)
- Data handling (datetime/timezone, portal data boundary, PDF cache keys)
- Process (conflict override audit trail, 2FA enforcement)

### Naming Patterns

**Database / ORM naming conventions:**
- Models MUST be named under `fsjest.*` (e.g., `fsjest.session`, `fsjest.teacher_unavailability`).
- Fields MUST use `snake_case`.
- Many2one fields MUST end with `_id`.
- Many2many / One2many fields MUST end with `_ids`.
- SQL constraints/index names MUST use explicit, stable names: `fsjest_<model>_<purpose>`.

**XML naming conventions:**
- All XML IDs MUST be prefixed with `fsjest_timetable.` (single namespace to avoid collisions).
  - Example: `fsjest_timetable.action_fsjest_session`
- Security group XML IDs MUST follow: `fsjest_timetable.group_fsjest_<role>`.
- Rule XML IDs MUST follow: `fsjest_timetable.rule_<model>_<audience>_<purpose>`.

**Code naming conventions:**
- Python methods/variables MUST use `snake_case`.
- Reusable conflict logic MUST be implemented as private helpers on the relevant model (e.g., `fsjest.session._get_conflict_domain(...)`), not copy-pasted in multiple places.

### Structure Patterns

**Module organization:**
- Security artifacts MUST stay in `security/`:
  - `fsjest_timetable_security.xml`
  - `fsjest_timetable_rules.xml`
  - `ir.model.access.csv`
- Views artifacts MUST stay in `views/`.

**Views structure (MVP):**
- Keep a single views file in MVP: `views/fsjest_timetable_views.xml`.
- Split per model only if the file becomes too large/unmaintainable (phase 2).

**Business logic placement:**
- Blocking validations MUST be implemented server-side using `@api.constrains` (not only `onchange`).
- `onchange` MAY be used for UX hints, but MUST NOT be the only enforcement layer.
- Conflict detection:
  - must be centralized in model methods (single authoritative implementation)
  - must follow the “authoritative rules” from Step 4 (pattern/pattern, date/date, date/pattern).

**Tests:**
- Tests MUST live under `tests/` and use Odoo test framework (`SavepointCase` preferred).
- No ad-hoc manual test code inside models.

### Format Patterns

**Date/time handling:**
- Datetimes MUST be stored as `fields.Datetime` (UTC) and displayed using Odoo timezone mechanisms.
- Avoid direct `datetime.now()` usage; rely on Odoo utilities/context-aware conversions.

**Portal boundary rules:**
- Portal MUST read from `fsjest.session_published` only.
- Portal MUST NOT write on draft planning models (except explicitly allowed models such as change requests).
- Avoid `sudo()` in portal contexts; only allow it if documented with a security rationale and scoped domain.

### Process Patterns

**Conflict override & auditability:**
- Override is allowed only for Super-Admin (per Step 4).
- Audit trail MUST be captured using Chatter (`mail.thread`) on the relevant business record(s) so staff can see:
  - who overrode
  - when
  - why (mandatory reason)
- Any override mechanism MUST record the reason as a stored field (for reporting/search) and also post to chatter for readability.

**2FA enforcement (business lock, not just UI):**
- 2FA requirement MUST be enforced server-side on critical actions (not only by hiding menus).
- At minimum, enforce 2FA checks on:
  - publication (`action_publish`)
  - applying change requests (e.g., `action_apply`)
  - any “override conflict” operation
- If 2FA is missing for a privileged user, the server MUST raise an access error and block the operation.

### Enforcement Guidelines

**All AI Agents MUST:**
- Use the agreed namespaces (`fsjest.*`, `fsjest_timetable.*`) for all new objects.
- Implement constraints server-side (`@api.constrains`) for conflicts, not only UI.
- Keep portal strictly on published snapshots and avoid `sudo()` leakage.
- Use Chatter for override audit (mandatory reason + posted message).
- Enforce 2FA server-side for sensitive operations (including `action_publish`).

**Pattern Enforcement:**
- Every new model/view/security change must be reviewed against these conventions.
- If a pattern must be changed, update `architecture.md` first (single source of truth), then implement.

### Pattern Examples

**Good examples:**
- A conflict check implemented once in `fsjest.session` and reused by constraints and apply flows.
- Portal controller/query reading only `fsjest.session_published` with record rules, no `sudo()`.
- Publishing creates a new snapshot and new cached attachments keyed by publication.

**Anti-patterns:**
- Duplicated conflict logic (one version in onchange, another in constrains).
- Allowing portal to read draft sessions via `sudo()`.
- Relying only on menu visibility for 2FA (no server-side enforcement).
- Caching PDFs without scoping by publication (risk of stale/incorrect timetable).

## Project Structure & Boundaries

### Complete Project Directory Structure

```
projet 301/
├── Odoo-DPT/
│   └── fsjest_timetable/
│       ├── __init__.py
│       ├── __manifest__.py
│       ├── README.rst
│       ├── models/
│       │   ├── __init__.py
│       │   ├── semester.py
│       │   ├── academic_element.py
│       │   ├── group.py
│       │   ├── res_partner.py
│       │   ├── room.py
│       │   ├── time_slot.py
│       │   ├── week_pattern.py
│       │   ├── academic_day.py
│       │   ├── session.py
│       │   ├── publication.py
│       │   ├── session_published.py
│       │   ├── change_request.py
│       │   └── teacher_unavailability.py        (MVP - to add)
│       ├── security/
│       │   ├── ir.model.access.csv
│       │   ├── fsjest_timetable_security.xml
│       │   └── fsjest_timetable_rules.xml
│       ├── views/
│       │   └── fsjest_timetable_views.xml       (MVP: single file per Step 5)
│       ├── report/
│       │   ├── fsjest_timetable_reports.xml     (MVP - to add)
│       │   └── fsjest_timetable_templates.xml   (MVP - to add)
│       ├── wizard/
│       │   ├── __init__.py                      (MVP - to add)
│       │   └── export_pdf_wizard.py             (MVP - to add; sync export + cache)
│       ├── data/
│       │   ├── mail_templates.xml               (MVP - to add, notifications)
│       │   └── ir_cron.xml                      (Phase 2 - optional batch pre-generation PDFs)
│       ├── controllers/
│       │   └── portal.py                        (Phase 2 - only if record rules are not enough)
│       ├── static/
│       │   └── description/
│       │       └── icon.png                     (Phase 2 - optional)
│       ├── i18n/
│       │   └── fr.po                            (Phase 2 - optional)
│       └── tests/
│           ├── __init__.py
│           ├── test_smoke.py
│           ├── test_conflicts.py                (MVP - to add)
│           ├── test_publication_snapshot.py     (MVP - to add)
│           └── test_portal_rules.py             (MVP - to add)
│
└── _bmad-odoo-output/
    └── planning-artifacts/
        ├── architecture.md
        ├── prd-FSJEST-Management-System.md
        ├── product-brief-FSJEST-Management-System.md
        └── addon-design-fsjest_timetable.md
```

### Architectural Boundaries

**API Boundaries (Odoo internal):**
- Backend UI (internal users):
  - full CRUD on reference data and draft planning models (subject to RBAC + constraints)
- Portal (portal users):
  - read-only access to `fsjest.session_published` (via record rules)
  - write access limited to `fsjest.change_request` only (teacher portal), never on draft sessions

**Component Boundaries:**
- Draft planning boundary:
  - authoritative planning model: `fsjest.session`
  - authoritative validations: `@api.constrains` on `fsjest.session`
- Publication boundary (truth for portal/PDF):
  - `fsjest.publication` manages versioning and transitions
  - `fsjest.session_published` is immutable snapshot and the ONLY source for portal/PDF
- Conflict boundary:
  - conflict search helpers live inside `models/session.py` (single authoritative logic)
  - no duplicated “conflict logic” in wizards/controllers
- PDF boundary:
  - Reports/templates live in `report/`
  - Export entrypoint for users lives in `wizard/export_pdf_wizard.py`
  - Cache stored in `ir.attachment` and keyed by publication + scope (teacher/group)

**Service Boundaries (within one addon):**
- Notifications:
  - defined via `data/mail_templates.xml`
  - triggered by workflow actions (publication, change request decisions)
- 2FA enforcement:
  - enforced server-side on critical model actions (e.g., `action_publish`, apply change request, override conflict)
  - UI hiding is optional but never sufficient

**Data Boundaries:**
- Pattern sessions: `(semester_id, week_pattern_id, weekday, slot_id)`
- Dated sessions: `(date_start, date_end)`
- Date vs Pattern bridging: `fsjest.academic_day` is the authoritative mapping for (date → week_pattern/weekday)
- Group hierarchy boundary: `fsjest.group` `_parent_store` is authoritative for ancestor/descendant expansion.

### Requirements to Structure Mapping

**Academic master data (Semesters, elements, groups, rooms, slots, patterns):**
- Models: `models/semester.py`, `models/academic_element.py`, `models/group.py`, `models/room.py`, `models/time_slot.py`, `models/week_pattern.py`
- Views: `views/fsjest_timetable_views.xml`
- Security: `security/*`

**Planning (draft) + validations + conflict detection:**
- Model: `models/session.py`
- Supporting mapping: `models/academic_day.py`
- Tests: `tests/test_conflicts.py`

**Teacher unavailability:**
- Model: `models/teacher_unavailability.py`
- Validation integration: `models/session.py` constraint checks
- Views: `views/fsjest_timetable_views.xml`

**Publication & immutable snapshots:**
- Models: `models/publication.py`, `models/session_published.py`
- Tests: `tests/test_publication_snapshot.py`

**Change request workflow (teacher portal writes):**
- Model: `models/change_request.py`
- Record rules: `security/fsjest_timetable_rules.xml`

**Portal consultation:**
- MVP: record rules only (no controllers)
- Phase 2 (if needed): `controllers/portal.py`
- Tests: `tests/test_portal_rules.py`

**PDF exports (published snapshot only):**
- Reports: `report/fsjest_timetable_reports.xml`, `report/fsjest_timetable_templates.xml`
- Wizard: `wizard/export_pdf_wizard.py`
- Cache: `ir.attachment` (publication-scoped)

### Integration Points

**Internal Communication:**
- All workflow transitions are implemented as model methods on:
  - `fsjest.publication`
  - `fsjest.session`
  - `fsjest.change_request`

**External Integrations:**
- SMTP (Odoo mail) for notifications
- wkhtmltopdf for PDF rendering

**Data Flow (high-level):**
- Draft planning created/edited in `fsjest.session` → constraints validate conflicts
- Publication action creates `fsjest.session_published` snapshot → becomes portal/PDF source of truth
- Portal reads snapshot only → optional change requests created by teachers
- Planning staff reviews change requests → apply action updates draft → next publication refreshes snapshot

## Architecture Validation Results

### Coherence Validation ✅

**Decision Compatibility:**
- Odoo 17 Community + PostgreSQL 16 + Docker + Caddy/HTTPS are compatible and mutually reinforcing.
- Draft vs published snapshot design is coherent with portal/PDF requirements and auditability.
- Group hierarchy with `_parent_store` aligns with PostgreSQL query performance needs.

**Pattern Consistency:**
- Naming and structure patterns (Step 5) align with Odoo/OCA conventions and prevent cross-agent divergence.
- Server-side enforcement patterns (constraints + 2FA checks on critical actions) support the security decisions.

**Structure Alignment:**
- The proposed module structure supports the decided boundaries:
  - Draft planning in `fsjest.session`
  - Published truth in `fsjest.session_published`
  - Portal limited to published data via record rules
  - PDF/reporting isolated under `report/` and `wizard/`

### Requirements Coverage Validation ✅

**Functional Requirements Coverage (high-level):**
- Academic reference data: covered by models under `models/` + views + security.
- A/B week patterns + dated exceptions: covered by `planning_mode` single-model approach + `academic_day` mapping.
- Conflict detection (room/teacher/group + hierarchy): covered by authoritative conflict rules and patterns.
- Publication with immutable history: covered by `publication` + snapshot model design.
- Change request workflow: covered by `change_request` + portal record rules.
- Portal consultation: architecturally supported via published snapshot + record rules (UI to implement).
- PDF exports: architecturally supported via published snapshot + report templates + sync export + cache.

**Non-Functional Requirements Coverage:**
- Performance: indexing strategy defined; portal reads published snapshot only; write-time constraints are acknowledged and centralized.
- Security: HTTPS + RBAC + record rules + 2FA requirement + audit for overrides are architecturally covered.
- Reliability/ops: Docker, reverse proxy, backups (DB + filestore), wkhtmltopdf dependency acknowledged.

### Implementation Readiness Validation ✅ (with noted gaps)

**Decision Completeness:**
- Core decisions are documented and consistent.
- Key patterns that prevent agent conflicts are documented.

**Structure Completeness:**
- Project tree is specific and maps requirements to concrete locations.
- MVP vs Phase 2 boundaries are explicit.

**Pattern Completeness:**
- Critical risk areas are addressed: naming, portal boundary, constraints, audit, 2FA enforcement, PDF cache scoping.

### Gap Analysis Results

**Critical Gaps (should be resolved early in implementation):**
- 2FA enforcement detail: confirm the authoritative technical method to detect “2FA enabled” for a user in Odoo 17 CE, so server-side blocking (`action_publish`, apply CR, override) is reliable.
- Portal UI delivery: record rules exist, but portal pages/templates/controllers are not yet defined (even if Phase 1 aims to stay minimal, some portal UI is required).
- Audit trail mechanism: conflict override requires Chatter (`mail.thread`) on the target records; ensure the relevant models inherit/enable chatter fields accordingly.

**Important Gaps (not blocking but high leverage):**
- Index implementation: indexes are specified architecturally but not yet implemented as SQL constraints/index declarations.
- PDF/report wiring: `report/` XML + QWeb templates + wizard entrypoint are defined structurally but not yet present.
- Teacher unavailability model: decided but not yet implemented in codebase.

**Nice-to-Have Gaps:**
- Phase 2 controllers if portal performance is not sufficient with record rules alone.
- Async PDF generation if sync export becomes a bottleneck.

### Validation Issues Addressed

- No contradictory architectural decisions found.
- Risks are isolated as implementation-confirmation items (2FA detection, wkhtmltopdf packaging) rather than architectural blockers.

### Architecture Completeness Checklist

**✅ Requirements Analysis**

- [x] Project context thoroughly analyzed
- [x] Scale and complexity assessed
- [x] Technical constraints identified
- [x] Cross-cutting concerns mapped

**✅ Architectural Decisions**

- [x] Critical decisions documented with versions (where applicable)
- [x] Technology stack fully specified
- [x] Integration patterns defined
- [x] Performance considerations addressed

**✅ Implementation Patterns**

- [x] Naming conventions established
- [x] Structure patterns defined
- [x] Process patterns documented (constraints, audit, 2FA enforcement)
- [x] Portal/PDF boundaries clarified

**✅ Project Structure**

- [x] Complete directory structure defined
- [x] Component boundaries established
- [x] Integration points mapped
- [x] Requirements to structure mapping complete

### Architecture Readiness Assessment

**Overall Status:** READY FOR IMPLEMENTATION (with early confirmations required)
**Confidence Level:** MEDIUM-HIGH

**Key Strengths:**
- Clean separation draft vs published snapshot (supports portal/PDF correctness)
- Clear authoritative conflict rules + hierarchy strategy
- Security posture with server-side enforcement patterns (2FA + overrides)
- Concrete structure + patterns to prevent multi-agent divergence

**Areas for Future Enhancement:**
- Portal controllers optimization (phase 2)
- Async PDF generation (phase 2)
- Advanced range indexing for dated sessions if overlap checks become hot

### Implementation Handoff

**AI Agent Guidelines:**

- Follow all architectural decisions exactly as documented
- Use implementation patterns consistently across all components
- Respect project structure and boundaries
- Never bypass portal boundary rules with `sudo()` without documented rationale

**First Implementation Priority:**
- Implement missing MVP building blocks that are already decided:
  - `teacher_unavailability` model + integration in session constraints
  - publication → snapshot copy completeness
  - 2FA enforcement check on `action_publish`
  - minimal portal read UI on published snapshot
  - PDF report templates + sync export wizard + publication-scoped cache

## Architecture Completion Summary

### Workflow Completion

**Architecture Decision Workflow:** COMPLETED ✅
**Total Steps Completed:** 8
**Date Completed:** 2026-05-02
**Document Location:** `_bmad-odoo-output/planning-artifacts/architecture.md`

### Final Architecture Deliverables

**📋 Complete Architecture Document**

- All architectural decisions documented with specific versions (where applicable)
- Implementation patterns ensuring AI agent consistency
- Complete project structure with clear boundaries
- Requirements to architecture mapping
- Validation confirming coherence and completeness

**🏗️ Implementation Ready Foundation**

- Single-module architecture (`fsjest_timetable`) with OCA-style structure
- Draft vs published snapshot boundary for portal/PDF correctness
- Centralized conflict validation rules + hierarchical group cascade
- Security baseline with native TOTP 2FA + server-side enforcement on critical actions

### Implementation Handoff

**For AI Agents:**
This architecture document is the single source of truth for implementing FSJEST Timetable. Follow all decisions, patterns, and boundaries exactly as documented.

**First Implementation Priority:**
- Implement the missing MVP building blocks already decided (teacher unavailability model, publication snapshot completeness, 2FA enforcement on publish, portal read UI, PDF templates + export wizard + cache).

### Quality Assurance Checklist

**✅ Architecture Coherence**

- [x] All decisions work together without conflicts
- [x] Technology choices are compatible
- [x] Patterns support the architectural decisions
- [x] Structure aligns with all choices

**✅ Requirements Coverage**

- [x] All functional requirements are supported
- [x] All non-functional requirements are addressed
- [x] Cross-cutting concerns are handled
- [x] Integration points are defined

**✅ Implementation Readiness**

- [x] Decisions are specific and actionable
- [x] Patterns prevent agent conflicts
- [x] Structure is complete and unambiguous

---

**Architecture Status:** READY FOR IMPLEMENTATION ✅
