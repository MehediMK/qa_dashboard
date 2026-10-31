# Implementation Plan

This document records the delivery plan for QA Dashboard and the verified status
of each phase. All phases below are complete.

---

## Phase 1 — Addon foundation

**Goal:** A valid Odoo 19 module skeleton that installs cleanly.

Tasks:

- [x] Create the `qa_dashboard` addon with `__manifest__.py`.
- [x] Declare dependencies on `base`, `mail` and `web`.
- [x] Set up package structure: models, services, controllers, wizard, views,
      security, data, demo, report, static, tests.
- [x] Add `post_init_hook` to grant the QA Administrator group to the default
      administrator.
- [x] Confirm the module is discoverable and installable.

**Verified by:** fresh install into `qa_dashboard_verify`.

---

## Phase 2 — Domain models

**Goal:** Complete, real ORM models for the QA domain.

Tasks:

- [x] Project, website, environment, module, team, project member.
- [x] Test tag, suite, case, step, test data, case version.
- [x] Test run, result, step execution, execution log, worker, artifact.
- [x] Review, review comment, review history.
- [x] Bug, bug comment.
- [x] Requirement with computed coverage.
- [x] Report, import history, script generation.
- [x] Integration, integration log, webhook, webhook log, AI config.
- [x] Audit log and audit/project-scope mixins.
- [x] Sequences, SQL constraints and computed fields.
- [x] Test case versioning: snapshot on approval or result reference.

**Verified by:** model tests and fresh install.

---

## Phase 3 — Security

**Goal:** Role-based, multi-company, project-scoped access.

Tasks:

- [x] Six role groups with a `res.groups.privilege`.
- [x] Per-model ACLs for all groups.
- [x] Global company record rules on all business models.
- [x] Project membership rules and lead/admin overrides.
- [x] Admin-only secret fields.
- [x] Audit log restricted to lead and admin.
- [x] Business-method checks for approvals, reviews and overrides.

**Verified by:** security tests (membership, outsider, role checks, company
isolation, secret visibility).

---

## Phase 4 — Execution engine

**Goal:** Manual and automated execution with a real lifecycle.

Tasks:

- [x] Run creation from suites and cases.
- [x] Result and step execution preparation.
- [x] Manual start, progress, completion and cancellation.
- [x] Queueing for automated, scheduled and CI/CD runs.
- [x] Idempotency keys.
- [x] Rerun-failed producing a clean run.
- [x] Job payload builder.
- [x] Atomic job claiming with `FOR UPDATE SKIP LOCKED`.
- [x] Result callback with ownership and status validation.
- [x] Artifact storage with checksum and size limits.
- [x] Worker liveness cron.

**Verified by:** run lifecycle, queue, claim, callback, artifact and ownership
tests.

---

## Phase 5 — Review and override

**Goal:** QA lead review with auditable overrides.

Tasks:

- [x] Review request with original metric snapshot.
- [x] Approve and request-changes decisions.
- [x] Blocking comments prevent approval.
- [x] Role checks for reviewers.
- [x] Optional review override of the run status.
- [x] Review history.
- [x] Result override with mandatory reason and audit trail.

**Verified by:** review and override tests.

---

## Phase 6 — Defects and traceability

**Goal:** Full defect lifecycle and requirement coverage.

Tasks:

- [x] Bug lifecycle with validated transitions.
- [x] Duplicate and won't-fix handling.
- [x] Bug comments posted to chatter.
- [x] Related bugs constrained to the same project.
- [x] Jira link fields.
- [x] Requirements linked to suites, cases and bugs.
- [x] Computed coverage state and percentage.

**Verified by:** bug and requirement tests.

---

## Phase 7 — Import, export and reports

**Goal:** Real data movement in every direction.

Tasks:

- [x] CSV, XLSX and JSON import from file or pasted text.
- [x] Create / update / skip modes.
- [x] Mandatory preview and row-level validation.
- [x] Error report attachment.
- [x] Steps and tags created from imported rows.
- [x] Import history with counters.
- [x] Export at global, project, website, module, suite, case, run, bug and
      review level.
