# 9. Step-by-Step Workflows

This chapter walks through the complete end-to-end processes. Each workflow lists
the actors, the exact screens, the buttons to press, the expected state changes,
and the exception paths that are enforced by the code.

All diagrams reflect verified source behaviour.

## 9.1 Workflow map

```mermaid
flowchart TD
    A[Create project] --> B[Add websites, environments, modules]
    B --> C[Create suites, tags, requirements]
    C --> D[Write test cases and steps]
    D --> E{Case approved?}
    E -- No --> F[Submit for Review]
    F --> G[QA Lead approves]
    E -- Yes --> H{Execution type}
    G --> H
    H -- Manual --> I[New Test Run -> Start Manual Run]
    H -- Automated --> J[New Test Run -> Queue for Automation]
    I --> K[Set results]
    J --> L[Worker executes and posts results]
    K --> M[Complete Run]
    L --> M
    M --> N{Review required?}
    N -- Yes --> O[Submit for Review]
    O --> P[QA Lead decides]
    N -- No --> Q[Release decision]
    P --> Q
    M --> R[Report defects from failed results]
    R --> S[Bug lifecycle to Closed]
```

## 9.2 First-time setup workflow

**Actors:** QA Administrator, QA Team Lead
**Goal:** a usable workspace with one project, one suite and one approved case.

| Step | Screen | Action | Result |
|---|---|---|---|
| 1 | Settings → Users | Assign QA groups to users | Users can open the application |
| 2 | `QA Dashboard > Projects > New` | Create project, set owner and **QA Lead** | Project exists |
| 3 | Project → **Members** | Add members with roles | Members can see the project |
| 4 | `QA Dashboard > Websites > New` | Add the application and public URL | Website exists |
| 5 | `QA Dashboard > Environments > New` | Add staging/UAT environments | Environments exist |
| 6 | `QA Dashboard > Modules > New` | Add functional modules | Modules exist |
| 7 | `Test Management > Test Tags` | Add `smoke`, `regression` | Tags exist |
| 8 | `Test Management > Test Suites > New` | Create a suite | Suite exists |
| 9 | `Test Management > Test Cases > New` | Write the case and its steps | Case in Draft |
| 10 | Case → **Submit for Review** | Notify the lead | Case in In Review |
| 11 | Case → **Approve** (as lead) | Approve the asset | Case Approved |
| 12 | `Test Execution > New Test Run` | Select the case, save | Run in Draft |
| 13 | Run → **Start Manual Run** | Execute | Run Running, results created |
| 14 | Results → **Pass** | Record the outcome | Result Passed |
| 15 | Run → **Complete Run** | Finalise | Run Completed |

**Exception paths**

- Step 3 skipped → engineers see an empty project list.
- Step 2 without a QA lead → run review submission can fail with *No independent
  reviewer is available. Configure a QA Lead.*
- Step 13 with no case or suite → *Select at least one test case or suite before
  starting.*

## 9.3 Test case authoring and approval workflow

**Actors:** QA Engineer (author), QA Team Lead (approver)

```mermaid
sequenceDiagram
    participant E as QA Engineer
    participant O as Odoo
    participant L as QA Team Lead
    E->>O: Create test case (Draft)
    E->>O: Add steps, test data, requirements
    O-->>O: Version 1 stored
    E->>O: Submit for Review
    O-->>O: state = in_review
    O-->>L: Chatter message
    L->>O: Review content
    L->>O: Approve
    O-->>O: _sync_current_version()
    O-->>O: state = approved
    O-->>E: Chatter message
    E->>O: Edit an approved case
    O-->>O: New version if previous was used
    O-->>O: state = in_review (if Test Case Review enabled)
```

**Detailed steps**

1. `Test Management > Test Cases > New`.
2. Fill **Name**, **Code**, **Project**, **Module**, **Suite**, **Website**,
   **Test type**, **Priority**, **Severity**, **Assigned Engineer**.
