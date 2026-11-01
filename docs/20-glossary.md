# 20. Glossary

Terms used throughout this documentation. Business terms are explained first,
then technical terms.

## 20.1 Business and QA terms

| Term | Definition |
|---|---|
| **Acceptance criteria** | The conditions a requirement must satisfy to be accepted. Stored on a requirement. |
| **Approved (test case)** | The state in which a QA Team Lead has accepted a test case as correct and usable. |
| **Artifact** | Evidence produced by an execution: screenshot, video, Playwright trace, log, report or other file. Maximum 100 MB each. |
| **Automation coverage** | The share of test cases marked **Automated**, shown per module on the dashboard and in reports. |
| **Blocked (result)** | The test could not be executed because of an environment or dependency problem. Excluded from the pass-rate denominator. |
| **Blocker** | The highest severity, indicating the product cannot be used. |
| **Bug / Defect** | A recorded deviation from expected behaviour, tracked through a lifecycle to Closed. |
| **Chatter** | The message, activity, follower and attachment panel at the bottom of a record form. |
| **CI/CD run** | A run triggered by a continuous integration or delivery pipeline. |
| **Critical** | A high severity level; critical and blocker defects are highlighted on the dashboard. |
| **Decision note** | The written justification required for requesting changes, escalating or overriding a review. |
| **Deprecated** | A retired test case state; kept for history but not for new runs. |
| **Environment** | The target where tests run: development, staging, UAT, production or custom. |
| **Escalated (review)** | A review raised to a higher authority with a written reason. |
| **Execution** | A single run of one or more test cases. Used interchangeably with **test run**. |
| **Execution review** | The formal decision on a finished run: approve, request changes, escalate or override. |
| **Failure rate** | Failed results ÷ (passed + failed + flaky) × 100. |
| **Flaky** | A result that passes and fails inconsistently. Counts in the pass-rate denominator. |
| **Functional module** | A part of the product under test, such as Checkout or Catalogue. |
| **Health check** | An HTTP GET against a website or environment URL that records reachability and response time. |
| **Idempotency key** | A unique key on an automated run that prevents duplicate execution requests. |
| **Import history** | The record of an import run, including counts, state and an error report. |
| **Independent review** | A setting that prevents the user who triggered a run from reviewing it. |
| **Manual run** | A run executed by a person through the Odoo interface. |
| **Membership** | A link between a user and a project with a role and allocation; drives project visibility. |
| **Module (QA)** | See **Functional module**. |
| **Not Run** | A result that has not been executed. Excluded from the pass rate. |
| **Override (result)** | A QA lead's correction of a result status, with a mandatory reason and an audit entry. |
| **Override Outcome (review)** | A review decision that forces the run to Completed or Failed with a mandatory justification. |
| **Pass rate** | Passed results ÷ (passed + failed + flaky) × 100. |
| **Playwright worker** | The separate Python service that executes automated browser tests. |
| **Project** | The top-level QA container: websites, environments, modules, suites, cases, runs, bugs and requirements. |
| **QA Lead** | The user responsible for approving cases and deciding reviews on a project. |
| **Regression** | Re-testing previously working functionality to detect new breakage. |
| **Requirement** | A statement of what the product must do, with acceptance criteria and computed coverage. |
| **Result** | The outcome of one test case within one run. |
| **Rerun Failed** | Creating a new draft run containing only the failed and blocked cases of a finished run. |
| **Review** | A formal decision record on a finished run. |
| **Run** | See **Execution**. |
| **Script generation** | Producing automation code from test cases for Playwright, Cypress, Selenium, Postman or k6. |
| **Severity** | The impact of a defect: Minor, Major, Critical, Blocker. |
| **Skipped (result)** | A test intentionally not executed. Excluded from the pass rate. |
| **Smoke test** | A fast, shallow test of core functionality. |
| **Step** | One action within a test case, with input, expected result, selector and timeout. |
| **Step execution** | The outcome of one step within one result. |
| **Suite** | A named collection of test cases, usually grouped by module and type. |
| **Test case** | A versioned, documented check with steps, expected results and ownership. |
| **Test data** | A reusable input record: text, JSON, CSV, credentials, file or URL. |
| **Traceability** | The ability to follow a requirement to its cases, runs and defects. |
| **Turnaround** | The average time between review creation and decision, shown on the dashboard. |
| **UAT** | User Acceptance Testing; an environment type and a testing phase. |
| **Worker** | See **Playwright worker**. |

## 20.2 Status names

