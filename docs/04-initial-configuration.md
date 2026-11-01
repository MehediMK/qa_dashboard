# 4. Initial Configuration

This chapter explains the settings that exist in the module, where to find them,
what they actually do in the current code, and the recommended order for
configuring a new QA workspace.

> **Important:** Several settings are stored as Odoo system parameters but are
> not read by the current implementation. They are clearly marked **Partially
> implemented** below. Do not assume they change behaviour until you verify them
> on your instance.

## 4.1 Where settings live

`QA Dashboard > Configuration > Settings`

This opens the standard Odoo **Settings** form filtered to the `qa_dashboard`
application. Only users with **QA Administrator** (or Odoo Settings rights) can
open it. The same screen is also reachable from
`QA Dashboard > Automation > Framework Configuration` for QA administrators.

The settings are stored as `ir.config_parameter` records with the prefix
`qa_dashboard.`.

## 4.2 Settings reference

### 4.2.1 Test Case Review

| Property | Value |
|---|---|
| UI label | **Test Case Review** |
| Technical key | `qa_dashboard.require_review_on_change` |
| Type | Boolean (checkbox) |
| Default | Enabled (`True`) |
| Where | QA Settings → Quality Workflow |

**Purpose:** return an approved test case to review when its content changes.

**Verified behaviour:**

- When a test case is created, version 1 is stored.
- When content fields or steps change, the module updates the current version or
  creates a new version if the current one has already been used in a result.
- If the case was **Approved** and this setting is enabled, the case state
  changes to **In Review** and a chatter message is posted.
- If this setting is disabled, the version is still maintained, but the case
  stays **Approved** after the change.

**Recommended:** enabled. It prevents silent changes to approved test assets.

**Business impact:** disabled review-on-change means a release can be tested
with a case whose approved content no longer matches what was executed.

---

### 4.2.2 Independent Review

| Property | Value |
|---|---|
| UI label | **Independent Review** |
| Technical key | `qa_dashboard.require_independent_review` |
| Type | Boolean |
| Default | Enabled (`True`) |
| Where | QA Settings → Quality Workflow |

**Purpose:** prevent an engineer from reviewing their own execution.

**Verified behaviour:** when **Submit for Review** is clicked on a finished run:

1. The reviewer is normally the project's **QA Lead**.
2. If the selected reviewer is the user who triggered the run and this setting
   is enabled, the module searches for another user in the **QA Team Lead**
   group.
3. If no alternative lead exists, the action fails with:
   `No independent reviewer is available. Configure a QA Lead.`

If the setting is disabled, the submitter can be the reviewer (subject to the
review decision rules).

**Recommended:** enabled for production. It is a core control for audited QA.

**Business impact:** with no second QA lead, submission is blocked. Configure at
least two leads or disable the setting for small teams.

---

### 4.2.3 Default Timeout

| Property | Value |
|---|---|
| UI label | **Default Timeout** |
| Technical key | `qa_dashboard.default_execution_timeout` |
| Type | Integer (seconds) |
| Default | `300` |
| Where | QA Settings → Execution |

**Purpose (intended):** provide the default execution timeout for new runs.

**Status: Partially implemented.** The value is saved as a system parameter, but
the current source does not read it when creating a run. A new test run uses the
field default `300` seconds independently. Changing this setting therefore does
not change run defaults in the verified code.

**Recommended:** leave at `300` and set the timeout explicitly on each run or
environment.

**Business impact:** none until the parameter is wired into run creation.

---

### 4.2.4 Worker Poll Interval

| Property | Value |
|---|---|
| UI label | **Worker Poll Interval** |
| Technical key | `qa_dashboard.worker_poll_interval` |
| Type | Integer (seconds) |
| Default | `5` |
| Where | QA Settings → Execution |

**Purpose:** tell an automation worker how often to poll for jobs.

**Verified behaviour:** the worker registration endpoint
`/qa/api/worker/register` returns this value as `poll_interval`. The worker can
use it to schedule polling.

**Recommended:** `5` seconds for small teams; `10–30` seconds for large
installations to reduce request volume.

**Business impact:** a very low value increases server load; a very high value
delays job pickup.

---

### 4.2.5 Artifact Retention

| Property | Value |
|---|---|
| UI label | **Artifact Retention** |
| Technical key | `qa_dashboard.artifact_retention_days` |
| Type | Integer (days) |
| Default | `90` |
| Where | QA Settings → Storage and Dashboard |

**Purpose (intended):** delete screenshots, videos and traces after a retention
period.

**Status: Partially implemented.** The daily cron `QA: Clean expired artifacts`
deletes artifacts whose `retention_until` date is in the past. However, the
current artifact upload path does **not** calculate `retention_until` from this
setting. Artifacts without a retention date are never deleted by the cron.

