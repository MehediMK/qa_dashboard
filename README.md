# QA Dashboard for Odoo 19

A production-oriented quality-assurance command centre for Odoo 19 Community.
It manages projects, test cases, execution runs, reviews, defects and
requirement traceability, and it drives real browser automation through a
separate Playwright worker service.

Everything shown in the dashboard is computed from Odoo records. There are no
mock screens, no hard-coded statistics and no frontend-only data paths.

---

## Table of contents

1. [Feature summary](#feature-summary)
2. [Architecture at a glance](#architecture-at-a-glance)
3. [Requirements](#requirements)
4. [Quick start (existing Odoo)](#quick-start-existing-odoo)
5. [Quick start (Docker Compose)](#quick-start-docker-compose)
6. [First use](#first-use)
7. [Automation worker](#automation-worker)
8. [Import, export and reports](#import-export-and-reports)
9. [Integrations](#integrations)
10. [Security model](#security-model)
11. [Testing](#testing)
12. [Verification status](#verification-status)
13. [Documentation map](#documentation-map)
14. [License](#license)

---

## Feature summary

| Area | What is implemented |
| --- | --- |
| Project landscape | QA projects, websites/applications, environments, functional modules, teams, project memberships |
| Test management | Test suites, tags, versioned test cases, ordered steps, test data records |
| Import | CSV, XLSX, JSON; create / update / skip modes; preview; validation report |
| Export | CSV, XLSX, JSON, PDF and ZIP at global, project, website, module, suite, case, run, bug and review level |
| Execution | Manual, automated, scheduled and CI/CD runs; per-step execution records; retries; live progress |
| Reviews | QA review workflow, comments, blocking comments, override with mandatory reason, full history |
| Defects | Bug lifecycle, severity/priority, duplicate/won't-fix handling, comments, attachments, Jira link |
| Traceability | Requirements linked to suites, cases and bugs, with computed coverage percentage |
| Automation | Pull-based Playwright worker, token authentication, retries, screenshots, traces, page HTML |
| Script generation | Playwright (JS/TS), Cypress, Selenium (Python/Java), Postman collection, k6 |
| Integrations | Jira, Slack, GitHub, GitLab, generic outbound webhooks, signed inbound webhooks, AI provider config |
| Reporting | 10 report types rendered as CSV/XLSX/JSON/PDF; scheduled generation; QWeb PDF documents |
| Dashboard | OWL command centre backed by `/qa/api/dashboard` and real ORM aggregates |
| Audit | Generic audit log for sensitive operations; secrets masked; override history |
| Security | Six role groups, record rules per project, multi-company isolation, SSRF guard |

---

## Architecture at a glance

```
┌──────────────────────────┐        HTTPS / JSON         ┌────────────────────────────┐
│  Odoo 19 (this addon)    │ ◀─────────────────────────▶ │  Playwright worker         │
│  • models + ORM          │   /qa/api/worker/*          │  • pull-based polling      │
│  • OWL dashboard         │   X-QA-Worker-Token         │  • browser execution       │
│  • JSON-RPC + HTTP APIs  │                             │  • artifacts + traces      │
│  • cron + reports        │                             │  • SSRF request guard      │
└───────────┬──────────────┘                             └────────────────────────────┘
            │
            ▼
     PostgreSQL 16
```

Browser automation never runs inside an Odoo HTTP worker. Odoo only queues
jobs and records results; the worker performs the browser work in its own
container or process.

See [ARCHITECTURE.md](ARCHITECTURE.md) for the full component and data-flow
description.

---

## Requirements

- Odoo 19 Community or Enterprise.
- PostgreSQL 13+ (16 recommended).
- Python 3.10+ for Odoo.
- For automation: Docker (recommended) or a Python 3.12 environment with
  Playwright and Chromium installed.
- Outbound network access from the worker to the applications under test.

The addon depends only on the standard `base`, `mail` and `web` modules.

---

## Quick start (existing Odoo)

1. Copy or clone this directory into an Odoo addons path. The folder name must
   remain `qa_dashboard`.
2. Update the apps list and install the module:

   ```bash
   odoo-bin -c /etc/odoo/odoo.conf -d your_db -i qa_dashboard --stop-after-init
   ```

3. Restart Odoo and open **QA Dashboard** from the application switcher.

For a demo dataset:

```bash
odoo-bin -c /etc/odoo/odoo.conf -d your_db -i qa_dashboard --with-demo --stop-after-init
```

Full instructions, including upgrade and uninstall notes, are in
[INSTALLATION.md](INSTALLATION.md).

---

## Quick start (Docker Compose)

The repository ships a three-service stack: PostgreSQL, Odoo and the worker.

```bash
cp .env.example .env
# Start Odoo once to create the database and install the module.
docker compose up -d db odoo
# Open http://localhost:8069, then generate a worker token in the UI.
# Put that token in .env as QA_WORKER_TOKEN.
docker compose up -d worker
```

The Odoo container installs `qa_dashboard` with demo data on first start. The
worker refuses to start without a token.

Details, volumes, backups and reverse-proxy notes are in
[DEPLOYMENT.md](DEPLOYMENT.md).

---

## First use

1. **Configuration → Settings** — review review requirements, default timeout,
   artifact retention and dashboard refresh interval.
2. **Projects** — create a project, then add websites, environments and
   functional modules.
3. **Test Management** — create suites, tags and test cases with ordered steps.
   Steps carry an automation selector and action when the case is automated.
4. **Test Execution → New Test Run** — select suites or cases and start a manual
   run, or choose a framework and queue an automated run.
5. **QA Reviews** — request a review of a completed run. A lead approves it or
   requests changes.
6. **Defect Management** — raise bugs from results or manually, and move them
   through the lifecycle.
7. **Automation → Automation Workers** — create a worker record and generate its
   token. The token is shown once.

The post-install hook grants the QA Administrator group to the default admin
user so the application is usable immediately. Other users receive roles
manually or through your normal provisioning process.

---

## Automation worker

The worker lives in [`qa_automation_worker/`](qa_automation_worker/README.md).

- It authenticates with a hashed worker token (`X-QA-Worker-Token`).
- It polls `/qa/api/worker/poll`, claims one job at a time, executes the cases
  and streams results back incrementally.
- It uploads screenshots, Playwright traces and failure page HTML as artifacts.
- Every browser request passes an SSRF guard that blocks loopback, private,
  link-local and metadata addresses unless explicitly allowed.
- Retries and per-job timeouts are configurable.

Build and run:

```bash
cd qa_automation_worker
docker build -t qa-worker .
docker run --rm --env-file .env qa-worker
```

The worker is optional. Manual execution, reporting, import/export and the
dashboard work without it.

---

## Import, export and reports

**Import** (`Test Management → Import Test Cases`):

- Formats: CSV, XLSX and JSON, from file or pasted text.
- Modes: create, update existing, skip duplicates.
- A preview is mandatory before import.
- Invalid rows are reported with row numbers and reasons; an error file is
  generated.
- Importing a step cell such as `Open page | | Page visible` creates real steps.
- Tags are created or reused per project.

**Export** (`Reports → Export Center`):

- Levels: global backup, project, website, module, suite, test case, run, bug,
  review history.
- Formats: CSV, XLSX, JSON, PDF and ZIP. ZIP contains one file per exported
  dataset and a manifest.
- Every export records the number of exported records on the wizard and as an
  attachment.

**Reports** (`Reports → Report Center`):

- Executive, project, execution, coverage, defect, regression, review,
  automation, team and traceability reports.
- Manual or scheduled (daily/weekly/monthly), with optional recipients.
- Generated files are stored as attachments and downloadable from the record.

Two QWeb PDF documents are also available from the Print menu on test runs and
bugs.

---

## Integrations

Configured under **Integrations**:

| Integration | Direction | Notes |
| --- | --- | --- |
| Jira | Outbound + callback | Create/link issues, receive status callbacks |
| Slack | Outbound | Incoming webhook notifications |
| GitHub | Outbound + callback | Commit/PR callbacks |
| GitLab | Outbound + callback | Pipeline callbacks |
| Generic webhook | Outbound + inbound | HMAC-SHA256 signed |
| AI provider | Outbound | Configuration only; no automatic data egress |

All outbound URLs are validated by the same SSRF guard used by the worker.
Secrets are restricted to the QA Administrator group and are never returned in
list views.

---

## Security model

- **Groups**: Viewer, QA Engineer, QA Team Lead, Automation Engineer, Developer,
  QA Administrator.
- **Record rules**: project members see their projects; leads and admins see
  all projects in allowed companies; company rules isolate data.
- **Worker API**: token hashed at rest, compared in constant time, disabled
  workers rejected, job ownership enforced.
- **Inbound webhooks**: HMAC-SHA256 over the raw body, constant-time comparison,
  clock-skew and size limits.
- **Outbound requests**: public-IP-only URL validation, redirect-safe worker
  guard, no internal metadata endpoints.
- **Audit**: sensitive changes are recorded with user, model, record, old/new
  values and optional IP; secrets are masked.

Full details and threat model are in [SECURITY.md](SECURITY.md).

---

## Testing

The module ships 94 automated tests covering models, services, HTTP endpoints
and wizards.

```bash
odoo-bin -c /etc/odoo/odoo.conf -d qa_dashboard_test \
    -u qa_dashboard --test-enable --stop-after-init --log-level=info
```

Expected result:

```
0 failed, 0 error(s) of 94 tests
```

The test suite creates its own records and does not depend on demo data.

---

## Verification status

The implementation was verified on Odoo 19.0 against a fresh database:

- Module install with `--with-demo`: **success**.
- Demo dataset: 2 projects, 2 websites, 2 environments, 3 modules, 2 suites,
  5 cases, 9 steps, 1 run, 3 results, 3 bugs, 3 requirements.
- Automated tests: **0 failed, 0 error(s) of 94 tests**.
- All 10 report types generated real attachments.
- CSV, XLSX, JSON, PDF and ZIP exports produced files.
- CSV import created a case, its step and its tag.
- 7 script-generation combinations produced non-empty code.
- Worker token issue and authentication succeeded.
- HTTP checks: `/qa/health` 200, `/qa/api/version` 200, authenticated
  `/qa/api/dashboard` returned live figures, backend JS and CSS assets 200 and
  contained the dashboard bundle.

The Playwright browser runner itself requires Playwright, which is installed in
the worker Docker image. It is not installed in the Odoo Python environment and
is intentionally never imported by Odoo.

---

## Documentation map

| Document | Purpose |
| --- | --- |
| [INSTALLATION.md](INSTALLATION.md) | Install, upgrade, uninstall, demo data |
| [DEPLOYMENT.md](DEPLOYMENT.md) | Docker Compose, production hardening, backups |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Components, data flow, design decisions |
| [DATABASE_SCHEMA.md](DATABASE_SCHEMA.md) | Models, fields, relations, constraints |
| [API_DOCUMENTATION.md](API_DOCUMENTATION.md) | Worker, dashboard, webhook and download APIs |
| [SECURITY.md](SECURITY.md) | Roles, record rules, SSRF, secrets, threat model |
| [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md) | Phased delivery plan and status |
| [DEVELOPMENT_LOG.md](DEVELOPMENT_LOG.md) | Chronological engineering log and verification |
| [qa_automation_worker/README.md](qa_automation_worker/README.md) | Worker protocol and operation |

---

## License

LGPL-3. See the module manifest.
