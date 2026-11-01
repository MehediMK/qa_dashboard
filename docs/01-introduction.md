# 1. Introduction

## 1.1 What is QA Dashboard?

**QA Dashboard** is an Odoo 19 application for planning, executing, reviewing
and reporting software quality assurance work. It turns Odoo into the system of
record for:

- what must be tested (projects, applications, environments, modules,
  requirements and versioned test cases);
- who tested it, when, on which environment and with which result;
- which results a QA lead approved, rejected or overrode;
- which defects were found, who fixed them and whether the fix was verified;
- how quality is trending across projects, modules and engineers.

It is a normal Odoo backend application: it installs from the Apps menu, adds a
**QA Dashboard** menu, stores everything in PostgreSQL, uses Odoo chatter for
history, and respects Odoo users, groups and multi-company rules.

The module also provides an optional **external automation worker** (Python +
Playwright) that polls Odoo for queued automated runs. The worker is a separate
process and is not imported or executed inside Odoo.

## 1.2 Business problems it solves

| Problem without the module | How QA Dashboard addresses it |
|---|---|
| Test cases live in spreadsheets and are lost or duplicated | Versioned test cases with codes, steps, suites, tags and ownership stored in Odoo |
| Nobody knows which build or environment was tested | Every run records project, website, environment, branch, commit, build number and worker |
| Test evidence is inconsistent | Results, step executions, logs, screenshots/videos/traces, comments and audit logs are attached to the run |
| A tester can mark a failing release as passed | Independent review by a QA lead, blocking comments, audited overrides |
| Defects are tracked in a different tool with no traceability | Bugs link back to the exact run, result and test case; Jira synchronisation is available |
| Managers cannot see quality trends | Live dashboard, report center, scheduled reports, PDF execution and defect reports |
| Automation scripts and manual tests are disconnected | Automation status per case, script generator, worker queue, CI/CD and webhook triggers |
| No proof of who changed what | Audit log for approvals, overrides, imports, exports and status changes |

## 1.3 Target users

| User | Typical responsibilities | Main screens |
|---|---|---|
| Product Manager / Viewer | Read quality status, follow defects, prepare release decisions | Overview, Projects, Execution History, Reviews, Bugs, Reports |
| QA Engineer | Write and maintain test cases, execute manual tests, report bugs | Test Management, New Test Run, Results, Defects |
| QA Team Lead | Approve test cases, review executions, override results, manage defects | Pending Reviews, Reviews, Audit Logs, Reports |
| Automation Engineer | Maintain automated cases, scripts, workers and CI/CD runs | Automation, Script Generator, Workers, CI/CD Runs |
| Developer | Read test evidence and work on assigned defects | My Bugs, Defect Management |
| QA Administrator | Configure the application, users, integrations, workers and security | Configuration, Settings, Integrations, AI Providers |

A user can belong to more than one group. Odoo applies the union of the group
permissions, and the strictest record rule still limits which projects are
visible. See [Roles and Permissions](05-user-roles-and-permissions.md).

## 1.4 Key features

### Organisation and scope

- Multi-company **projects** with owner, QA lead, teams and members.
- **Websites / applications** with type, base URL and health check.
- **Environments** (development, staging, UAT, production, custom) with base
  URL, timeout, parallelism, retries, headers and variables.
- **Functional modules** with parent/child hierarchy and coverage percentage.
- **Teams** and project **memberships** with roles and allocation.
- **Requirements** with acceptance criteria and computed coverage.

### Test assets

- **Test suites** (functional, regression, smoke, sanity, API, performance,
  security, accessibility, mixed).
- **Test cases** with code, type, priority, severity, preconditions, expected
  result, test data, tags, assigned engineer and automation status.
- Ordered **test steps** with action, input, expected result, selector,
  automation action and timeout.
- **Test data records** with sensitive-value masking.
- **Version history**: a new version is created automatically when an executed
  or approved case changes.
- **Requirements traceability** from requirement to cases and defects.

### Execution

- Manual runs: create, start, execute each result, complete.
- Automated runs: queue for a worker; the worker claims jobs and reports
  results, logs and artifacts through token-authenticated endpoints.
- Scheduled and CI/CD run types, idempotency keys, retries, parallelism and
  timeouts.
- Per-result statuses: Not Run, Passed, Failed, Blocked, Skipped, Flaky.
- Step-level execution records, execution logs and artifacts (screenshots,
  videos, traces, logs, reports).
- Rerun of failed and blocked cases.
- Health checks for websites and environments.

### Quality governance

- Test case approval workflow: Draft → In Review → Approved → Deprecated.
- Execution review workflow: Pending → Approved / Changes Requested /
  Escalated / Overridden.
- Blocking review comments that prevent approval.
- Audited result overrides with mandatory justification.
- Audit log for critical operations.

### Defect management

- Full bug lifecycle from New to Closed, including Reopened, Duplicate and
  Won't Fix.
- Severity, priority, developer, reporter, reproduction steps, expected and
  actual result, resolution and attachments.