**Recommended:** treat this setting as documentation of policy, and ensure your
worker or process sets `retention_until` if automatic deletion is required.
Verify on your instance before relying on it.

**Business impact:** disk usage can grow indefinitely if retention dates are not
set.

---

### 4.2.6 Dashboard Refresh

| Property | Value |
|---|---|
| UI label | **Dashboard Refresh** |
| Technical key | `qa_dashboard.dashboard_refresh_seconds` |
| Type | Integer (seconds) |
| Default | `0` (disabled) |
| Where | QA Settings → Storage and Dashboard |

**Purpose (intended):** set a default automatic refresh interval for the
dashboard.

**Status: Partially implemented.** The dashboard has its own **Auto refresh**
selector (Off, 30s, 1m, 5m) that starts at **Off**. The saved system parameter is
not read by the dashboard JavaScript in the verified code.

**Recommended:** use the on-screen selector. Keep the setting at `0` unless it is
wired in a future version.

**Business impact:** none until the parameter is consumed by the dashboard.

---

### 4.2.7 Enable AI Features

| Property | Value |
|---|---|
| UI label | **Enable AI Features** |
| Technical key | `qa_dashboard.ai_enabled` |
| Type | Boolean |
| Default | Disabled (`False`) |
| Where | QA Settings → Optional AI Assistance |

**Purpose (intended):** gate optional AI assistance.

**Status: Partially implemented.** The module provides an **AI Providers**
configuration model (`qa.ai.config`) with provider, endpoint, API key, model,
confidential-data flag and a **Test Connection** button. No verified code path
uses the `ai_enabled` parameter to enable or disable AI operations, and no
automatic AI test generation is implemented in this module.

**Recommended:** leave disabled unless you explicitly configure and test an AI
provider. AI is optional and is not required for any QA workflow.

**Business impact:** none on manual or automated testing, reviews or reports.

---

### 4.2.8 Public Odoo URL

| Property | Value |
|---|---|
| UI label | **Public Odoo URL** |
| Technical key | `qa_dashboard.webhook_public_url` |
| Type | Text |
| Default | Empty |
| Where | QA Settings → Public URL |

**Purpose:** record the publicly reachable Odoo base URL for worker and webhook
documentation.

**Status: Informational.** The value is stored, but no verified source code
consumes it automatically. The help text says it is used in documentation and
worker configuration. It is never used to authenticate and must not contain
credentials.

**Recommended:** set it to your public HTTPS base URL, for example
`https://odoo.example.com`, so administrators have one canonical value to copy
into worker configuration.

**Business impact:** documentation and operational consistency only.

> **Screenshot placeholder — `screenshots/04-01-settings.png`**
> Open `QA Dashboard > Configuration > Settings` as a QA Administrator. Capture
> the whole form at 1440 px width, showing the Quality Workflow, Execution,
> Storage and Dashboard, Optional AI Assistance and Public URL blocks. Caption:
> “QA Settings with the verified and partially implemented options.”

## 4.3 Settings summary

| Setting | Default | Verified effect | Status |
|---|---|---|---|
| Test Case Review | On | Approved case returns to In Review after content changes | Implemented |
| Independent Review | On | Prevents self-review when another lead exists | Implemented |
| Default Timeout | 300 s | Not read by run creation | Partially implemented |
| Worker Poll Interval | 5 s | Returned to registering workers | Implemented |
| Artifact Retention | 90 days | Cron deletes only artifacts with an expired `retention_until` | Partially implemented |
| Dashboard Refresh | 0 | Dashboard uses its own selector instead | Partially implemented |
| Enable AI Features | Off | No verified gating of AI operations | Partially implemented |
| Public Odoo URL | Empty | Stored for documentation/worker setup | Informational |

## 4.4 Recommended configuration order

Configure in this order so that each record can reference the previous one.

### Step 1 — Company and email

1. Open **Settings → Companies** and confirm the company name, address and
   email. The company email is used by the mail templates and report emails.
2. If you use multiple companies, enable multi-company and create the companies
   before creating QA projects.

### Step 2 — Users and QA groups

1. Create or open users.
2. Assign one or more QA groups: **Product Manager / Viewer**, **QA Engineer**,
   **QA Team Lead**, **Automation Engineer**, **Developer**, **QA
   Administrator**.
3. At least one user should be **QA Team Lead** for the project, otherwise
   independent review cannot find a reviewer.

See [Roles and Permissions](05-user-roles-and-permissions.md).

### Step 3 — Project

`QA Dashboard > Projects > New`