3. Fill **Preconditions**, **Expected Result** and **Test Data** text.
4. In **Test Steps**, add one line per action:
   - **Action** — what the tester does.
   - **Input / Test Data** — data used.
   - **Expected Result** — observable outcome.
   - **Selector** — CSS/XPath used by automation.
   - **Automation Action** — Navigate, Click, Fill, Select, Check, Assert Text,
     Assert Visible, Wait, Custom.
   - **Timeout** — seconds.
5. Save. Version 1 is created automatically.
6. Click **Submit for Review** → state becomes **In Review**.
7. A QA Team Lead opens the case and clicks **Approve**.
   - Approval first synchronises the current version, so the approved content is
     exactly the version stored.
8. The case is now **Approved** and can be used for release testing.

**Exception paths**

| Situation | Message / behaviour |
|---|---|
| Engineer clicks Approve | Button hidden; server raises an access error |
| Submit from Deprecated | Button hidden; `action_submit_review` rejects non-draft/in-review |
| Edit an approved case | Returns to In Review when **Test Case Review** is on |
| No changes to content | No new version; version counter unchanged |

## 9.4 Manual test execution workflow

**Actors:** QA Engineer

```mermaid
flowchart TD
    A[New Test Run] --> B[Select project, website, environment]
    B --> C[Add suites and cases]
    C --> D[Save - status Draft]
    D --> E[Start Manual Run]
    E --> F{Results created?}
    F -- No --> G[Error: select a case or suite]
    F -- Yes --> H[status Running]
    H --> I[Open Results]
    I --> J[Set Pass / Fail / Block / Skip / Flaky per result]
    J --> K{All results executed?}
    K -- No --> L[Complete Run blocked]
    K -- Yes --> M[Complete Run]
    M --> N[status Completed or Failed]
    N --> O{Defects found?}
    O -- Yes --> P[Report Bug from failed result]
    O -- No --> Q[Submit for Review]
    P --> Q
```

**Detailed steps**

1. `Test Execution > New Test Run`.
2. Enter a name (optional; a reference is generated).
3. Select **Project**, **Website**, **Environment**.
4. Leave **Run type = Manual** and **Framework = Manual**.
5. In **Test Selection**, add **Suites** and/or **Cases**.
6. Save.
7. Click **Start Manual Run**.
   - Results are created for every active case in the selection.
   - Step executions are created for every step of every case.
   - The run moves to **Running** and `started_at` is set.
8. Click **Results**.
9. For each result: open it, enter **Actual Result** and **Comments**, then click
   **Pass**, **Fail**, **Block**, **Skip** or **Flaky**.
10. Optionally record per-step outcomes in the result's **Steps** tab.
11. Click **Complete Run**.
    - Every result must be executed; otherwise the action is refused.
    - Duration and a summary line are written.
    - Status becomes **Completed** (no failures) or **Failed** (any failure).
    - A `run.completed` webhook event is dispatched.
12. For each failed result, click **Report Bug** to create a prefilled defect.

**Result status reference**

| Status | Meaning | Counts in pass rate denominator |
|---|---|---|
| Not Run | Not executed yet | No |
| Passed | Behaves as expected | Yes |
| Failed | Defect observed | Yes |
| Blocked | Cannot execute (environment, dependency) | No |
| Skipped | Intentionally not executed | No |
| Flaky | Passed/failed inconsistently | Yes |

**Exception paths**

| Situation | Behaviour |
|---|---|
| Complete with Not Run results | *All test results must be executed before completing the run.* |
| Start with empty selection | *Select at least one test case or suite before starting.* |
| Change a result after completion | *This execution is no longer running.* |
| Cancel a finished run | *Finished runs cannot be cancelled.* |

## 9.5 Automated execution workflow

**Actors:** Automation Engineer, worker service

