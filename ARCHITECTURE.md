# Architecture

This document describes the components, data flow, design decisions and
extension points of QA Dashboard.

---

## 1. Goals and constraints

1. **Real functionality.** Every dashboard figure, report and export is derived
   from Odoo records through the ORM or `_read_group`. There is no mock data
   path in production code.
2. **Browser automation is out-of-process.** Playwright is never imported by
   Odoo. A separate worker performs browser work, so a hung browser cannot
   occupy an Odoo HTTP worker.
3. **Multi-company and project isolation.** Every business record is company
   scoped, and project records are further restricted by membership.
4. **Auditability.** Reviews, overrides, integrations and sensitive changes are
   recorded with the acting user and before/after values.
5. **Odoo 19 idioms.** The code uses `models.Constraint`, `<list>` views,
   `_read_group`, `request.make_json_response`, `res.groups.privilege` and
   `readonly=False` on mutating HTTP routes.

---

## 2. Component overview

```
┌──────────────────────────────────────────────────────────────────────────┐
│ Odoo 19 addon: qa_dashboard                                              │
│                                                                          │
│  ┌────────────┐  ┌──────────────┐  ┌─────────────┐  ┌────────────────┐  │
│  │  Models    │  │  Services    │  │ Controllers │  │  OWL frontend  │  │
│  │  (ORM)     │◀▶│ dashboard,   │◀▶│ api,        │◀▶│  dashboard.js  │  │
│  │            │  │ export,      │  │ webhook,    │  │  qa_service.js │  │
│  │            │  │ execution,   │  │ main        │  │  dashboard.xml │  │
│  │            │  │ script,      │  │             │  │  scss          │  │
│  │            │  │ jira, slack, │  │             │  │                │  │
│  │            │  │ url_guard    │  │             │  │                │  │
│  └─────┬──────┘  └──────┬───────┘  └──────┬──────┘  └────────────────┘  │
│        │                │                 │                              │
│  ┌─────▼────────────────▼─────────────────▼──────────────────────────┐  │
│  │ PostgreSQL: qa_* tables, ir_attachment, mail_*, res_*              │  │
│  └────────────────────────────────────────────────────────────────────┘  │
│                                                                          │
│  Cron: worker liveness · scheduled reports · artifact retention          │
└──────────────────────────────────────────────────────────────────────────┘
             ▲                                        ▲
             │ JSON over HTTPS                        │ JSON over HTTPS
             │ signed webhooks                        │ worker token
             │                                        │
┌────────────┴─────────────┐            ┌─────────────┴──────────────────┐
│ External systems         │            │ Playwright worker              │
│ Jira, Slack, GitHub,     │            │ config · client · runner ·     │
│ GitLab, generic webhooks │            │ security · main                │
└──────────────────────────┘            └────────────────────────────────┘
```

---

## 3. Module layout

```
qa_dashboard/
├── __manifest__.py            Module metadata, data files, assets
├── __init__.py                Imports models, services, wizards, controllers, hook
├── hooks.py                   post_init_hook: admin role bootstrap
├── models/
│   ├── qa_mixin.py            Audit mixin and project-scope mixin
│   ├── qa_project.py          Project, website, environment, module, team, member
│   ├── qa_test_case.py        Tag, suite, case, step, data, version
│   ├── qa_test_run.py         Run, result, step execution, log, worker, artifact
│   ├── qa_review.py           Review, comment, history
│   ├── qa_bug.py              Bug and bug comment
│   ├── qa_requirement.py      Requirement and coverage computation
│   ├── qa_report.py           Report, import history, script generation
│   ├── qa_integration.py      Integration, webhook, AI config and logs
│   ├── qa_audit.py            Audit log
│   ├── qa_service_models.py   Abstract service facades
│   └── res_config_settings.py Settings
├── services/
│   ├── dashboard_service.py   ORM aggregations for the dashboard
│   ├── execution_service.py   Job payload, claim, callbacks, artifacts
│   ├── export_service.py      Report data collection and rendering
│   ├── script_generator.py    Playwright/Cypress/Selenium/Postman/k6
│   ├── jira_service.py        Jira API client
│   ├── slack_service.py       Slack API client
│   └── url_guard.py           Server-side SSRF validation
├── controllers/
│   ├── api.py                 Worker + dashboard JSON endpoints
│   ├── webhook.py             Inbound signed webhooks
│   └── main.py                Health, version, attachment download
├── wizard/                    Import, export, bulk operation
├── views/                     List, form, kanban, search, menus
├── security/                  Groups, record rules, ACLs
├── data/                      Sequences, mail templates, cron
├── demo/                      Demo dataset
├── report/                    QWeb PDF documents
├── static/                    OWL dashboard, SCSS, icon
├── tests/                     94 automated tests
└── qa_automation_worker/      Standalone worker package
```