| Status | Model | Meaning |
|---|---|---|
| `draft` | Case, run, report, script, requirement | New, not started |
| `in_review` | Case | Submitted for approval |
| `approved` | Case, review, requirement | Accepted |
| `deprecated` | Case | Retired |
| `queued` | Run | Waiting for a worker |
| `running` | Run | Executing |
| `completed` | Run, report | Finished successfully |
| `failed` | Run, report, script | Finished with failures or errors |
| `cancelled` | Run | Cancelled before completion |
| `not_run` | Result, step execution | Not executed |
| `passed` | Result | Behaves as expected |
| `blocked` | Result | Cannot execute |
| `skipped` | Result | Intentionally not executed |
| `flaky` | Result | Inconsistent |
| `pending` | Review | Awaiting a decision |
| `changes_requested` | Review | Rejected pending correction |
| `escalated` | Review | Raised higher |
| `overridden` | Review | Outcome forced |
| `new` | Bug | Reported |
| `confirmed` | Bug | Accepted as valid |
| `assigned` | Bug | Developer assigned |
| `in_progress` | Bug | Being fixed |
| `fixed` | Bug | Fix recorded |
| `ready_for_retest` | Bug | Awaiting QA verification |
| `verified` | Bug | Fix confirmed |
| `closed` | Bug | Closed |
| `reopened` | Bug | Reopened after a fix |
| `duplicate` | Bug | Same as another bug |
| `wont_fix` | Bug | Accepted but not to be fixed |
| `implemented` | Requirement | Implemented in the product |
| `obsolete` | Requirement | No longer relevant |
| `offline` | Worker | Not sending heartbeats |
| `online` | Worker | Healthy and idle |
| `busy` | Worker | Executing a job |
| `disabled` | Worker | Administratively disabled |

## 20.3 Technical terms

| Term | Definition |
|---|---|
| **ACL** | Access Control List; `ir.model.access.csv` rows granting model-level CRUD to groups. |
| **Client action** | An Odoo action implemented by JavaScript/OWL instead of a view. The dashboard uses `qa_dashboard.dashboard`. |
| **Company rule** | A record rule limiting records to companies enabled for the user. |
| **Cron** | A scheduled action (`ir.cron`) that runs a method periodically. |
| **Filestore** | The Odoo directory storing attachments and binary files outside PostgreSQL. |
| **HMAC-SHA256** | The keyed hash used to sign webhook bodies. |
| **JSON-RPC** | Odoo's JSON remote procedure call protocol, used by the dashboard endpoints. |
| **Many2one / One2many / Many2many** | Odoo relational field types. |
| **Owl** | Odoo's JavaScript component framework, used for the dashboard. |
| **Post-init hook** | A function run after module installation; here, it grants QA Administrator to the default admin. |
| **QWeb** | Odoo's XML templating engine, used for the two PDF reports. |
| **Record rule** | An `ir.rule` domain that restricts which records a group can access. |
| **SSRF** | Server-Side Request Forgery; the module's URL guard blocks requests to private networks. |
| **Stat button** | A smart button on a form showing a count and opening related records. |
| **Statusbar** | The workflow widget at the top of a form showing states and transition buttons. |
| **Transient model** | A temporary model used by wizards (`TransientModel`). |
| **Wizard** | A temporary dialog for a multi-step operation such as import, export or bulk update. |
| **XML ID** | The stable identifier of a record in module data, e.g. `qa_dashboard.group_qa_lead`. |

## 20.4 Abbreviations

| Abbreviation | Meaning |
|---|---|
| **ACL** | Access Control List |
| **API** | Application Programming Interface |
| **CI/CD** | Continuous Integration / Continuous Delivery |
| **CRUD** | Create, Read, Update, Delete |
| **CSV** | Comma-Separated Values |
| **JSON** | JavaScript Object Notation |
| **KPI** | Key Performance Indicator |
| **ORM** | Object-Relational Mapping (Odoo models) |
| **PDF** | Portable Document Format |
| **QA** | Quality Assurance |
| **RPC** | Remote Procedure Call |
| **SMTP** | Simple Mail Transfer Protocol |
| **SSRF** | Server-Side Request Forgery |
| **TSV** | Tab-Separated Values |
| **UAT** | User Acceptance Testing |
| **UI** | User Interface |
| **XLSX** | Microsoft Excel workbook format |

## 20.5 Related chapters

- [Introduction](01-introduction.md)
- [Technical Reference](19-technical-reference.md)
- [FAQ](17-frequently-asked-questions.md)