```mermaid
sequenceDiagram
    participant A as Automation Engineer
    participant O as Odoo
    participant W as Playwright Worker
    A->>O: Create worker + Generate New Token
    A->>W: Start worker with QA_WORKER_TOKEN and QA_ODOO_URL
    W->>O: POST /qa/api/worker/register
    O-->>W: worker id + poll interval
    loop Heartbeat
        W->>O: POST /qa/api/worker/heartbeat
    end
    A->>O: Create automated run (framework selected)
    A->>O: Queue for Automation
    O-->>O: status = queued
    W->>O: POST /qa/api/worker/poll
    O-->>W: job payload (cases, steps, environment)
    O-->>O: status = running
    W->>O: POST result per case
    W->>O: POST logs
    W->>O: POST artifacts (checksum + size)
    W->>O: POST final callback
    O-->>O: status = completed or failed
```

**Detailed steps**

1. `Automation > Automation Workers > New`.
2. Enter name, code, supported frameworks and max concurrency.
3. Save, then click **Generate New Token**. Copy it immediately — it is shown
   only once and stored as a SHA-256 hash.
4. On the worker host:
   ```bash
   export QA_ODOO_URL="https://odoo.example.com"
   export QA_WORKER_TOKEN="<token>"
   python -m worker
   ```
5. Confirm the worker state becomes **Online**.
6. `Test Execution > New Test Run`.
7. Set **Run type = Automated** (or Scheduled / CI/CD) and choose a
   **Framework** other than Manual.
8. Select environment, suites and cases.
9. Save and click **Queue for Automation**.
10. The worker claims the job, sets the run to **Running**, executes steps and
    posts results.
11. When the run finishes, results, logs and artifacts are available in Odoo.

**Exception paths**

| Situation | Behaviour |
|---|---|
| Queue a manual run | *Manual runs are started directly; switch the run type to automated.* |
| Queue without framework | *Select an automation framework before queueing.* |
| Queue twice | *This run is already queued or running.* |
| Worker offline > 5 min | Cron marks it **Offline** |
| Duplicate idempotency key | Rejected by the unique constraint |
| Artifact > 100 MB | *Artifact exceeds the 100 MB limit.* |
| Artifact checksum mismatch | *Artifact checksum mismatch.* |
| Worker uploads for another worker's job | *This job is owned by another worker.* |

## 9.6 Execution review workflow

**Actors:** Engineer (submitter), QA Team Lead (reviewer)

```mermaid
stateDiagram-v2
    [*] --> Pending: Submit for Review
    Pending --> Approved: Approve (no blocking comments)
    Pending --> ChangesRequested: Request Changes + note
    Pending --> Escalated: Escalate + note
    Pending --> Overridden: Override Outcome + note + outcome
    Escalated --> Overridden: Override Outcome
    Approved --> [*]
    ChangesRequested --> [*]
    Overridden --> [*]
```

**Detailed steps**

1. Open a **Completed** or **Failed** run.
2. Click **Submit for Review**.
   - The reviewer defaults to the project **QA Lead**.
   - If independent review is enabled and the reviewer triggered the run, the
     module picks another QA Team Lead.
   - A pending review already on the run blocks a second submission.
3. The reviewer opens `QA Reviews > Pending Reviews`.
4. The reviewer inspects the run, results and any comments.
5. Optional: **Add Comment** with **Blocking** ticked for issues that must be
   resolved first.
6. Decide:

| Decision | Requires | Effect |
|---|---|---|
| **Approve** | No blocking comments | Review Approved; history entry; chatter to requester |
| **Request Changes** | Decision note | Review Changes Requested; note posted |
| **Escalate** | Decision note | Review Escalated |
| **Override Outcome** | Decision note + outcome (Passed/Failed) | Review Overridden; run status forced; audit log |

7. Every decision writes a `qa.review.history` row with action, from/to state,
   user and note.

**Exception paths**

