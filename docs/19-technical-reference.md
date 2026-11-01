# 19. Technical Reference

This chapter is the technical map of the module: models, key fields, routes,
cron jobs, sequences, services, assets, security and source layout.

For deeper schema and API detail, also see the repository root documents
`../DATABASE_SCHEMA.md` and `../API_DOCUMENTATION.md`.

## 19.1 Module metadata

| Property | Value |
|---|---|
| Technical name | `qa_dashboard` |
| Version | `19.0.1.0.0` |
| Odoo version | 19.0 |
| Category | Quality Assurance |
| Application | Yes |
| Auto-install | No |
| License | LGPL-3 |
| Dependencies | `base`, `mail`, `web` |
| Post-init hook | `post_init_hook` (adds QA Administrator to `base.user_admin`) |

## 19.2 Source layout

```text
qa_dashboard/
├── __init__.py                 # imports models, wizard, controllers, hooks
├── __manifest__.py
├── hooks.py                    # post_init_hook
├── models/
│   ├── qa_mixin.py             # qa.audit.mixin, qa.project.scope.mixin
│   ├── qa_project.py           # project, website, environment, module, team, member
│   ├── qa_test_case.py         # tag, suite, case, step, data, version
│   ├── qa_test_run.py          # run, result, step execution, log, worker, artifact
│   ├── qa_review.py            # review, comment, history
│   ├── qa_bug.py               # bug, comment
│   ├── qa_requirement.py       # requirement
│   ├── qa_report.py            # report, import history, script generation
│   ├── qa_integration.py       # integration, log, webhook, webhook log, ai config
│   ├── qa_audit.py             # audit log
│   ├── qa_service_models.py    # abstract export/script service models
│   └── res_config_settings.py  # QA Settings fields
├── wizard/
│   ├── import_test_cases.py    # qa.import.test.cases
│   ├── export_qa_report.py     # qa.export.report
│   └── bulk_operation.py       # qa.bulk.operation
├── controllers/
│   ├── api.py                  # worker + dashboard JSON endpoints
│   ├── main.py                 # health, version, download
│   └── webhook.py              # inbound webhook, Jira, Git callbacks
├── services/
│   ├── dashboard_service.py    # dashboard aggregation
│   ├── execution_service.py    # job claim, result callback, artifacts
│   ├── export_service.py       # report data + CSV/XLSX/JSON/PDF/ZIP
│   ├── script_generator.py     # Playwright/Cypress/Selenium/Postman/k6
│   ├── playwright_service.py   # outbound Playwright service client
│   ├── jira_service.py
│   ├── slack_service.py
│   └── url_guard.py            # SSRF protection
├── security/
│   ├── qa_security.xml         # groups, privileges, record rules
│   └── ir.model.access.csv     # ACLs
├── data/
│   ├── sequence.xml
│   ├── mail_templates.xml
│   └── cron.xml
├── views/                      # one XML file per screen area + menus.xml
├── report/
│   ├── qa_reports.xml          # QWeb report actions
│   └── qa_report_templates.xml # QWeb templates
├── static/src/
│   ├── dashboard/              # Owl component (js, xml, scss)
│   ├── services/qa_service.js  # RPC service
│   └── scss/qa_dashboard.scss
├── demo/demo_data.xml
├── tests/
└── qa_automation_worker/       # separate Playwright worker (not imported by Odoo)
```

## 19.3 Models

All business models are prefixed `qa.`. `company_id` is present on every
company-scoped model.

### 19.3.1 Organisation

| Model | Description | Key fields |
|---|---|---|
| `qa.project` | Top-level container | name, code, owner_id, qa_lead_id, membership_ids, member_user_ids, status, health, start_date, end_date, company_id |
| `qa.website` | Application under test | name, code, project_id, base_url, website_type, health_status, last_health_check, response_code, response_duration, health_error |
| `qa.environment` | Execution target | name, code, project_id, website_id, environment_type, base_url, is_default, verify_ssl, timeout, parallelism, retries, headers_json, variables_json, status |
| `qa.module` | Functional module | name, code, project_id, parent_id, owner_id, sequence |
| `qa.team` | QA team | name, code, lead_id, member_ids, project_ids |
| `qa.project.member` | Project membership | project_id, user_id, role, allocation |

### 19.3.2 Test assets