| Field | Guidance |
|---|---|
| Name | Business-readable name, e.g. `Aurora Commerce Platform` |
| Code | Short unique code, e.g. `AURORA-ECOM` |
| Project Owner | Accountable manager |
| QA Lead | Reviewer and approver for this project |
| Status | Planning, Active, On Hold, Completed, Archived |
| Health | Healthy, At Risk, Critical |
| Start/End date | Optional planning dates |
| Teams | Optional QA teams |
| Memberships | Users and roles (see below) |

Add **Memberships** for every user who must see the project. Non-lead users only
see projects where they are a member, QA lead or owner. This is enforced by
record rules.

### Step 4 — Websites / applications

`QA Dashboard > Websites > New`

- Name, code, project.
- Base URL (public URL used for health checks and automation).
- Website type: Web Application, Mobile Web, API, Admin Portal, E-commerce,
  Other.
- Optional **Run Health Checks** from the project form checks every website.

> Private, loopback and link-local URLs are rejected by the URL guard.

### Step 5 — Environments

`QA Dashboard > Environments > New`

- Name, code, project, optional website.
- Environment type: Development, Staging, UAT, Production, Custom.
- Base URL, default environment flag, SSL verification.
- Execution timeout, parallelism, retries.
- Optional headers JSON and variables JSON. Do not store secrets in plain text;
  secrets are not logged but the fields are readable by users with access.

### Step 6 — Functional modules

`QA Dashboard > Modules > New`

- Name, code, project, optional parent module.
- Owner and sequence.
- Modules drive automation coverage and reporting.

### Step 7 — Teams and memberships

`QA Dashboard > Team Management`

- Team name, code, lead, members.
- Link teams to projects.
- Project memberships define role (lead, engineer, developer, viewer, etc.) and
  allocation.

### Step 8 — Tags, suites and requirements

1. `Test Management > Test Tags` — create reusable labels (smoke, regression,
   payment, etc.).
2. `Test Management > Test Suites` — create suites per module and type.
3. `Test Management > Requirements` — record requirement code, acceptance
   criteria, owner and link test cases.

### Step 9 — Test cases and steps

`Test Management > Test Cases > New`

- Name, code, project, module, suite, website.
- Test type, priority, severity, assigned engineer.
- Automation status and framework.
- Preconditions, expected result, test data.
- **Test Steps** tab: ordered actions with input, expected result, selector,
  automation action and timeout.
- **Test Data** tab: reusable data records, with sensitive-value masking.
- **Requirements** tab: link requirements.

A test case is created as **Draft**. See
[Approval Workflow](11-approval-workflow.md).

### Step 10 — Automation worker (optional)

1. `QA Dashboard > Automation > Automation Workers > New`.
2. Set name, code, supported frameworks and max concurrency.
3. Save. A token is generated automatically, but it is only shown once when
   you click **Generate New Token**.
4. Copy the token immediately into the worker environment as
   `QA_WORKER_TOKEN`.
5. Start the worker and confirm its state becomes **Online** within a few
   minutes.

Only QA Administrators can generate tokens.

### Step 11 — Integrations (optional)

- `Integrations > Jira / Slack / GitHub / GitLab` — configure base URL, token,
  project key/channel, and use **Test Connection**.
- `Integrations > Webhooks` — configure incoming or outgoing webhooks with a
  shared secret; use **Send Test Delivery** for outgoing webhooks.
- `Integrations > AI Providers` — optional; configure only if you have a
  verified use case.

All integration URLs pass the SSRF guard.

### Step 12 — Reports

1. `Reports > Report Center > New`.
2. Choose report type, project, date range, format and schedule.
3. Use **Generate Report** to test it, then **Download**.
4. Add recipients if the report must be emailed.

See [Reports and Analytics](12-reports-and-analytics.md).

## 4.5 Recommended baseline configuration

| Area | Recommendation |
|---|---|
| Review on change | Enabled |
| Independent review | Enabled, with at least two QA leads |
| Default timeout | 300 s per run unless the suite needs longer |
| Worker poll | 5–15 s |
| Artifact retention | Define a policy; set `retention_until` if cleanup is required |
| Dashboard refresh | Off by default; enable 1–5 minutes during active releases |
| AI | Disabled unless explicitly approved |
| Public URL | Set to the HTTPS base URL, no credentials |
| Health checks | Only for publicly reachable URLs |
| Multi-company | Create projects in the correct company; never share projects across companies |

## 4.6 Verifying configuration

After setup, check:

1. A non-admin user sees only their member projects.
2. A QA Engineer can create a test case but cannot approve it.
3. A QA Lead can approve a test case and decide a review.
4. A completed run can be submitted for review and appears under
   `QA Reviews > Pending Reviews`.
5. The dashboard shows the project after a run exists.
6. Report generation produces a downloadable file.
7. If automation is configured, the worker shows **Online** and picks up a
   queued run.