---

## 4. Domain model

The domain is organised in five layers:

1. **Landscape** — project, website, environment, module, team, membership.
2. **Definition** — suite, tag, test case, step, test data, version.
3. **Execution** — run, result, step execution, log, artifact.
4. **Quality control** — review, review comment, review history, bug.
5. **Governance** — requirement, audit log, integration, webhook, report.

Key relationships:

```
qa.project 1─* qa.website
           1─* qa.environment
           1─* qa.module
           1─* qa.test.suite 1─* qa.test.case 1─* qa.test.step
           1─* qa.test.case   1─* qa.test.case.version
           1─* qa.test.run    1─* qa.test.result 1─* qa.step.execution
           1─* qa.bug
           1─* qa.requirement *─* qa.test.case
qa.test.run 1─* qa.review 1─* qa.review.comment
qa.test.result 1─* qa.bug
qa.test.result *─1 qa.test.case.version
```

Full field-level detail is in [DATABASE_SCHEMA.md](DATABASE_SCHEMA.md).

---

## 5. Request and data flows

### 5.1 Dashboard

```
Browser (OWL)
   │ POST /qa/api/dashboard  {filters}
   ▼
controllers/api.py :: dashboard   (auth='user', type='jsonrpc')
   ▼
services/dashboard_service.get_dashboard_data(env, filters)
   │ search / filtered / _read_group
   ▼
PostgreSQL
   ▼
JSON {kpis, trend, project_comparison, module_coverage,
      bug_severity, flaky_cases, team_workload, recent_runs, ...}
   ▼
OWL renders cards, charts and tables
```

The service applies `company_id in env.companies.ids`, so the dashboard is
always company scoped. Project filters narrow every query consistently.

### 5.2 Manual execution

```
User creates qa.test.run (run_type=manual)
   ▼
action_start()
   ├─ validates selected cases
   ├─ _prepare_results(): one result per case + step executions
   ├─ status = running
   ▼
User records result status / step outcomes
   ▼
action_complete() validates all results are executed
   ├─ recomputes counters
   ├─ status = completed / failed
   ├─ posts to chatter
   └─ dispatches webhook events
```

### 5.3 Automated execution

```
User queues run (run_type automated/scheduled/cicd, framework=playwright)
   ▼
action_queue(): status = queued, job visible to workers
   ▼
Worker poll → /qa/api/worker/poll
   ▼
execution_service.claim_job(env, worker, frameworks)
   ├─ env.flush_all()
   ├─ SELECT ... FOR UPDATE SKIP LOCKED
   ├─ sets worker, status=running, started_at
   └─ returns job payload (cases, steps, environment, retries, timeout)
   ▼
Worker executes in Playwright
   ├─ POST /qa/api/worker/log      (incremental logs)
   ├─ POST /qa/api/worker/result   (incremental results)
   ├─ POST /qa/api/worker/artifact (screenshot, trace, HTML)
   └─ POST /qa/api/worker/result   {complete: true}
   ▼
execution_service.process_result_callback()
   ├─ validates statuses and ownership
   ├─ writes result and step executions
   ├─ completes run when all results are final
   └─ dispatches webhook events
```