| Situation | Behaviour |
|---|---|
| Engineer tries to decide | *Only QA Leads and QA Administrators can decide reviews.* |
| Lead decides someone else's review | *Only the assigned reviewer can decide this review.* (admins exempt) |
| Approve with blocking comment | *Resolve all blocking comments before approving.* |
| Request changes without note | *Describe the requested changes in the decision note.* |
| Override an approved review | *This review has already been decided.* |
| Submit a draft run | *Only finished runs can be submitted for review.* |

## 9.7 Result override workflow

**Actors:** QA Team Lead, QA Administrator

```mermaid
flowchart TD
    A[Result marked Failed] --> B[Lead opens the result]
    B --> C[Enter Override reason]
    C --> D[Click Apply Override]
    D --> E{Reason present?}
    E -- No --> F[Error: override justification required]
    E -- Yes --> G[is_override = True]
    G --> H[original_status preserved]
    H --> I[override_by_id, override_date set]
    I --> J[Audit log 'override']
    J --> K[Run counts recomputed]
```

1. Open the run → **Results** → open the result.
2. Read **Actual Result** and comments.
3. Fill **Override Reason** with a factual justification.
4. Click **Apply Override**.
5. The result keeps the original status in **Original Status**, records the
   overriding user and date, and writes an audit log entry.

**Rules**

- Only QA Leads and QA Administrators can override.
- A reason is mandatory.
- The override is visible in the result form and in reports.

## 9.8 Defect lifecycle workflow

**Actors:** Reporter, Developer, QA verifier

```mermaid
stateDiagram-v2
    [*] --> New: Bug created
    New --> Confirmed: Confirm
    Confirmed --> Assigned: Assign (developer required)
    Assigned --> InProgress: Start Work
    InProgress --> Fixed: Mark Fixed (resolution required)
    Fixed --> ReadyForRetest: Ready for Retest
    ReadyForRetest --> Verified: Verify
    Verified --> Closed: Close
    New --> WontFix: Won't Fix (resolution)
    Confirmed --> WontFix
    Assigned --> WontFix
    InProgress --> WontFix
    WontFix --> Closed: Close
    New --> Duplicate: Mark Duplicate (original required)
    Confirmed --> Duplicate
    Assigned --> Duplicate
    InProgress --> Duplicate
    Duplicate --> Closed: Close
    Fixed --> Reopened: Reopen
    ReadyForRetest --> Reopened
    Verified --> Reopened
    Closed --> Reopened
    Reopened --> Confirmed: Confirm
```

**Detailed steps**

1. Create the bug from `Defect Management > All Bugs > New`, or from a failed
   result with **Report Bug**.
2. Fill title, project, website, environment, module, severity, priority,
   developer, reproduction steps, expected and actual result.
3. Save → status **New**, reference `BUG/YYYY/NNNNN`.
4. **Confirm** → **Confirmed**.
5. Select a developer and click **Assign** → **Assigned**.
6. Developer clicks **Start Work** → **In Progress**.
7. Developer writes a **Resolution** and clicks **Mark Fixed** → **Fixed**.
8. Developer or QA clicks **Ready for Retest** → **Ready for Retest**.
9. QA retests; if fixed, click **Verify** → **Verified**.
10. Click **Close** → **Closed**, `resolved_date` is set.

**Alternative paths**

- **Won't Fix**: requires a resolution; then **Close**.
- **Mark Duplicate**: requires **Duplicate Of**; then **Close**.
- **Reopen**: allowed from Fixed, Ready for Retest, Verified and Closed.
  Reopened bugs go back through **Confirm**.

**Exception paths**

| Situation | Behaviour |
|---|---|
| Assign without developer | *Select a developer before assigning the bug.* |
| Mark Fixed without resolution | *Enter a resolution before marking the bug fixed.* |
| Close from In Progress | Transition refused (not an allowed source state) |
| Duplicate without original | *Select the original bug before marking a duplicate.* |
| Website/module/case from another project | Validation error |

## 9.9 Requirement traceability workflow

**Actors:** QA Team Lead

