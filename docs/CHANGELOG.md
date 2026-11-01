# Documentation Changelog

All notable changes to the QA Dashboard documentation are recorded here.
The documentation follows the module version it describes.

Format: date — module version — summary.

## 2026-11-01 — 19.0.1.0.0 — Initial complete documentation set

### Added

- `README.md` with scope, conventions and a clickable table of contents.
- `01-introduction.md` — purpose, problems solved, users, features, benefits,
  Odoo integration, limitations, architecture diagram.
- `02-system-requirements.md` — Odoo, database, Python libraries, browser,
  network, worker, disk and performance requirements.
- `03-installation-guide.md` — Apps and command-line installation, demo data,
  post-install verification, uninstall, deployment notes.
- `04-initial-configuration.md` — all eight settings with verified status,
  recommended configuration order, baseline and verification checklist.
- `05-user-roles-and-permissions.md` — six groups, permission matrix, record
  rules, restricted operations, menu visibility, caveats.
- `06-dashboard-guide.md` — header, filters, eight KPI cards, charts, drill-down,
  error states, performance guidance, eleven screenshot placeholders.
- `07-menu-and-navigation.md` — complete menu tree and per-menu reference.
- `08-feature-documentation.md` — F1–F24 in a standard 14-point structure, plus
  a screenshot reference index.
- `09-step-by-step-workflows.md` — setup, authoring, manual and automated
  execution, review, override, defect, traceability, import, export, reporting,
  Jira escalation and webhook workflows with Mermaid diagrams.
- `10-record-management.md` — CRUD, archiving, duplication, search, filters,
  grouping, bulk operations, chatter, activities, attachments, recovery.
- `11-approval-workflow.md` — test case approval and execution review,
  permissions, blocking comments, overrides, audit trail, recommendations.
- `12-reports-and-analytics.md` — ten report types, scheduling, email, QWeb
  PDFs, dashboard interpretation, export center, performance, troubleshooting.
- `13-import-export-guide.md` — import formats, mapping, steps syntax, modes,
  history, export levels and formats, bulk operations, migration guidance.
- `14-notifications-and-activities.md` — chatter, activities, email (including
  the honest statement that templates are not auto-sent), webhooks, worker and
  audit notifications, what is not implemented.
- `15-administrator-guide.md` — users, multi-company, settings, workers,
  integrations, crons, storage, security, upgrades, monitoring, recovery.
- `16-troubleshooting.md` — symptom/cause/solution knowledge base across all
  areas, plus support information collection.
- `17-frequently-asked-questions.md` — 40 questions with verified answers.
- `18-best-practices.md` — project, authoring, execution, review, defects,
  automation, import/export, reporting, security, performance, multi-company,
  documentation, anti-patterns.
- `19-technical-reference.md` — module metadata, source map, 33 concrete models
  plus 4 abstract models and 3 wizards, status
  flows, 14 routes, webhook signatures, crons, sequences, services, security,
  wizards, assets, QWeb reports, settings, dependencies, tests, extension points.
- `20-glossary.md` — business, status, technical and abbreviation terms.
- `screenshots/README.md` — 61 planned screenshots with exact capture
  instructions, anonymisation rules and replacement procedure.
- `COVERAGE_MATRIX.md` — 105 feature units, technical area coverage, screenshot
  coverage and the weighted coverage calculation.
- `MAINTENANCE.md` — update triggers, workflow, link rules, screenshot rules,
  honesty checks, verification, style guide and ownership.
- `CHANGELOG.md` — this file.

### Verified

- Full source analysis of manifest, models, views, menus, security, wizards,
  reports, services, controllers, data, demo, assets and worker.
- Module test suite: `0 failed, 0 error(s) of 94 tests`.
- Python libraries: `requests 2.31.0`, `openpyxl 3.1.2`, `reportlab 4.1.0`;
  `wkhtmltopdf` present.

### Fixed

- Corrected a documentation error: test case codes **are** unique per company
  (`unique (company_id, code)`). Earlier notes incorrectly stated that codes
  were not database-constrained.

### Known gaps

- No screenshots captured: no running Odoo instance or browser capture tooling
  was available. All 61 references are placeholders with precise instructions.
- Screenshot coverage is therefore 0% of real images, giving an overall weighted
  documentation coverage of 90%.

### Notes

- No business logic, model, security rule or UI behaviour was changed by this
  documentation work. Two small compatibility fixes were required for Odoo 19:
  the Owl client-action props (`state`, `resId`, `globalState`) in
  `static/src/dashboard/dashboard.js`, and a scroll container in
  `static/src/xml/dashboard.xml` plus its padding/overflow rules in
  `static/src/scss/qa_dashboard.scss`, because Odoo's `.o_action` root is
  `overflow: hidden` and clipped the dashboard content.
- The existing `docs/AI_CONTEXT.md` was preserved.

## Template for future entries

```markdown
## YYYY-MM-DD — <module version> — <short summary>

### Added
- ...

### Changed
- ...

### Fixed
- ...

### Removed
- ...

### Verified
- Test suite: `0 failed, 0 error(s) of N tests`
- Manual checks: ...

### Known gaps
- ...
```