### 5.4 Review and override

```
action_request_review() on a completed run
   ▼
qa.review (pending, reviewer, original metrics snapshot)
   ▼
Lead: action_approve() / action_request_changes()
   ├─ blocking comments prevent approval
   ├─ reviewer must hold lead/admin role
   ├─ optional override_result adjusts the run status
   ├─ history row written
   └─ run.review_state updated
```

Result overrides use `action_override_result()` on `qa.test.result`. A reason is
mandatory, the original status is preserved, and the change is written to the
audit log.

### 5.5 Versioning

```
qa.test.case
   ├─ current_version_id ──▶ qa.test.case.version (steps_json snapshot)
   └─ version_ids
```

Rules:

- The first approval (or first result reference) creates a version snapshot.
- Editing content while `state != approved` and while no result references the
  current version updates the existing version in place.
- Editing after approval, or after a result references the version, creates a
  new version and returns the case to review.
- Results always link to the version they executed, so historical evidence does
  not change when the case is edited.

### 5.6 Import

```
Wizard (file or pasted text)
   ▼ action_parse()
Parser: CSV / XLSX / JSON
   ├─ normalises headers
   ├─ validates required columns
   ├─ builds preview and row-level errors
   ▼ action_import()
Creates qa.import.history
   ├─ create / update / skip modes
   ├─ creates case, steps, tags, optional suite/module
   ├─ writes counters and error attachment
   └─ rolls back nothing silently: each row result is recorded
```

### 5.7 Export and reports

```
qa.report.action_generate()
   ▼
export_service.report_data(report)
   ├─ selects the domain per report type
   ├─ computes rows from ORM records
   ▼
export_service.render(data, format, name)
   ├─ CSV / XLSX / JSON / PDF
   ▼
ir.attachment + state=generated + row_count
```

The export wizard follows the same renderer with additional levels (global,
website, module, suite, case, run, bug, review) and a ZIP packaging path.

### 5.8 Outbound webhooks

```
Domain event (run.completed, bug.created, review.decided)
   ▼
qa.webhook._dispatch_event(event, payload)
   ├─ filters active outgoing webhooks by event_types
   ├─ validates target_url with url_guard
   ├─ HMAC-SHA256 signs the JSON body
   ├─ retries with exponential backoff
   └─ writes qa.webhook.log
```

### 5.9 Inbound webhooks

```
POST /qa/webhook/<id>
   ├─ size limit
   ├─ load webhook, require active + incoming
   ├─ HMAC-SHA256 over raw body, constant-time compare
   ├─ parse JSON
   ├─ dispatch event (run.trigger, bug.updated, ping, ...)
   ├─ record qa.webhook.log
   └─ return JSON
```

Jira and Git provider callbacks use dedicated routes with the same verification
model.

---

## 6. Worker architecture

```
qa_automation_worker/
├── Dockerfile
├── requirements.txt
└── worker/
    ├── __main__.py     python -m worker
    ├── main.py         lifecycle, registration, poll loop, heartbeat
    ├── config.py       environment configuration
    ├── client.py       Odoo HTTP client, retries, auth errors
    ├── runner.py       Playwright execution, artifacts, retries
    └── security.py     SSRF guard for every browser request
```

### Lifecycle

1. Load and validate configuration. Fail fast without a URL or token.
2. Start Playwright and the browser.
3. Register with `/qa/api/worker/register`; retry until accepted.
4. Start a heartbeat task.
5. Poll for jobs. On a job, execute it and submit results.
6. On SIGINT/SIGTERM, stop polling, finish the current job, close the browser.

### Execution

- Each case runs in a fresh browser context.
- Steps map `automation_action` to Playwright operations.
- Steps without a selector/action are reported as TODO and do not fake a pass.
- Failures capture a full-page screenshot and page HTML.
- Tracing is enabled and uploaded on failure.
- Case retries use the run's retry count (bounded by configuration).
- A hard job timeout prevents a stuck browser from blocking the worker forever.

### SSRF guard