| Model | Description | Key fields |
|---|---|---|
| `qa.test.tag` | Label | name, project_id, color, description |
| `qa.test.suite` | Case collection | name, code, project_id, module_id, suite_type, engineer_id, tag_ids, case_ids, case_count, automated_count |
| `qa.test.case` | Versioned test case | name, code, project_id, module_id, suite_id, website_id, test_type, priority, severity, state, automation_status, automation_framework, version, current_version_id, step_ids, data_ids, tag_ids, requirement_ids, engineer_id, last_result, change_summary |
| `qa.test.step` | Ordered step | case_id, sequence, action, input_data, expected_result, selector, automation_action, timeout, attachment |
| `qa.test.data` | Reusable data | name, code, project_id, case_id, data_type, value, description, is_sensitive, masked_value |
| `qa.test.case.version` | Immutable snapshot | case_id, version, name, description, preconditions, expected_result, test_data, steps_json, change_summary, created_by_id, is_current, state |

Constraints:

- `qa.test.case`: `unique (company_id, code)`
- `qa.test.case.version`: `unique (case_id, version)`

### 19.3.3 Execution

| Model | Description | Key fields |
|---|---|---|
| `qa.test.run` | Execution | name, reference, project_id, website_id, environment_id, suite_ids, case_ids, run_type, framework, priority, retries, parallelism, timeout, worker_id, triggered_by_id, branch, commit, build_number, idempotency_key, status, started_at, finished_at, duration, counts, pass_rate, progress, review_state, summary |
| `qa.test.result` | Case outcome | run_id, case_id, case_version_id, sequence, status, actual_result, comments, duration, executed_by_id, executed_at, is_override, original_status, override_reason, override_by_id, override_date, result_uid |
| `qa.step.execution` | Step outcome | result_id, step_id, sequence, action, expected_result, status, actual_result, duration, error_message, screenshot, log |
| `qa.execution.log` | Run log line | run_id, level, message, source, metadata, timestamp |
| `qa.test.artifact` | Evidence file | name, run_id, result_id, artifact_type, file, file_name, file_size, mime_type, checksum, retention_until, description |
| `qa.execution.worker` | Automation worker | name, code, token_hash, state, last_seen, hostname, frameworks, max_concurrency, active_jobs, worker_version, company_id |

Constraints:

- `qa.test.run`: `unique (company_id, idempotency_key)` where the key is set
- `qa.execution.worker`: `unique (company_id, code)`
- Artifact file size ≤ 100 MB (Python constraint)

### 19.3.4 Governance and defects

| Model | Description | Key fields |
|---|---|---|
| `qa.review` | Execution review | name, run_id, project_id, reviewer_id, requested_by_id, state, decision_note, override_result, original_pass_rate, original_run_status, reviewed_at, due_date, comment_ids, history_ids, blocking_comment_count |
| `qa.review.comment` | Review comment | review_id, result_id, step_id, author_id, comment, is_blocking |
| `qa.review.history` | Decision trail | review_id, action, from_state, to_state, user_id, note |
| `qa.bug` | Defect | name, reference, description, project_id, website_id, environment_id, module_id, test_case_id, run_id, result_id, severity, priority, status, developer_id, reporter_id, reproduction_steps, expected_result, actual_result, resolution, resolved_date, duplicate_of_id, related_bug_ids, jira_id, jira_url, attachment_ids, age_days |
| `qa.bug.comment` | Bug comment | bug_id, author_id, comment |
| `qa.requirement` | Requirement | name, code, project_id, module_id, description, acceptance_criteria, priority, state, owner_id, test_case_ids, suite_ids, bug_ids, coverage_state, coverage_percentage, case_count, defect_count |

Constraints:

- `qa.bug`: `unique (company_id, reference)`
- `qa.requirement`: `unique (company_id, code)`

### 19.3.5 Reporting and integration