```mermaid
flowchart LR
    R[Requirement] --> C1[Test case A]
    R --> C2[Test case B]
    R --> S[Test suite]
    C1 --> RUN[Execution result]
    RUN --> BUG[Defect]
    BUG --> R
    R --> COV{Coverage}
    COV -- no cases --> U[Uncovered 0%]
    COV -- cases but none approved/automated --> P[Covered 50%]
    COV -- approved/in-review/automated case --> F[Covered 100%]
    COV -- any case last result failed --> X[Failing 100%]
```

1. `Test Management > Requirements > New`.
2. Enter code, name, project, module, description and acceptance criteria.
3. Set priority, state and owner.
4. Link **Test Cases** and **Test Suites**.
5. Save.
6. The **Coverage** fields compute automatically.
7. Use **Traceable Cases** and **Defects** to inspect the links.

**Rules**

- A single failed last result makes the requirement **Failing**.
- In Review and Automated cases count as covered.
- Cases without approval or automation still give 50% coverage.

## 9.10 Import workflow

**Actors:** QA Engineer

```mermaid
flowchart TD
    A[Test Cases list] --> B[Action > Import Test Cases]
    B --> C[Select project and defaults]
    C --> D[Upload file or paste data]
    D --> E[Step 1: Parse and Preview]
    E --> F{Valid rows?}
    F -- No --> G[Review errors, fix file]
    G --> E
    F -- Yes --> H[Step 2: Import]
    H --> I[Import history: Completed / Partial / Failed]
    I --> J[Download error report if any]
```

1. Open `Test Management > Test Cases`.
2. Open the list **Action** menu and choose **Import Test Cases**.
3. Select the target **Project**.
4. Optionally set **Default Module**, **Default Suite**, **Default Website**,
   **Default Engineer**.
5. Choose the **Mode**:
   - **Create new only** — duplicates are skipped.
   - **Create or update by reference** — matches on code/reference.
   - **Skip duplicates** — existing matches are ignored.
6. Upload a CSV, XLSX or JSON file, or paste data.
7. Click **Step 1: Parse & Preview**. Review total, valid, invalid and duplicate
   counts and the preview table.
8. Adjust **Column mapping (JSON)** if a header was not recognised.
9. Click **Step 2: Import**.
10. Read the import history result and download the error report if needed.