The worker validates every request URL and every redirect target:

- Scheme must be `http` or `https`.
- Hostnames in a blocklist (`localhost`, metadata services) are rejected.
- Resolved IPs must be public; loopback, private, link-local, CGNAT, multicast
  and reserved ranges are rejected.
- `QA_WORKER_ALLOW_PRIVATE_HOSTS=true` is available for controlled labs and is
  documented as unsafe for production.

Odoo applies a similar guard when saving URLs (`services/url_guard.py`), so
unsafe targets are rejected before a job is queued.

---

## 7. Frontend

The dashboard is an OWL component registered in the `web.assets_backend`
bundle.

| File | Role |
| --- | --- |
| `static/src/dashboard/dashboard.js` | OWL component, filters, rendering, refresh |
| `static/src/services/qa_service.js` | JSON-RPC wrapper around `/qa/api/dashboard` |
| `static/src/xml/dashboard.xml` | QWeb template for the component |
| `static/src/scss/qa_dashboard.scss` | Scoped styles under `.o_qa_dashboard` |

Design choices:

- Data is fetched from the server on mount and on filter changes; the component
  does not compute business metrics.
- All styles are scoped to `.o_qa_dashboard` to avoid leaking into the backend.
- The component is registered as a client action and opened from the
  **Overview** menu.
- Empty states are explicit; missing data is never replaced with fake values.

---

## 8. Services and separation of concerns

| Service | Responsibility | Called by |
| --- | --- | --- |
| `dashboard_service` | Aggregations and filter domains | API controller |
| `execution_service` | Job payload, claim, callbacks, artifacts | API controller, tests |
| `export_service` | Report data and file rendering | `qa.report`, export wizard |
| `script_generator` | Framework-specific code generation | `qa.script.generation` |
| `jira_service` | Jira REST calls | `qa.integration` |
| `slack_service` | Slack webhook calls | `qa.integration`, events |
| `url_guard` | SSRF validation for saved/outbound URLs | integrations, webhooks |

Services receive an `env` and never rely on `request`, so they are usable from
cron, tests and controllers alike.

---

## 9. Odoo 19 compatibility decisions

| Area | Decision |
| --- | --- |
| SQL constraints | `models.Constraint(...)` instead of `_sql_constraints` |
| Views | `<list>` instead of `<tree>` |
| Grouping | `_read_group` instead of deprecated `read_group` |
| Group privileges | `res.groups.privilege` and `privilege_id` |
| Cron | No `numbercall` / `doall`; `active` and interval fields only |
| Search views | No `expand` / `string` attributes on `<group>` |
| One2many copy | `copy=True` explicitly where lines must be duplicated |
| HTTP responses | `request.make_json_response(...)` |
| Superuser env | `request.env(user=SUPERUSER_ID, su=True)` |
| Mutating HTTP routes | `readonly=False` to avoid read-only cursor retries |
| Admin bootstrap | `post_init_hook`, not XML `users` updates |
| Test users | `self.env.user` is superuser in tests; use `.with_user(...)` |

---

## 10. Extension points

- **New report type**: add a selection value, a `_<type>_data` method in
  `export_service`, and a domain if needed.
- **New framework**: extend `qa.test.run.framework`, add a branch in
  `script_generator.generate`, and a worker runner if execution is required.
- **New integration**: add a type to `qa.integration`, a service module, and a
  callback route if inbound events are needed.
- **New dashboard section**: add an aggregation in `dashboard_service` and a
  block in `dashboard.xml`; no hard-coded data.
- **New role**: add a `res.groups` record, ACL rows, and record rules.

---

## 11. Known boundaries

- Playwright is not installed in the Odoo Python environment by design; the
  worker image provides it.
- PDF rendering depends on Odoo's `wkhtmltopdf` setup.
- AI provider records are configuration only; the addon does not send QA data to
  an AI service automatically.
- Automation supports the frameworks listed in the run model; the bundled
  worker executes Playwright. Other frameworks can be generated as scripts and
  executed by external CI.