| Model | Description | Key fields |
|---|---|---|
| `qa.report` | Report Center record | name, report_type, project_id, date_from, date_to, export_format, schedule, recipients, state, error_message, last_generated, next_run, attachment_id, row_count |
| `qa.import.history` | Import run | name, project_id, file_name, file_format, mode, counts, errors_json, state, attachment_id, user_id, duration |
| `qa.script.generation` | Generated script | name, framework, language, project_id, environment_id, suite_ids, case_ids, code, status, error_message, notes, generated_at |
| `qa.integration` | External integration | name, type, base_url, username, api_token, project_key, channel, webhook_url, secret, jira_issue_type, sync_enabled, last_sync, status, error_message, company_id |
| `qa.integration.log` | Integration call log | integration_id, operation, request_data, response_code, response_body, success, error, duration |
| `qa.webhook` | Incoming/outgoing webhook | name, direction, event_types, target_url, secret, active, retry_count, last_delivery, state, log_ids, delivery_count |
| `qa.webhook.log` | Delivery log | webhook_id, direction, event, payload, response_code, response_body, success, error, duration |
| `qa.ai.config` | AI provider | name, provider, endpoint, api_key, model, allow_confidential, last_status, error_message |
| `qa.audit.log` | Audit trail | user_id, model_name, res_id, res_name, operation, old_values, new_values, context_note, ip_address, company_id |

### 19.3.6 Abstract models

| Model | Purpose |
|---|---|
| `qa.audit.mixin` | Automatic audit logging of stored, non-computed fields; excludes password/token/secret keys and binaries |
| `qa.project.scope.mixin` | Shared project-scoping helpers |
| `qa.export.service` | Thin model wrapper around `QaExportService` |
| `qa.script.generator` | Thin model wrapper around `QaScriptGenerator` |

## 19.4 Status flows

```text
qa.test.case:      draft → in_review → approved → deprecated
qa.test.run:       draft → queued → running → completed | failed | cancelled
qa.test.result:    not_run → passed | failed | blocked | skipped | flaky
qa.review:         pending → approved | changes_requested | escalated | overridden
qa.bug:            new → confirmed → assigned → in_progress → fixed
                   → ready_for_retest → verified → closed
                   plus reopened, duplicate, wont_fix
qa.requirement:    draft → approved → implemented → verified → obsolete
qa.worker:         offline → online → busy → offline; disabled
qa.report:         draft → generated | error
qa.script:         draft → generated | error
qa.import.history: draft → completed | partial | failed
```

## 19.5 HTTP routes

### 19.5.1 Worker API (token-authenticated, `auth='none'`)

All routes are `POST`, `csrf=False`, `readonly=False`. The token is read from
`X-QA-Worker-Token` or the JSON payload.

| Route | Purpose | Success response |
|---|---|---|
| `/qa/api/worker/register` | Register/refresh worker, return poll interval | `{ok, worker_id, worker_name, poll_interval}` |
| `/qa/api/worker/heartbeat` | Update `last_seen` and state | `{ok}` |
| `/qa/api/worker/poll` | Claim a job (`FOR UPDATE SKIP LOCKED`) | `{ok, job}` |
| `/qa/api/worker/result` | Post a result callback | `{ok, ...}` |
| `/qa/api/worker/artifact` | Upload an artifact (base64, checksum, ≤100 MB) | `{ok, ...}` |
| `/qa/api/worker/log` | Upload up to 500 log entries | `{ok, accepted}` |

Error responses return `{ok: false, error: "..."}` with status 401 for
authentication errors and 400 otherwise.

### 19.5.2 User JSON-RPC endpoints (`auth='user'`)

| Route | Purpose |
|---|---|
| `/qa/api/dashboard` | Dashboard data for the given filters |
| `/qa/api/run/<run_id>` | Run status payload |

### 19.5.3 Public utility routes (`auth='none'`)

| Route | Method | Purpose |
|---|---|---|
| `/qa/health` | GET | Health probe |
| `/qa/api/version` | GET | Module version |
| `/qa/download/<attachment_id>` | GET | Authenticated download (`auth='user'`) |

### 19.5.4 Inbound webhooks (`auth='none'`, signed)

| Route | Purpose |
|---|---|
| `/qa/webhook/<webhook_id>` | Generic incoming webhook |
| `/qa/webhook/jira/<integration_id>` | Jira callback |
| `/qa/webhook/git/<provider>/<integration_id>` | GitHub/GitLab callback |

All require a valid HMAC-SHA256 signature over the raw body. The Jira callback
also accepts a `token` query parameter or a `token` field in the payload.

## 19.6 Webhook signature

Outgoing:

```text
X-QA-Signature: sha256=<hex(hmac_sha256(secret, raw_body))>
X-QA-Event: <event name>
Content-Type: application/json
```

Body:

```json
{"event": "<event>", "payload": { ... }}
```

Incoming accepted headers/parameters:

- `X-QA-Signature`
- `X-Hub-Signature-256`
- `X-Gitlab-Token`
- `signature` query parameter

## 19.7 Scheduled actions

| XML ID | Name | Interval | Method |
|---|---|---|---|
| `cron_qa_worker_offline` | QA: Mark stale automation workers offline | 5 minutes | `qa.execution.worker._cron_mark_offline` |
| `cron_qa_scheduled_reports` | QA: Generate scheduled reports | 1 hour | `qa.report._cron_generate_due` |
| `cron_qa_artifact_retention` | QA: Clean expired artifacts | 1 day | `qa.test.artifact._cron_clean_expired` |

## 19.8 Sequences

| XML ID | Code | Prefix | Padding | Company |
|---|---|---|---|---|
| `seq_qa_test_run` | `qa.test.run` | `RUN/%(year)s/` | 5 | Shared |
| `seq_qa_bug` | `qa.bug` | `BUG/%(year)s/` | 5 | Shared |
| `seq_qa_review` | `qa.review` | `REV/%(year)s/` | 5 | Shared |

Example: `RUN/2026/00001`.

## 19.9 Services

| Service | Responsibility |
|---|---|
| `dashboard_service` | Aggregates KPIs, trends, severity, project comparison, coverage, workload, flaky hotspots, recent runs. Caps trend results at 20,000 |
| `execution_service` | Worker authentication, job claim with `FOR UPDATE SKIP LOCKED`, result callback, artifact storage with checksum, log ingestion |
| `export_service` | Report data for ten report types; CSV, XLSX (openpyxl), JSON, PDF (reportlab), ZIP; raw record export |
| `script_generator` | Generates Playwright, Cypress, Selenium, Postman/Newman and k6 scripts from cases and steps |
| `playwright_service` | Optional outbound client for a Playwright service |
| `jira_service` | Creates and syncs Jira issues through an integration |
| `slack_service` | Sends Slack messages through an integration |
| `url_guard` | SSRF protection: blocks loopback, private, link-local, reserved, multicast and cloud metadata addresses; rejects credentials in URLs |

### URL guard blocked networks

`0.0.0.0/8`, `10.0.0.0/8`, `100.64.0.0/10`, `127.0.0.0/8`, `169.254.0.0/16`,
`172.16.0.0/12`, `192.0.0.0/24`, `192.0.2.0/24`, `192.168.0.0/16`,
`198.18.0.0/15`, `198.51.100.0/24`, `203.0.113.0/24`, `224.0.0.0/4`,
`240.0.0.0/4`, `::1/128`, `fc00::/7`, `fe80::/10`, `ff00::/8` and more.

Blocked hostnames include `localhost`, `metadata`, `metadata.google.internal`,
`instance-data` and `169.254.169.254`.

## 19.10 Security model

### Groups

| XML ID | Name | Implies |
|---|---|---|
| `group_qa_viewer` | Product Manager / Viewer | — |
| `group_qa_engineer` | QA Engineer | Viewer |
| `group_qa_lead` | QA Team Lead | Engineer |
| `group_qa_automation` | Automation Engineer | Engineer |
| `group_qa_developer` | Developer | Viewer |
| `group_qa_admin` | QA Administrator | Lead + Automation |

All groups belong to the **Quality Assurance** privilege under the **Quality
Assurance** module category.

### Record rules

- **Company rule** on every company-scoped model:
  `[('company_id', 'in', company_ids)]`
- **Membership rule** (Viewer group, inherited by Engineers and Developers):
  project-scoped records limited to projects where the user is a member, owner
  or QA lead.
- **Lead/Admin rule**: `[(1, '=', 1)]` on project-scoped models for
  `group_qa_lead` and `group_qa_admin`.
- **Audit rules**: Lead/Admin read; company isolation.

Models with **no record rules at all** (ACL-only access, no company or
membership isolation): `qa.team`, `qa.test.tag`, `qa.test.data`,
`qa.import.history`, `qa.script.generation`.

### ACLs

`security/ir.model.access.csv` defines per-group read/write/create/delete
rights. Notable choices:

- Viewer: read only.
- Developer: read everything; create/write bugs and bug comments; no delete.
- Engineer/Automation: CRUD on test assets, runs, results, bugs, reports,
  imports, scripts.