**Required columns:** a name/title column and, for update mode, a code/reference
column. The importer recognises many synonyms (see
[Import and Export Guide](13-import-export-guide.md#133-import-step-by-step)).

**Exception paths**

| Situation | Behaviour |
|---|---|
| No file and no pasted data | *Upload a file or paste spreadsheet data.* |
| XLSX without openpyxl | *openpyxl is required to import XLSX files.* |
| Missing name column | Parse error in the preview |
| Invalid rows | Imported as Partial with an error CSV |

## 9.11 Export workflow

1. `Reports > Export Center`, or Test Cases list → **Action** → export.
2. Choose the **Export level**: Global backup, Project, Website, Module, Suite,
   Test case, Execution run, Bug or Review history.
3. Select the matching scope record.
4. Choose the format: CSV, XLSX, JSON, PDF or ZIP backup.
5. Set the date range and **Include archived** if needed.
6. Click **Export**.
7. The file downloads and an audit log entry records level, format and row count.

## 9.12 Report generation and scheduling workflow

**Actors:** QA Engineer, QA Administrator (SMTP)

```mermaid
flowchart TD
    A[Reports > Report Center > New] --> B[Choose report type and project]
    B --> C[Set date range and format]
    C --> D{Schedule}
    D -- Manual --> E[Generate Report]
    E --> F[Download attachment]
    D -- Daily/Weekly/Monthly --> G[Save]
    G --> H[Hourly cron]
    H --> I{Due?}
    I -- Yes --> J[Generate file]
    J --> K[Email recipients]
    K --> L[Set next run]
```

1. `Reports > Report Center > New`.
2. Choose one of ten report types.
3. Select a project (optional) and the date range.
4. Choose **Export format**: CSV, XLSX, JSON or PDF.
5. Choose **Schedule**: Manual, Daily, Weekly or Monthly.
6. Enter **Recipients** (comma-separated) if the report must be emailed.
7. Save and click **Generate Report** to test it.
8. Click **Download** to inspect the file.
9. For scheduled reports, the hourly cron `QA: Generate scheduled reports`
   builds and emails the file when `next_run` is due, then advances `next_run`.

**Exception paths**

| Situation | Behaviour |
|---|---|
| No recipients on a scheduled report | File is generated but no email is sent |
| Empty date range result | File is generated with zero rows |
| Missing SMTP | Report state becomes Error with the mail error |
| PDF without reportlab | Generation fails with an import error |

## 9.13 Defect escalation from execution to Jira

```mermaid
sequenceDiagram
    participant Q as QA Engineer
    participant O as Odoo
    participant J as Jira
    Q->>O: Report Bug from failed result
    O-->>O: Bug created with run/result links
    Q->>O: Confirm, Assign
    Note over O: QA Lead or Admin only
    Q->>O: Create Jira Issue
    O->>J: POST issue (project key, summary, description)
    J-->>O: Issue key and URL
    O-->>O: Store jira_id and jira_url on the bug
    O-->>O: Integration log entry
```

1. Create the bug from the failed result.
2. A QA Lead or Administrator clicks **Create Jira Issue**.
3. The module requires an active Jira integration for the company and refuses
   bugs that already have a Jira ID.
4. The returned key and URL are stored on the bug; the integration log records
   the request and response.
5. Jira callbacks to `/qa/webhook/jira/<integration_id>` post a chatter message
   and update the Jira URL. They do **not** change the bug status.

## 9.14 Webhook-triggered run workflow

```mermaid
sequenceDiagram
    participant C as CI/CD system
    participant O as Odoo
    C->>O: POST /qa/webhook/<id> with HMAC signature
    O-->>O: Verify signature over raw body
    O-->>O: Event run.trigger / run.requested
    O-->>O: Find or create run
    O-->>O: Queue for automation
    O-->>C: 200 response
```

1. Create an **Incoming** webhook with a secret.
2. Give the CI/CD system the webhook URL and secret.
3. The CI system sends a JSON body with event `run.trigger` or `run.requested`
   and the run parameters.
4. Odoo verifies the HMAC signature over the raw body.
5. The run is created or updated and queued for a worker.
6. Unknown events are recorded in the webhook log without side effects.

## 9.15 Scheduled and CI/CD run workflow

1. Create a run with **Run type = Scheduled** or **CI/CD Triggered**.
2. Select a non-manual framework and the target environment.
3. Queue it, or let a CI/CD system queue it through a webhook.
4. `Test Execution > Scheduled Executions` and `Integrations > CI/CD Runs` list
   these runs.
5. The worker executes them like any automated run.

## 9.16 Common workflow mistakes

| Mistake | Consequence | Fix |
|---|---|---|
| Testing an unapproved case | Review may reject the evidence | Approve cases before release runs |
| Skipping the QA lead | Review submission fails | Set a QA lead on the project |
| Marking everything Passed to finish | Overrides and reviews expose it | Execute honestly; use Blocked when blocked |
| Closing a bug without verifying | Transition refused | Follow Verify → Close |
| Using bulk state change to approve | Bypasses checks; audit trail shows bulk | Use the proper approval button |
| Queueing a manual run | Refused | Switch run type and framework |
| Relying on email templates | Not sent automatically | Post chatter messages; use report emails |

## 9.17 Related chapters

- [Feature Documentation](08-feature-documentation.md)
- [Approval Workflow](11-approval-workflow.md)
- [Reports and Analytics](12-reports-and-analytics.md)
- [Import and Export Guide](13-import-export-guide.md)
- [Troubleshooting](16-troubleshooting.md)