- Links to project, website, environment, module, test case, run and result.
- Optional Jira issue creation.
- Dedicated menus for all, my, critical and resolved bugs.

### Automation and integration

- Playwright worker with registration, heartbeat, polling, result, artifact and
  log endpoints.
- Script generator for Playwright, Cypress, Selenium, Postman/Newman and k6.
- Jira, Slack, GitHub and GitLab integrations with connection tests and logs.
- Incoming and outgoing webhooks with HMAC-SHA256 signatures.
- CI/CD-triggered and scheduled runs.
- Optional AI provider configuration (configuration only; see the limitation in
  [Initial Configuration](04-initial-configuration.md)).

### Reporting

- OWL **Quality Command Centre** dashboard with 8 KPI cards, execution trend,
  defect severity, project comparison, automation coverage, engineer workload,
  flaky hotspots and recent executions.
- Ten report types in the Report Center, exportable as CSV, XLSX, JSON or PDF,
  manually or on a daily/weekly/monthly schedule.
- QWeb PDF reports for a test run and for a defect, available from the Print
  menu.
- Export Center with nine export levels and ZIP backups.
- Import of test cases from CSV, XLSX, JSON or pasted data, with preview,
  duplicate handling and an error report.

## 1.5 Business benefits

- **Single source of truth**: results, evidence, reviews and defects are stored
  in Odoo, not in separate spreadsheets.
- **Traceability**: a defect can be traced to a result, a run, a test case and a
  requirement; an override is always attributable to a user with a reason.
- **Release confidence**: pass rate, failure rate, critical defects and pending
  reviews are visible on one screen.
- **Less manual work**: import existing test cases, duplicate cases, bulk-update
  records, generate automation scripts and schedule reports.
- **Automation without lock-in**: the worker is a separate service; Odoo remains
  the system of record and works fully without automation.
- **Security by design**: company isolation, project membership rules,
  token-authenticated worker endpoints, signed webhooks and an SSRF guard for
  outbound URLs.

## 1.6 How it integrates with Odoo

| Odoo capability | How the module uses it |
|---|---|
| Apps and menus | Installs as an application with its own root menu and icon |
| Users and groups | Six QA groups under the **Quality Assurance** category |
| Record rules | Company isolation plus project membership rules |
| Chatter (`mail.thread`) | Messages, followers and change tracking on projects, cases, runs, results, reviews, bugs, requirements and reports |
| Activities (`mail.activity.mixin`) | Activity support on projects, test cases, runs, reviews and bugs |
| Sequences | `RUN/YYYY/00001`, `BUG/YYYY/00001`, `REV/YYYY/00001` |
| Scheduled actions | Worker offline detection, scheduled report generation, artifact cleanup |
| Email | Report delivery and two preconfigured mail templates |
| QWeb reports | PDF execution report and PDF defect report |
| OWL assets | Dashboard component, service and styles in `web.assets_backend` |
| JSON-RPC | Dashboard data and run status endpoints for authenticated users |
| HTTP controllers | Worker API, inbound webhooks, health/version endpoints, downloads |
| Multi-company | `company_id` on all business records and global company rules |

## 1.7 Supported Odoo version and dependencies

- **Odoo 19.0** (manifest version `19.0.1.0.0`).
- Required Odoo modules: `base`, `mail`, `web`. No dependency on Odoo Project,
  CRM, Inventory or other business applications.
- Python libraries used at runtime: `requests` for health checks and
  integrations, `openpyxl` for XLSX import/export.
- The module is tested on the project's Odoo 19 environment. Compatibility with
  Odoo Enterprise-specific features is **Requires Verification**; the module
  only uses standard Community APIs.

## 1.8 What the module does not do

To avoid wrong expectations:

- It does **not** run a browser inside Odoo. Playwright runs only in
  `qa_automation_worker/`.
- It does **not** provide a customer portal or public test pages.
- It does **not** provide native Odoo kanban, graph, pivot or calendar views.
  The dashboard is a custom OWL client action.
- It does **not** automatically create Jira issues, Slack messages or Git
  updates unless an integration is configured and the relevant action is used.
- It does **not** automatically send the two preconfigured email templates; see
  [Notifications and Activities](14-notifications-and-activities.md).
- It does **not** enforce every setting shown in QA Settings; the exact status
  of each setting is documented in
  [Initial Configuration](04-initial-configuration.md).

## 1.9 Architecture at a glance

```mermaid
flowchart LR
    U[Odoo user] -->|Browser| O[Odoo 19 + QA Dashboard]
    O --> DB[(PostgreSQL)]
    O -->|Queue job| W[Playwright worker]
    W -->|Token API: poll, result, log, artifact| O
    O -->|Signed webhook| X[External system]
    X -->|Signed inbound webhook| O
    O -->|REST| J[Jira / Slack / GitHub / GitLab]
    O -->|SMTP| M[Email recipients]
    O -->|QWeb / export service| F[PDF, XLSX, CSV, JSON, ZIP files]
```

Odoo is always the system of record. If the worker is offline, manual testing,
review, defect management and reporting continue to work.