- Lead: CRUD plus reports/imports/scripts delete; read integrations, webhooks,
  workers, AI; read audit logs.
- Admin: full CRUD on all QA models, including workers, integrations, webhooks
  and AI.

## 19.11 Wizard models

| Model | Type | Purpose |
|---|---|---|
| `qa.import.test.cases` | Transient | Import test cases with preview |
| `qa.export.report` | Transient | Export data at nine levels |
| `qa.bulk.operation` | Transient | Bulk archive/activate/assign/priority/state |

Wizard XML actions are bound to the `qa.test.case` list view where applicable.

## 19.12 Assets

`web.assets_backend` includes:

```text
qa_dashboard/static/src/scss/qa_dashboard.scss
qa_dashboard/static/src/services/qa_service.js
qa_dashboard/static/src/dashboard/**/*.js
qa_dashboard/static/src/xml/**/*.xml
```

The dashboard is registered as the client action tag `qa_dashboard.dashboard`.
The RPC service is registered as `qa_dashboard` with a dependency on
`notification`.

### Dashboard component props

The Owl component declares the standard client-action props used by Odoo 19:
`state`, `resId`, `globalState` and `updateActionState`. This keeps the action
compatible with the Odoo 19 action service.

## 19.13 QWeb reports

| XML ID | Name | Model | Type |
|---|---|---|---|
| `report_qa_test_run` | QA Test Execution Report | `qa.test.run` | `qweb-pdf` |
| `report_qa_bug` | QA Defect Report | `qa.bug` | `qweb-pdf` |

Both are bound to their model's Print menu.

## 19.14 Settings parameters

| Key | Type | Default |
|---|---|---|
| `qa_dashboard.require_review_on_change` | Boolean | `True` |
| `qa_dashboard.require_independent_review` | Boolean | `True` |
| `qa_dashboard.default_execution_timeout` | Integer | `300` |
| `qa_dashboard.artifact_retention_days` | Integer | `90` |
| `qa_dashboard.worker_poll_interval` | Integer | `5` |
| `qa_dashboard.dashboard_refresh_seconds` | Integer | `0` |
| `qa_dashboard.ai_enabled` | Boolean | `False` |
| `qa_dashboard.webhook_public_url` | Char | empty |

Consumed at runtime: `require_review_on_change`,
`require_independent_review`, `worker_poll_interval`.

## 19.15 External Python dependencies

| Library | Used by | Tested version |
|---|---|---|
| `requests` | Health checks, integrations, webhooks | 2.31.0 |
| `openpyxl` | XLSX import/export | 3.1.2 |
| `reportlab` | PDF report/export | 4.1.0 |
| `wkhtmltopdf` (system) | QWeb PDF | present |

The worker has its own dependencies: `playwright>=1.45,<2` and
`requests>=2.31,<3`.

## 19.16 Tests

The module ships a test suite in `tests/`. Reference run:

```bash
cd /home/mirinfo/misl_proj/odoo/odoo19/community
./venv/bin/python odoo-bin \
  -c /home/mirinfo/misl_proj/odoo/odoo19/odoo.conf \
  -d qa_dashboard_test \
  -u qa_dashboard \
  --test-enable \
  --stop-after-init \
  --log-level=info
```

Expected: `0 failed, 0 error(s) of 94 tests`.

The suite covers security, workflows, dashboard data, imports/exports, worker
callbacks, webhooks and reports.

## 19.17 Extension points

| Need | Extension approach |
|---|---|
| Extra fields on cases | Inherit `qa.test.case` in a custom module |
| Different approval rules | Override `action_approve` / `action_submit_review` |
| Extra report type | Extend `QaExportService.report_data` and the selection |
| Automatic emails | Add a server action or module that sends the existing templates |
| Additional webhook events | Call `_dispatch_event` from the relevant model method |
| Extra dashboard widgets | Extend the Owl component and the dashboard service |
| Stricter project isolation | Add record rules to teams, tags, test data, import history, script generation |

Never modify the module in place for project-specific needs; create a custom
module that depends on `qa_dashboard`.

## 19.18 Related chapters

- [Feature Documentation](08-feature-documentation.md)
- [Administrator Guide](15-administrator-guide.md)
- [Glossary](20-glossary.md)
- `../ARCHITECTURE.md`, `../DATABASE_SCHEMA.md`, `../API_DOCUMENTATION.md`,
  `../SECURITY.md`
