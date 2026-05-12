---
project_name: 'FSJEST Management System'
user_name: 'Rida'
date: '2026-05-02'
sections_completed: ['technology_stack', 'language_rules', 'framework_rules', 'testing_rules', 'quality_rules', 'workflow_rules', 'anti_patterns']
status: 'complete'
rule_count: 46
optimized_for_llm: true
existing_patterns_found: 4
---

# Project Context for AI Agents

_This file contains critical rules and patterns that AI agents must follow when implementing code in this project. Focus on unobvious details that agents might otherwise miss._

---

## Technology Stack & Versions

- **Odoo**: 17.0 Community (primary framework)
- **Custom addon**: `fsjest_timetable` (manifest version: 17.0.1.0.0)
- **Python**: 3.10+ (runtime for Odoo)
- **Database**: PostgreSQL 16 (target minor mentioned in architecture: 16.13)
- **Reverse proxy / HTTPS**: Caddy + Let’s Encrypt (HTTPS mandatory)
- **PDF rendering**: wkhtmltopdf (target: 0.12.6, prefer patched-qt build; must be validated in Docker/OS image)
- **Odoo addon dependencies (manifest)**:
  - `base`, `mail`, `portal`, `website`, `calendar`, `resource`

**Compatibility notes (agents must respect):**
- Portal features require `portal` + `website` and must read from published snapshot only (`fsjest.session_published`).
- PDF features are sensitive to wkhtmltopdf build/version; never “guess” a version—validate during environment setup.

## Critical Implementation Rules

### Language-Specific Rules (Python / Odoo)

- **Odoo ORM only**: implement business logic using Odoo ORM (`search`, `read_group`, computed fields, constraints). Avoid raw SQL unless explicitly needed for performance and reviewed.
- **Server-side enforcement first**:
  - Use `@api.constrains` for blocking rules (conflicts, boundaries, invariants).
  - `onchange` is allowed only for UX hints and must never be the only enforcement.
- **Multi-create correctness (Odoo 17)**: when overriding `create`, use `@api.model_create_multi` and handle recordsets properly.
- **Datetime & timezone**:
  - store datetimes in UTC via `fields.Datetime`
  - avoid direct `datetime.now()`; use Odoo utilities/context-aware handling
- **Never leak draft data to portal**:
  - portal reads from `fsjest.session_published` only
  - avoid `sudo()` in portal contexts; if unavoidable, scope domain tightly and document the security rationale
- **Conflict logic**:
  - keep one authoritative implementation (single set of helper methods) to avoid diverging logic between constraints/wizards/actions
- **Chatter/audit**:
  - overrides must be auditable: store an override reason field and post a message to chatter (do not rely on logs only)
- **Naming**:
  - Python identifiers in `snake_case`
  - model names under `fsjest.*`
  - XML IDs under `fsjest_timetable.*`

### Framework-Specific Rules

- **Draft vs Published is a hard boundary**:
  - Draft planning lives in `fsjest.session`.
  - Portal + PDF MUST use `fsjest.session_published` only.
- **Portal security rules**:
  - Record rules are the default enforcement layer for portal reads.
  - Never bypass with `sudo()` in portal code unless explicitly documented and strictly scoped.
  - Portal writes are limited to `fsjest.change_request` only (teachers), never to draft sessions.
- **Publication workflow rules**:
  - Publishing creates/refreshes an immutable snapshot (`fsjest.session_published`).
  - If something must change for portal/PDF, it must happen via a new publication (not by editing snapshots).
- **Conflict enforcement**:
  - Conflicts are blocking via server-side constraints on `fsjest.session`.
  - Override is Super-Admin only and requires:
    - stored reason field
    - chatter message (audit trail)
- **2FA enforcement (server-side)**:
  - Privileged operations MUST check 2FA status server-side and block if missing.
  - Minimum operations: `action_publish`, apply change requests, override conflicts.
- **PDF generation rules (MVP)**:
  - Reports/templates must query `fsjest.session_published`.
  - Cache PDFs in `ir.attachment` keyed by `(publication_id, scope_type, scope_id)` where scope_type ∈ {teacher, group}.
  - Never reuse a cached PDF across different publications.