- [x] CSV, XLSX, JSON, PDF and ZIP output.
- [x] Ten report types.
- [x] Scheduled report generation cron.
- [x] QWeb PDF documents for runs and bugs.

**Verified by:** wizard tests plus shell verification of all report types and
all five export formats.

---

## Phase 8 — Script generation

**Goal:** Generate usable automation code from test steps.

Tasks:

- [x] Playwright JavaScript and TypeScript.
- [x] Cypress.
- [x] Selenium Python and Java.
- [x] Postman collection JSON.
- [x] k6.
- [x] Real action mapping; unmapped steps emitted as explicit TODO comments.
- [x] Script status and error handling.

**Verified by:** generator tests and shell verification of seven combinations.

---

## Phase 9 — Integrations

**Goal:** Connect to external tools safely.

Tasks:

- [x] Jira client and issue creation.
- [x] Slack notifications.
- [x] GitHub and GitLab configuration and callbacks.
- [x] Generic outbound webhooks with HMAC signing and retries.
- [x] Signed inbound webhooks with event handling.
- [x] Integration and webhook logs.
- [x] AI provider configuration.
- [x] SSRF validation on all URLs.

**Verified by:** integration tests and HTTP webhook tests.

---

## Phase 10 — Dashboard

**Goal:** A real OWL command centre.

Tasks:

- [x] OWL component registered as a client action.
- [x] JSON-RPC service.
- [x] KPI cards, trend, project comparison, module coverage, bug severity,
      flaky cases, team workload and recent runs.
- [x] Filters by project, website, environment, module, suite, engineer, test
      type, run status and date range.
- [x] Scoped SCSS.
- [x] Empty states and refresh.
- [x] All data from ORM and `_read_group`.

**Verified by:** dashboard service tests, HTTP endpoint test and asset check.

---

## Phase 11 — Automation worker

**Goal:** A separate, production-capable Playwright service.

Tasks:

- [x] Environment-based configuration with fail-fast validation.
- [x] HTTP client with retries and auth error handling.
- [x] Registration, heartbeat, poll, result, artifact and log calls.
- [x] Playwright runner with per-case contexts.
- [x] Step action mapping.
- [x] Retries and job timeout.
- [x] Screenshots, traces and page HTML on failure.
- [x] SSRF guard on every request.
- [x] Graceful shutdown.
- [x] Dockerfile with Chromium and an unprivileged user.
- [x] Docker Compose integration.

**Verified by:** worker service tests, token authentication test and HTTP
worker round-trip test. Playwright browser execution is validated in the Docker
image; Playwright is intentionally not installed in the Odoo environment.

---

## Phase 12 — Documentation and delivery

**Goal:** Operators and developers can install, run and extend the module.

Tasks:

- [x] `README.md`
- [x] `INSTALLATION.md`
- [x] `DEPLOYMENT.md`
- [x] `ARCHITECTURE.md`
- [x] `DATABASE_SCHEMA.md`
- [x] `API_DOCUMENTATION.md`
- [x] `SECURITY.md`
- [x] `IMPLEMENTATION_PLAN.md`
- [x] `DEVELOPMENT_LOG.md`
- [x] `qa_automation_worker/README.md`
- [x] Docker Compose, Odoo config and `.env.example`.
- [x] Module icon.

---

## Verification summary

| Check | Result |
| --- | --- |
| Fresh install with demo data | Passed |
| Automated tests | 0 failed, 0 error(s) of 94 tests |
| Report types | 10/10 generated |
| Export formats | 5/5 produced files |
| Import | Case + step + tag created |
| Script generation | 7/7 combinations generated |
| Worker token issue/authentication | Passed |
| HTTP health/version | 200 |
| Dashboard endpoint | Live figures returned |
| Backend JS/CSS assets | 200 and contain dashboard bundle |

---

## Future enhancements (not required for delivery)

These are intentionally out of scope for the current implementation:

- Native mobile app.
- AI-generated test cases (AI configuration exists; automatic generation does
  not).
- Additional worker runners for Cypress, Selenium and k6 (scripts can already
  be generated and run in external CI).
- Test case parameterisation across data rows.
- Advanced scheduling calendars beyond daily/weekly/monthly.
- Real-time WebSocket updates for the dashboard (current refresh is polling).
