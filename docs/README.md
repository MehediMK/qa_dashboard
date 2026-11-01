# QA Dashboard — Documentation

Welcome to the user, administrator and reference documentation for the **QA
Dashboard** Odoo application.

This documentation describes the module that is actually implemented in this
repository. It does not describe planned features. Anything that could not be
confirmed from the source code is explicitly marked **Requires Verification**.

| Item | Value |
|---|---|
| Module name | QA Dashboard |
| Technical name | `qa_dashboard` |
| Module version | `19.0.1.0.0` |
| Odoo version | 19.0 |
| Category | Quality Assurance |
| Application | Yes (own menu and icon) |
| Dependencies | `base`, `mail`, `web` |
| License | LGPL-3 |
| Documentation baseline | Source inspected 1 November 2026 |
| Verification suite | `0 failed, 0 error(s) of 94 tests` |

## Start here

- New to the module? Read [Introduction](01-introduction.md), then
  [Installation](03-installation-guide.md) and
  [Initial Configuration](04-initial-configuration.md).
- Daily tester? Read [Menu and Navigation](07-menu-and-navigation.md),
  [Feature Documentation](08-feature-documentation.md) and the
  [Workflows](09-step-by-step-workflows.md).
- QA lead or manager? Read [Roles and Permissions](05-user-roles-and-permissions.md),
  [Approval Workflow](11-approval-workflow.md) and
  [Reports and Analytics](12-reports-and-analytics.md).
- System administrator? Read [Administrator Guide](15-administrator-guide.md)
  and [Troubleshooting](16-troubleshooting.md).

## Table of contents

| # | Document | What it covers |
|---|---|---|
| 1 | [Introduction](01-introduction.md) | Purpose, business problems, users, key features, benefits, Odoo integration, dependencies |
| 2 | [System Requirements](02-system-requirements.md) | Odoo, database, Python libraries, browser, network and worker prerequisites |
| 3 | [Installation Guide](03-installation-guide.md) | Prerequisites, Apps installation, command line, upgrade, post-install checks |
| 4 | [Initial Configuration](04-initial-configuration.md) | Every implemented setting, defaults, recommended setup order, business impact |
| 5 | [User Roles and Permissions](05-user-roles-and-permissions.md) | Six groups, access matrix, record rules, restricted operations |
| 6 | [Dashboard Guide](06-dashboard-guide.md) | KPI cards, filters, charts, drill-down, auto refresh |
| 7 | [Menu and Navigation](07-menu-and-navigation.md) | Complete menu tree, actions, what each screen shows |
| 8 | [Feature Documentation](08-feature-documentation.md) | Every feature with purpose, access, steps, buttons, fields, rules and errors |
| 9 | [Step-by-Step Workflows](09-step-by-step-workflows.md) | End-to-end flows with Mermaid diagrams and exception paths |
| 10 | [Record Management](10-record-management.md) | Create, edit, duplicate, archive, delete, search, filter, group, chatter |
| 11 | [Approval Workflow](11-approval-workflow.md) | Test case approval and execution review, overrides, audit trail |
| 12 | [Reports and Analytics](12-reports-and-analytics.md) | Report Center, scheduled reports, PDF reports, exports, interpreting results |
| 13 | [Import and Export Guide](13-import-export-guide.md) | CSV/XLSX/JSON import, templates, mapping, validation, export levels and formats |
| 14 | [Notifications and Activities](14-notifications-and-activities.md) | Chatter, email templates, webhooks, worker callbacks, audit notifications |
| 15 | [Administrator Guide](15-administrator-guide.md) | Users, security, companies, crons, workers, integrations, maintenance, backup |
| 16 | [Troubleshooting](16-troubleshooting.md) | Symptom → cause → diagnosis → solution knowledge base |
| 17 | [Frequently Asked Questions](17-frequently-asked-questions.md) | 40 questions answered from verified behaviour |
| 18 | [Best Practices](18-best-practices.md) | Operations, data quality, permissions, workflows, reporting, security, performance |
| 19 | [Technical Reference](19-technical-reference.md) | Models, fields, routes, cron jobs, sequences, services, assets, source map |
| 20 | [Glossary](20-glossary.md) | Business and technical terms used in this documentation |
| — | [Screenshot Checklist](screenshots/README.md) | Planned screenshots, exact capture instructions, captions |
| — | [Feature Coverage Matrix](COVERAGE_MATRIX.md) | Source-verified feature list with documentation and screenshot status |
| — | [Documentation Maintenance](MAINTENANCE.md) | How to keep this documentation correct |
| — | [Changelog](CHANGELOG.md) | History of documentation changes |

## Documentation conventions

- **Menu path** is written as `QA Dashboard > Test Management > Test Cases`.
- **Button names** match the labels in the user interface exactly, in bold.
- **Technical names** (model names, field names, settings keys) appear in
  `code font`.
- **Requires Verification** means the behaviour is not fully provable from the
  source code, usually because it depends on a running instance, a browser, an
  external service, or a configuration that is not wired in code.
- Screenshots are **planned placeholders**, not fabricated images. See the
  [Screenshot Checklist](screenshots/README.md). No running instance was
  available when this documentation was generated.
- Standard Odoo behaviour (for example the global search bar, the chatter, or
  the user menu) is referenced but not re-documented in full.

## Scope and honesty statement

The module is a backend Odoo application. It has no customer portal, no website
frontend, no native kanban/graph/pivot views, and no in-process browser
automation. Playwright runs only in the separate worker in
`qa_automation_worker/`. The dashboard charts are custom OWL/HTML components
backed by real ORM data.

Several settings are stored but not consumed by the current code. They are
documented as **partially implemented** in
[Initial Configuration](04-initial-configuration.md) rather than presented as
working controls.

## Related root documents

This folder complements, and does not replace, the technical documents at the
repository root:

- `../README.md` — project overview
- `../INSTALLATION.md` — installation notes
- `../ARCHITECTURE.md` — architecture
- `../DATABASE_SCHEMA.md` — data model
- `../API_DOCUMENTATION.md` — HTTP and worker API
- `../SECURITY.md` — security model
- `../DEPLOYMENT.md` — deployment
- `../docs/AI_CONTEXT.md` — concise context for AI agents

## Maintenance

When code changes, update only the affected chapter and record the change in
[CHANGELOG.md](CHANGELOG.md). Follow
[Documentation Maintenance](MAINTENANCE.md). Do not regenerate the whole set
blindly.