### Testing Rules

- **Test framework**: use Odoo test framework with `SavepointCase` by default (fast, isolated).
- **Test location**: put tests under `fsjest_timetable/tests/` only (no ad-hoc test code in models).
- **Test scope (MVP priorities)**:
  - Conflicts: cover pattern/pattern, date/date, date/pattern mapping via `academic_day`.
  - Publication: cover snapshot creation/refresh and immutability assumptions for `fsjest.session_published`.
  - Portal rules: ensure portal users can read published sessions they are allowed to, and cannot read draft sessions.
- **Data setup**:
  - Create minimal reference data fixtures in test setup (semester, slot, week pattern, one group tree, one room, one teacher).
  - Avoid large datasets in unit tests; performance tests (if any) must be separate.
- **Assertions**:
  - Conflicts MUST raise blocking errors at constraint level (not only UI).
  - Portal boundary MUST hold even if someone tries to “hack” domains (no draft reads).

### Code Quality & Style Rules

- **Follow OCA-style conventions**:
  - keep code structured by Odoo addon standards (`models/`, `security/`, `views/`, `report/`, `wizard/`, `tests/`)
  - do not scatter security or business logic across random files
- **No comment/doc churn**:
  - do NOT add/remove comments or documentation unless explicitly requested by the user
- **Naming (must be consistent)**:
  - model names under `fsjest.*`
  - XML IDs under `fsjest_timetable.*`
  - Python identifiers in `snake_case`
- **One authoritative implementation**:
  - conflict engine logic must be centralized (single helper set), reused by constraints/actions
  - avoid copy/paste logic across models/wizards
- **Security files are authoritative**:
  - access rights only in `security/ir.model.access.csv`
  - groups/rules only in `security/*.xml`
- **Avoid heavy ORM anti-patterns**:
  - avoid `search()` inside loops (N+1)
  - prefer batched queries and set-based logic

### Development Workflow Rules

- **Single source of truth**:
  - if a major technical rule changes, update `architecture.md` (and then `project-context.md`) before implementing.
- **Work in small, coherent increments**:
  - avoid mixing unrelated refactors with feature work (especially in security + conflict engine).
- **Respect the boundaries**:
  - portal work must never touch draft reads/writes
  - PDF/report work must use published snapshot only
- **Environment assumptions (do not bypass)**:
  - HTTPS is mandatory (Caddy in front)
  - wkhtmltopdf version/build must be validated in the target environment (don’t “fix” PDF issues by changing templates blindly)
- **Security changes are explicit**:
  - never weaken security via ad-hoc `sudo()` or disabling secure cookies in production without documented justification and review.

### Critical Don't-Miss Rules

- **Never expose draft planning to portal**:
  - portal must never read `fsjest.session` (draft), only `fsjest.session_published`
  - do not use `sudo()` to “make it work” in portal contexts
- **Do not break snapshot truth**:
  - portal/PDF must not mix data from draft and published snapshot
  - do not update `fsjest.session_published` directly; only refresh it via publication workflow
- **No duplicate conflict engines**:
  - never implement “one conflict rule in onchange” and another in constraints
  - constraints are authoritative; onchange is only UX
- **2FA must be a server-side lock**:
  - never rely only on menu visibility for security
  - critical actions must raise an access error if 2FA is not enabled
- **PDF cache must be publication-scoped**:
  - never reuse attachments across publications
  - cache key must include `publication_id` + scope (teacher/group)
- **Avoid `sudo()` shortcuts in business logic**:
  - if `sudo()` is used, document why, restrict the domain, and validate it does not bypass record rules improperly
- **Performance gotchas**:
  - do not do `search()` in loops on sessions/groups/teachers
  - group hierarchy checks must use `_parent_store` strategy, not recursive Python loops

---

## Usage Guidelines

**For AI Agents:**
- Read this file before implementing any code.
- Follow ALL rules exactly as documented.
- When in doubt, prefer the more restrictive option.
- If a new pattern is introduced, update this file.

**For Humans:**
- Keep this file lean and focused on agent needs.
- Update when technology stack or key architectural boundaries change.
- Review quarterly to remove outdated rules.

Last Updated: 2026-05-02
