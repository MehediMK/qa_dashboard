# 8. Feature Documentation

This chapter documents every implemented feature separately. Each feature follows
the same structure so you can compare behaviour quickly:

1. What is this feature?
2. Why is it used?
3. Where can users find it?
4. Who can access it?
5. Required configuration.
6. Step-by-step usage instructions.
7. Available buttons and their purposes.
8. Explanation of important fields.
9. Business rules and validations.
10. Workflow and status transitions.
11. Expected results.
12. Related features.
13. Common mistakes.
14. Troubleshooting.

Features that are only partially implemented are marked **Partially
implemented** in the feature heading and explained honestly.

---

## F1. Dashboard

**Partially documented elsewhere:** the full screen guide is in
[Dashboard Guide](06-dashboard-guide.md). This section records the feature in the
standard structure.

1. **What is this feature?** A custom OWL client action called the **Quality
   Command Centre**. It shows eight KPI cards, an execution trend chart, defect
   severity, project comparison, automation coverage, engineer workload, flaky
   hotspots and recent executions.
2. **Why is it used?** To see release quality at a glance and drill down to the
   records behind each number.
3. **Where can users find it?** `QA Dashboard > Overview` or
   `QA Dashboard > Reports > Executive Dashboard`.
4. **Who can access it?** All QA users. Data is limited by company and record
   rules.
5. **Required configuration.** At least one project is useful; the dashboard
   renders zeros on an empty database. Data comes from real ORM records through
   `/qa/api/dashboard`.
6. **Step-by-step usage instructions.** Open the menu, optionally set filters,
   choose an auto-refresh interval, click a KPI card to drill down, click a
   recent run to open it.
7. **Available buttons and their purposes.** **Refresh**, **Clear**, eight KPI
   cards, **View all** (defects), **Execution history**, recent run rows.
8. **Explanation of important fields.** See
   [Dashboard Guide](06-dashboard-guide.md#64-kpi-cards).
9. **Business rules and validations.** Company scope; record rules; trend query
   capped at 20,000 results; pass rate excludes Not Run, Blocked and Skipped from
   the denominator.
10. **Workflow and status transitions.** The dashboard is read-only; it does not
    change records.
11. **Expected results.** KPIs and charts reflect the selected filters within a
    few seconds.
12. **Related features.** Reports, executions, reviews, defects.
13. **Common mistakes.** Expecting the date filter to include runs without a
    start date; expecting the environment filter to change bug counts; using the
    Flaky card to list flaky results (it opens failed results).
14. **Troubleshooting.** See
    [Troubleshooting](16-troubleshooting.md#162-dashboard-does-not-load).

---

## F2. Projects

1. **What is this feature?** A project is the top-level container for websites,
   environments, modules, suites, cases, runs, bugs and requirements. It also
   defines membership and the QA lead.
2. **Why is it used?** To separate products or programmes, control who can see
   QA data, and roll up quality metrics per project.
3. **Where can users find it?** `QA Dashboard > Projects`.
4. **Who can access it?**
   - Read: all QA users who are members, owner or QA lead (leads/admins see all
     in their companies).
   - Create/edit/delete: QA Team Lead and QA Administrator only. QA Engineers
     have read-only access to projects.
5. **Required configuration.** A company. Recommended: owner, QA lead, members,
   dates and status.
6. **Step-by-step usage instructions.**
   1. Open `Projects` and click **New**.
   2. Enter name and a unique code.
   3. Select the project owner and QA lead.
   4. Set status and health.
   5. Add team(s).
   6. In **Members**, add users with a role and allocation.
   7. Save.
   8. Use the stat buttons to add websites, modules, cases, runs or bugs.
   9. Optionally click **Run Health Checks**.
7. **Available buttons and their purposes.**

   | Button | Purpose |
   |---|---|
   | **Run Health Checks** | Calls the health check on every website in the project |
   | **Websites** stat | Opens websites of this project |
   | **Modules** stat | Opens functional modules |
   | **Test Cases** stat | Opens test cases |
   | **Runs** stat | Opens test runs |
   | **Bugs** stat | Opens open bugs |
   | Statusbar | Changes project status |

8. **Explanation of important fields.**

   | Field | Meaning |
   |---|---|
   | Name | Display name |
   | Code | Unique per company; used in references and reporting |
   | Project Owner | Accountable user; counts as a member |
   | QA Lead | Default reviewer for runs in this project |
   | Teams | QA teams linked to the project |
   | Memberships | Users, role and allocation |
   | Status | Planning, Active, On Hold, Completed, Archived |
   | Health | Healthy, At Risk, Critical (manual indicator) |
   | Start/End date | Planning dates; end cannot precede start |
   | Pass Rate | Computed from finished runs (Completed/Failed) |
   | Last Run Date | Finish date of the latest finished run |

9. **Business rules and validations.**
   - Project code is unique per company.
   - End date cannot be before start date.
   - `member_user_ids` is computed from memberships plus owner and QA lead.
   - Non-lead users only see projects where they are a member, owner or QA lead.
10. **Workflow and status transitions.** Planning → Active → On Hold → Completed,
    with Archived available as a status and the standard Odoo archive flag.
11. **Expected results.** The project appears for its members; counts and pass
    rate update as records are added.
12. **Related features.** Websites, environments, modules, suites, cases, runs,
    bugs, requirements, reports.
13. **Common mistakes.**
    - Forgetting to add members: engineers see an empty project list.
    - No QA lead: run review submission may fail, especially with independent
      review enabled.
    - Using **Health** as if it were computed: it is a manual field; the
      dashboard computes its own comparison from results.
14. **Troubleshooting.** If a user cannot see a project, check company, owner,
    QA lead and memberships. If health checks fail, check the URL guard.

---

## F3. Websites and Applications

1. **What is this feature?** A website (or application) is the system under test:
   a storefront, admin portal, API, mobile web app, etc.
2. **Why is it used?** To group environments, test cases, runs and bugs by the
   application they concern, and to run health checks.
3. **Where can users find it?** `QA Dashboard > Websites`.
4. **Who can access it?** Read: all QA users in member projects. Create/edit/
   delete: QA Team Lead and QA Administrator. Engineers have read-only access.
5. **Required configuration.** A project and a public base URL.
6. **Step-by-step usage instructions.**
   1. Open `Websites > New`.
   2. Enter name, code, project and base URL.
   3. Select the website type.
   4. Save.
   5. Click **Run Health Check** (form button) or use the project's **Run Health
      Checks**.
7. **Available buttons and their purposes.**

   | Button | Purpose |
   |---|---|
   | **Run Health Check** | HTTP GET against the base URL, records status/code/duration |
   | Stat buttons | Open related environments, cases and bugs where available |

8. **Explanation of important fields.**

   | Field | Meaning |
   |---|---|
   | Base URL | Public URL used for health checks and automation |
   | Website type | Web Application, Mobile Web, API, Admin Portal, E-commerce, Other |
   | Health status | Unknown, Healthy, Degraded, Down |
   | Last health check | Timestamp of the last check |
   | Response code | HTTP status code returned |
   | Response duration | Milliseconds |
   | Health error | Error message when the check fails |

9. **Business rules and validations.**
   - Base URL is required.
   - The URL must pass the SSRF guard: HTTP/HTTPS, no credentials, public host.
   - Health check uses a 10-second timeout and does **not** follow redirects.
   - HTTP status below 400 → Healthy; 400 or above → Degraded; exception or
     blocked URL → Down.
10. **Workflow and status transitions.** Health status changes only through
    health checks; there is no manual workflow.
11. **Expected results.** A successful check stores the response code and
    duration and marks the site Healthy.
12. **Related features.** Environments, test cases, runs, bugs, dashboard.
13. **Common mistakes.** Using `localhost` or a private IP; using a URL that
    redirects (redirects are not followed and may show as Degraded); leaving the
    URL empty (the check is skipped).
14. **Troubleshooting.** See
    [Troubleshooting](16-troubleshooting.md#169-health-check-fails).

---

## F4. Environments

1. **What is this feature?** An environment describes where a test runs:
   development, staging, UAT, production or custom, with its own URL and
   execution settings.
2. **Why is it used?** To separate test targets and to store timeout,
   parallelism, retries, headers and variables used by automation.
3. **Where can users find it?** `QA Dashboard > Environments`.
4. **Who can access it?** Read: all QA users in member projects. Create/edit/
   delete: QA Team Lead and QA Administrator.
5. **Required configuration.** A project and a base URL.
6. **Step-by-step usage instructions.**
   1. Open `Environments > New`.
   2. Enter name, code, project and optional website.
   3. Choose the environment type.
   4. Enter the base URL.
   5. Set the default flag if this is the usual target.
   6. Adjust timeout, parallelism, retries, headers JSON and variables JSON.
   7. Save.
   8. Click **Test Connection**.
7. **Available buttons and their purposes.**

   | Button | Purpose |
   |---|---|
   | **Test Connection** | HTTP GET to the base URL and sets status Up/Down |

8. **Explanation of important fields.**

   | Field | Meaning |
   |---|---|
   | Environment type | Development, Staging, UAT, Production, Custom |
   | Base URL | Target URL |
   | Is default | Marks the preferred environment |
   | Verify SSL | Whether SSL certificates should be verified |
   | Execution timeout | Seconds |
   | Parallelism | Number of parallel workers |
   | Retries | Retry count |
   | Headers JSON | Extra HTTP headers |
   | Variables JSON | Environment variables |
   | Status | Unknown, Available, Unavailable |
   | Last check | Timestamp |

9. **Business rules and validations.**
   - The selected website must belong to the same project.
   - Base URL is required.
   - Connection test uses a 10-second timeout and no redirects.
   - Status is Up for HTTP status below 500, Down for 500+ or on error.
   - URLs pass the SSRF guard.
10. **Workflow and status transitions.** Status is read-only and changes through
    **Test Connection**.
11. **Expected results.** The environment records the check time and shows
    Available or Unavailable.
12. **Related features.** Websites, runs, automation, dashboard.
13. **Common mistakes.** Storing secrets in plain headers/variables; using an
    internal URL blocked by the guard; expecting **Verify SSL** to affect Odoo's
    own health check (it does not; the check is a simple GET).
14. **Troubleshooting.** If the test always shows Down, check URL reachability
    and the guard. If automation uses the wrong URL, confirm the run's
    environment.

---

## F5. Functional Modules

1. **What is this feature?** A functional module is a part of the product under
   test, such as Checkout, Catalogue or Account.
2. **Why is it used?** To organise suites, cases and requirements, and to report
   automation coverage per module.
3. **Where can users find it?** `QA Dashboard > Modules`.
4. **Who can access it?** Read: all QA users in member projects. Create/edit/
   delete: QA Team Lead and QA Administrator.
5. **Required configuration.** A project.
6. **Step-by-step usage instructions.**
   1. Open `Modules > New`.
   2. Enter name and code.
   3. Select the project and optional parent module.
   4. Set an owner and sequence.
   5. Save.
   6. Use the stat buttons to open suites, cases or requirements.
7. **Available buttons and their purposes.** Stat buttons for suites, cases and
   requirements (where shown); no workflow buttons.
8. **Explanation of important fields.**

   | Field | Meaning |
   |---|---|
   | Parent module | Builds a hierarchy |
   | Owner | Responsible user |
   | Sequence | Display order |
   | Case count | Computed number of cases |
   | Coverage | Computed coverage percentage |

9. **Business rules and validations.** Parent module must be accessible; module
   must belong to the project selected on the child record.
10. **Workflow and status transitions.** No status field; modules are archived
    with the standard Odoo archive action.
11. **Expected results.** Cases assigned to the module appear in its counts and
    in dashboard automation coverage.
12. **Related features.** Suites, cases, requirements, dashboard.
13. **Common mistakes.** Creating duplicate modules with slightly different
    names; assigning a case to a module from another project (validation error).
14. **Troubleshooting.** If coverage looks wrong, check that cases have the
    module set and an automation status of Automated.

---

## F6. Test Suites

1. **What is this feature?** A suite is a named collection of test cases, usually
   grouped by module and test type.
2. **Why is it used?** To select groups of cases for a run and to organise
   regression, smoke, API or performance testing.
3. **Where can users find it?** `QA Dashboard > Test Management > Test Suites`.
4. **Who can access it?** Read: all QA users. Create/edit/delete: QA Engineer,
   QA Team Lead, Automation Engineer, QA Administrator.
5. **Required configuration.** A project; optional module, engineer and tags.
6. **Step-by-step usage instructions.**
   1. Open `Test Suites > New`.
   2. Enter name and unique code.
   3. Select project, module and assigned engineer.
   4. Choose suite type.
   5. Add tags and requirements.
   6. Save.
   7. Add cases from the **Test Cases** tab or by setting the suite on a case.
   8. Use **New Run** to create a run from the suite.
7. **Available buttons and their purposes.**

   | Button | Purpose |
   |---|---|
   | **New Run** | Creates a run with this suite preselected |
   | **Test Cases** stat | Opens cases in the suite |
   | Case count / Automated count | Read-only indicators |

8. **Explanation of important fields.**

   | Field | Meaning |
   |---|---|
   | Code | Unique per company |
   | Suite type | Functional, Regression, Smoke, Sanity, API, Performance, Security, Accessibility, Mixed |
   | Module | Functional module |
   | Assigned Engineer | Default owner |
   | Tags | Reusable labels |
   | Case count | Number of cases |
   | Automated count | Number of automated cases |

9. **Business rules and validations.** Module must belong to the project. Code is
   required and unique per company.
10. **Workflow and status transitions.** No status workflow; suites are archived
    with the standard archive action.
11. **Expected results.** Selecting the suite in a run adds all its active cases.
12. **Related features.** Cases, runs, requirements, dashboard.
13. **Common mistakes.** Adding a case to a suite from another project (blocked);
    forgetting that a suite includes only active cases when a run is prepared.
14. **Troubleshooting.** If a run does not include the expected cases, check the
    case's **Active** flag and the suite selection.

---

## F7. Test Cases

1. **What is this feature?** The test case is the core asset: a versioned,
   documented check with steps, expected results, data and ownership.
2. **Why is it used?** To make testing repeatable, reviewable and traceable to
   requirements and defects.
3. **Where can users find it?** `QA Dashboard > Test Management > Test Cases`.
4. **Who can access it?** Read: all QA users. Create/edit/delete: QA Engineer,
   Automation Engineer, QA Team Lead, QA Administrator. Approval: QA Team Lead
   and QA Administrator only.
5. **Required configuration.** A project; strongly recommended: module, suite,
   engineer, steps.
6. **Step-by-step usage instructions.**
   1. Open `Test Cases > New`.
   2. Enter name and code.
   3. Select project, module, suite and website.
   4. Choose test type, priority, severity and assigned engineer.
   5. Set automation status and framework.
   6. Fill preconditions, expected result and test data.
   7. In **Test Steps**, add ordered steps with action, input, expected result,
      selector, automation action and timeout.
   8. In **Test Data**, add reusable data records if needed.
   9. In **Requirements**, link requirements.
   10. Save.
   11. Click **Submit for Review** when ready.
   12. A QA Lead clicks **Approve**.
   13. Click **Run Test** to execute it.
7. **Available buttons and their purposes.**

   | Button | Purpose | Who sees it |
   |---|---|---|
   | **Submit for Review** | Moves Draft/In Review to In Review and posts a chatter message | Engineers, leads, admins |
   | **Approve** | Approves the case after syncing the current version | QA Lead, QA Administrator |
   | **Run Test** | Creates a manual run with this case preselected | Users with create rights on runs |
   | **Duplicate** | Copies the case with a new code and version 1 | Engineers and above |
   | **Deprecate** | Marks the case Deprecated | Engineers and above |
   | **Executions** stat | Opens all results for the case | All readers |

8. **Explanation of important fields.**

   | Field | Meaning |
   |---|---|
   | Code | Required; used in imports and references |
   | Test type | Functional, UI, API, Integration, Regression, Smoke, Sanity, Security, Performance, Accessibility, Compatibility, Exploratory |
   | Priority | Low, Medium, High, Critical |
   | Severity | Minor, Major, Critical, Blocker |
   | Automation status | Manual, Automation Ready, Automated, Automation Broken |
   | Automation framework | Playwright, Cypress, Selenium, Postman/Newman, k6, None |
   | Version | Read-only; increments when a locked version changes |
   | Change summary | Stored with the next generated version |
   | Last result | Status of the most recent result |
   | Estimated duration | Minutes |
   | Step count / Execution count | Computed |
   | State | Draft, In Review, Approved, Deprecated |

   **Step fields:** sequence, action, input/test data, expected result, selector,
   automation action (Navigate, Click, Fill, Select, Check, Assert Text, Assert
   Visible, Wait, Custom), timeout (seconds), attachment.

   **Test data fields:** name, code, type, value, description, sensitive flag,
   masked value.

9. **Business rules and validations.**
   - Module, suite and website must belong to the selected project.
   - Approval requires QA Lead or QA Administrator.
   - Only Draft or In Review cases can be submitted for review.
   - Content changes create a new version when the current version has already
     been used in a result; otherwise the current version is updated.
   - If an approved case changes and **Test Case Review** is enabled, the case
     returns to In Review.
   - Duplicate creates a new code with a timestamp suffix and resets the version
     to 1.
   - Deprecated cases can still be opened but should not be used in new runs.
10. **Workflow and status transitions.**

    ```mermaid
    stateDiagram-v2
        [*] --> Draft
        Draft --> InReview: Submit for Review
        InReview --> Approved: Approve (lead/admin)
        InReview --> InReview: Submit again
        Approved --> InReview: Content change (if setting enabled)
        Draft --> Deprecated: Deprecate
        InReview --> Deprecated: Deprecate
        Approved --> Deprecated: Deprecate
        Deprecated --> [*]
    ```

11. **Expected results.** The case is available for runs, its version history is
    recorded, and its last result updates after execution.
12. **Related features.** Suites, steps, test data, requirements, runs, results,
    bugs, import, script generator.
13. **Common mistakes.**
    - Forgetting steps: the run still works, but there is no step-level evidence.
    - Editing an approved case and not re-approving it: with the default setting
      it returns to In Review automatically.
    - Using a code that already exists: test case codes are unique per company
      (`unique (company_id, code)`), so saving a duplicate raises a constraint
      error.
    - Expecting **Run Test** to start immediately: it creates a draft run; you
      must start it.
14. **Troubleshooting.** If **Approve** is missing, check your group. If a new
    version was not created, the current version had not yet been used in a
    result. If a run has no results, check that cases are active.

---

## F8. Test Data

1. **What is this feature?** A reusable data record for a test: text, JSON, CSV,
   credentials, file or URL.
2. **Why is it used?** To keep test inputs consistent and to mask sensitive
   values in lists.
3. **Where can users find it?** `QA Dashboard > Test Management > Test Data`, or
   the **Test Data** tab on a test case.
4. **Who can access it?** Read: all QA users. Create/edit/delete: QA Engineer,
   Automation Engineer, QA Lead, QA Administrator.
5. **Required configuration.** A project; optional case link.
6. **Step-by-step usage instructions.**
   1. Open `Test Data > New`.
   2. Enter a name and optional code.
   3. Select the project and optional case.
   4. Choose the data type.
   5. Enter the value and description.
   6. Tick **Sensitive** for secrets.
   7. Save.
7. **Available buttons and their purposes.** Standard save/discard/archive only.
8. **Explanation of important fields.**

   | Field | Meaning |
   |---|---|
   | Data type | Text, JSON, CSV, Credentials, File, URL |
   | Value | The actual data |
   | Sensitive | Masks the value as `********` in lists and audit logs |
   | Masked value | Computed display value |

9. **Business rules and validations.** Sensitive values are masked in the list
   view; the underlying value remains stored in the database. This is masking,
   not encryption.
10. **Workflow and status transitions.** None.
11. **Expected results.** The data is available for reference during execution
    and script generation.
12. **Related features.** Test cases, steps, script generator.
13. **Common mistakes.** Treating **Sensitive** as encryption; storing production
    secrets in a test database; forgetting that data records are not
    project-membership restricted (see the record-rule caution).
14. **Troubleshooting.** If a value is hidden, clear the sensitive flag or open
    the form (masking applies to lists).

---

## F9. Requirements and Traceability

1. **What is this feature?** A requirement captures what the product must do,
   with acceptance criteria, and links it to test cases, suites and defects.
2. **Why is it used?** To prove that every requirement is covered by tests and to
   see defects affecting a requirement.
3. **Where can users find it?** `QA Dashboard > Test Management > Requirements`.
4. **Who can access it?** Read: all QA users. Create/edit/delete: QA Team Lead and
   QA Administrator. Engineers have read-only access.
5. **Required configuration.** A project; optional module, owner, cases and
   suites.
6. **Step-by-step usage instructions.**
   1. Open `Requirements > New`.
   2. Enter name and a unique code.
   3. Select project and module.
   4. Write the description and acceptance criteria.
   5. Set priority, state and owner.
   6. Link test cases and suites.
   7. Save.
   8. Use **Traceable Cases** and **Defects** to inspect coverage.
7. **Available buttons and their purposes.**

   | Button | Purpose |
   |---|---|
   | **Traceable Cases** | Opens linked test cases |
   | **Defects** | Opens linked bugs |

8. **Explanation of important fields.**

   | Field | Meaning |
   |---|---|
   | Code | Unique per company |
   | Priority | Low, Medium, High, Critical |
   | State | Draft, Approved, Implemented, Verified, Obsolete |
   | Coverage state | Uncovered, Covered, Failing (computed) |
   | Coverage % | 0, 50 or 100 (computed) |
   | Case count / Defect count | Computed |

9. **Business rules and validations.**
   - Module must belong to the project.
   - Code is unique per company.
   - Coverage computation:
     - **Failing** and 100% if any linked case's last result is Failed.
     - **Covered** and 100% if any linked case is Approved, In Review, or
       Automated.
     - **Covered** and 50% if linked cases exist but none meet the above.
     - **Uncovered** and 0% if no cases are linked.
10. **Workflow and status transitions.** Draft → Approved → Implemented →
    Verified, with Obsolete as an end state. These are manual selections; there
    are no transition buttons.
11. **Expected results.** The requirement shows coverage and defects; the
    dashboard and reports can use requirement data.
12. **Related features.** Test cases, suites, bugs, reports (traceability).
13. **Common mistakes.** Linking a case from another project; expecting coverage
    to count only approved cases (In Review and Automated also count as covered);
    leaving requirements unlinked, which shows Uncovered.
14. **Troubleshooting.** If coverage is Failing, check the linked case's **Last
    Result**; a single failed result sets the requirement to Failing.

---

## F10. Tags

1. **What is this feature?** Reusable labels for suites and test cases.
2. **Why is it used?** To filter and group cases by theme (smoke, regression,
   payment) and to support search.
3. **Where can users find it?** `QA Dashboard > Test Management > Test Tags`.
4. **Who can access it?** Read: all QA users. Create/edit/delete: QA Engineer,
   Automation Engineer, QA Lead, QA Administrator.
5. **Required configuration.** Optional project.
6. **Step-by-step usage instructions.**
   1. Open `Test Tags > New`.
   2. Enter the name, optional project and colour.
   3. Save.
   4. Select tags on suites and cases.
7. **Available buttons and their purposes.** Standard save/discard only.
8. **Explanation of important fields.** Name, colour, project, description.
9. **Business rules and validations.** Name is required. Tags can be project-
   specific or global (no project).
10. **Workflow and status transitions.** None.
11. **Expected results.** Tags appear as chips on cases and suites and are
    searchable.
12. **Related features.** Cases, suites, import.
13. **Common mistakes.** Creating near-duplicate tags (`smoke`, `Smoke`,
    `smoke-test`); importing tags with different casing creates separate records.
14. **Troubleshooting.** If a tag is missing on a case, check the project of the
    tag and the case.

---

## F11. Test Runs

1. **What is this feature?** A run is one execution of a set of test cases on a
   project, website and environment. It can be manual, automated, scheduled or
   CI/CD-triggered.
2. **Why is it used?** To capture what was executed, by whom, on which target,
   with which results and evidence.
3. **Where can users find it?** `QA Dashboard > Test Execution > New Test Run`,
   `Execution History`, `Active Executions`, `Scheduled Executions`.
4. **Who can access it?** Read: all QA users. Create/edit/delete: QA Engineer,
   Automation Engineer, QA Lead, QA Administrator.
5. **Required configuration.** A project and at least one case or suite before
   starting.
6. **Step-by-step usage instructions (manual run).**
   1. Open `Test Execution > New Test Run`.
   2. Enter a name (or keep the default and let the reference become the name).
   3. Select project, website and environment.
   4. Keep run type **Manual** and framework **Manual**.
   5. In **Test Selection**, add suites and/or cases.
   6. Save.
   7. Click **Start Manual Run**. Results and step executions are generated.
   8. Open **Results** and set each result to Pass, Fail, Block, Skip or Flaky.
   9. Click **Complete Run** when every result is executed.
   10. Optionally click **Submit for Review**.
7. **Available buttons and their purposes.**

   | Button | Purpose | Visible when |
   |---|---|---|
   | **Start Manual Run** | Prepares results and sets the run Running | Draft or Queued |
   | **Queue for Automation** | Queues a non-manual run for a worker | Not manual, Draft |
   | **Complete Run** | Finalises the run and computes summary | Running or Queued |
   | **Rerun Failed** | Creates a draft copy with failed/blocked cases | Failed count > 0 |
   | **Submit for Review** | Creates a review for a finished run | Completed or Failed |
   | **Cancel** | Cancels an unfinished run | Draft, Queued, Running |
   | **Results** | Opens the result list | Always |
   | **Review** stat | Opens reviews for the run | Always |

8. **Explanation of important fields.**

   | Field | Meaning |
   |---|---|
   | Reference | `RUN/YYYY/NNNNN`, generated automatically |
   | Project / Website / Environment | Execution target |
   | Run type | Manual, Automated, Scheduled, CI/CD Triggered |
   | Framework | Manual, Playwright, Cypress, Selenium, Postman/Newman, k6 |
   | Priority | Low, Medium, High, Critical |
   | Retries | 0–10 |
   | Parallelism | 1–16 |
   | Timeout | 10 s – 24 h |
   | Worker | Assigned automation worker |
   | Triggered by | User who started or queued the run |
   | Branch / Commit / Build | CI metadata |
   | Idempotency key | Prevents duplicate automated requests; unique per company |
   | Started / Finished / Duration | Execution timing |
   | Total / Passed / Failed / Blocked / Skipped / Flaky | Computed counts |
   | Pass rate | `passed ÷ (passed + failed + flaky)` |
   | Progress | Executed results ÷ total results |
   | Review state | Latest review state |

9. **Business rules and validations.**
   - Parallelism 1–16, timeout 10 s–86,400 s, retries 0–10.
   - Idempotency key unique per company.
   - Manual runs cannot be queued; automated runs with framework Manual cannot be
     started manually.
   - A run needs at least one case or suite to start or queue.
   - **Complete Run** requires every result to be executed (no Not Run).
   - Final status is **Failed** if any result failed, otherwise **Completed**.
   - Finished runs cannot be cancelled.
   - A run can have only one pending review at a time.
   - Independent review prevents the submitter from reviewing their own run when
     another lead exists.
10. **Workflow and status transitions.**

    ```mermaid
    stateDiagram-v2
        [*] --> Draft
        Draft --> Running: Start Manual Run
        Draft --> Queued: Queue for Automation
        Queued --> Running: Start / worker claim
        Running --> Completed: Complete (no failures)
        Running --> Failed: Complete (failures)
        Queued --> Cancelled: Cancel
        Running --> Cancelled: Cancel
        Draft --> Cancelled: Cancel
        Completed --> [*]
        Failed --> [*]
        Cancelled --> [*]
    ```

11. **Expected results.** Results exist for every selected case, counts and pass
    rate update live, and the summary is written on completion.
12. **Related features.** Results, reviews, defects, automation, dashboard,
    reports, webhooks.
13. **Common mistakes.**
    - Selecting a suite and cases that overlap: duplicates are avoided by case.
    - Forgetting to set an environment: automation may not know where to run.
    - Clicking **Complete Run** with Not Run results: blocked with an error.
    - Using a manual run for automation: use an automated run type and framework.
    - Reusing an idempotency key: rejected by the unique constraint.
14. **Troubleshooting.** See
    [Troubleshooting](16-troubleshooting.md#163-a-run-will-not-start).

---

## F12. Test Results and Step Execution

1. **What is this feature?** A result is the outcome of one test case in a run.
   Step executions record the outcome of each step.
2. **Why is it used?** To record pass/fail evidence, comments, duration, logs,
   artifacts and defects per case.
3. **Where can users find it?** From a run: **Results** button or the **Results**
   tab; from a case: **Executions** stat button.
4. **Who can access it?** Read: all QA users. Write/create: QA Engineer,
   Automation Engineer, QA Lead, QA Administrator. Override: QA Lead and QA
   Administrator only.
5. **Required configuration.** A running or queued run with prepared results.
6. **Step-by-step usage instructions.**
   1. Open a run and click **Results**.
   2. Open a result.
   3. Review the case, version and steps.
   4. Enter the actual result and comments.
   5. Click **Pass**, **Fail**, **Block**, **Skip** or **Flaky**.
   6. If a result is wrong and you are a lead, enter an override reason and click
      **Apply Override**.
   7. If the result failed, click **Report Bug** to create a linked defect.
   8. Update step statuses in the **Steps** tab if step-level evidence is needed.
7. **Available buttons and their purposes.**

   | Button | Purpose | Who |
   |---|---|---|
   | **Pass** | Sets status Passed | Engineers and above |
   | **Fail** | Sets status Failed | Engineers and above |
   | **Block** | Sets status Blocked | Engineers and above |
   | **Skip** | Sets status Skipped | Engineers and above |
   | **Flaky** | Sets status Flaky | Engineers and above |
   | **Apply Override** | Marks the result as overridden with a reason | QA Lead, QA Administrator |
   | **Report Bug** | Opens a prefilled bug form | Engineers and above |

8. **Explanation of important fields.**

   | Field | Meaning |
   |---|---|
   | Run / Case / Case version | Execution context |
   | Status | Not Run, Passed, Failed, Blocked, Skipped, Flaky |
   | Actual result | What was observed |
   | Comments | Free text |
   | Duration | Seconds |
   | Executed by | User who set the status |
   | Is override / Original status | Audit of an override |
   | Override reason / By / Date | Mandatory justification and audit |
   | Result UID | Unique technical identifier |

   **Step execution fields:** sequence, action, expected result, status, actual
   result, duration, error message, screenshot, log.

9. **Business rules and validations.**
   - A result can only be changed while its run is Running or Queued. Once the
     run is finished, the status buttons raise “This execution is no longer
     running.”
   - Setting a result on a Queued run automatically starts the run.
   - An override requires a non-empty **Override reason** and the QA Lead/Admin
     group.
   - The override keeps the original status and writes an audit log entry.
   - **Report Bug** prefills project, website, environment, module, case, run,
     result, reporter, reproduction steps, expected and actual result.
10. **Workflow and status transitions.**

    ```mermaid
    stateDiagram-v2
        [*] --> NotRun
        NotRun --> Passed
        NotRun --> Failed
        NotRun --> Blocked
        NotRun --> Skipped
        NotRun --> Flaky
        Passed --> Failed: re-execute while running
        Failed --> Passed: re-execute while running
        Passed --> [*]: run completed
        Failed --> [*]: run completed
    ```

11. **Expected results.** Run counts, pass rate and progress update; the case's
    **Last Result** updates; defects can be linked.
12. **Related features.** Runs, reviews, defects, dashboard, reports.
13. **Common mistakes.** Trying to change a result after completion; using
    **Flaky** for a first-time failure (use Failed and rerun); overriding without
    a reason; forgetting that an override changes the status but keeps the
    original for audit.
14. **Troubleshooting.** If buttons do nothing, check the run status. If the
    override button is missing, check your group. If a bug is not linked, create
    it from the result, not from the bug menu.

---

## F13. Execution Reviews

1. **What is this feature?** A review is a formal decision on a finished run:
   approve it, request changes, escalate it or override its outcome.
2. **Why is it used?** To prevent unreviewed quality claims and to keep an
   auditable decision trail.
3. **Where can users find it?** `QA Dashboard > QA Reviews > Pending Reviews`
   (and Approved, Changes Requested, Review History); or **Submit for Review**
   from a run.
4. **Who can access it?** Read: all QA users. Decide: QA Team Lead and QA
   Administrator; the assigned reviewer (admin can decide any review). Engineers
   can create comments but not decide.
5. **Required configuration.** A completed or failed run; a QA lead on the
   project (or another lead for independent review).
6. **Step-by-step usage instructions.**
   1. Open a finished run and click **Submit for Review**.
   2. The module selects the project QA lead (or another lead if independent
      review applies).
   3. The reviewer opens `QA Reviews > Pending Reviews`.
   4. The reviewer reads the run, results and comments.
   5. Optionally click **Add Comment**; tick **Blocking** for issues that must be
      resolved before approval.
   6. Click **Approve**, **Request Changes**, **Escalate** or **Override
      Outcome**.
   7. For changes/escalation, fill the decision note.
   8. For an override, choose the outcome and justify it.
7. **Available buttons and their purposes.**

   | Button | Purpose | Visible when |
   |---|---|---|
   | **Approve** | Approves the review | Pending |
   | **Request Changes** | Sends the run back with a mandatory note | Pending |
   | **Escalate** | Escalates with a mandatory note | Pending |
   | **Override Outcome** | Forces the run to Completed or Failed | Pending or Escalated |
   | **Add Comment** | Adds a review comment (optionally blocking) | Always |
   | **Open Run** | Opens the reviewed run | Always |

8. **Explanation of important fields.**

   | Field | Meaning |
   |---|---|
   | Name | `REV/YYYY/NNNNN` |
   | Run / Project | Reviewed execution |
   | Reviewer | Assigned decision maker |
   | Requested by | Submitter |
   | State | Pending, Approved, Changes Requested, Escalated, Overridden |
   | Decision note | Required for changes, escalation and override |
   | Override outcome | Passed or Failed |
   | Original pass rate / run status | Snapshot at review time |
   | Reviewed at | Decision timestamp |
   | Due date | Optional deadline |
   | Blocking comment count | Blocks approval while > 0 |

9. **Business rules and validations.**
   - Only finished runs can be submitted.
   - A run cannot have two pending reviews.
   - Only the assigned reviewer or an administrator can decide; the user must be
     a QA Lead or QA Administrator.
   - Approval is blocked while blocking comments exist.
   - Request Changes and Escalate require a decision note.
   - Override requires a note and an outcome; it is refused if the review is
     already Approved or Changes Requested.
   - Override sets the run status to Completed (outcome Passed) or Failed
     (outcome Failed) and writes an audit log.
10. **Workflow and status transitions.**

    ```mermaid
    stateDiagram-v2
        [*] --> Pending
        Pending --> Approved: Approve
        Pending --> ChangesRequested: Request Changes
        Pending --> Escalated: Escalate
        Pending --> Overridden: Override Outcome
        Escalated --> Overridden: Override Outcome
        Approved --> [*]
        ChangesRequested --> [*]
        Overridden --> [*]
    ```

11. **Expected results.** The review history records the action, from/to state,
    user and note; the run chatter receives a message; the run's review state
    reflects the latest review.
12. **Related features.** Runs, results, audit log, notifications, dashboard.
13. **Common mistakes.** Submitting without a QA lead; expecting an engineer to
    approve; forgetting the decision note; adding a blocking comment and then
    trying to approve.
14. **Troubleshooting.** See
    [Approval Workflow](11-approval-workflow.md) and
    [Troubleshooting](16-troubleshooting.md#165-review-actions-are-blocked).

---

## F14. Defect Management

1. **What is this feature?** Bugs record defects found during testing or
   reported by users, with a full lifecycle from New to Closed.
2. **Why is it used?** To assign, fix, verify and audit defects, and to link them
   to the exact test case, run and result that exposed them.
3. **Where can users find it?** `QA Dashboard > Defect Management > All Bugs`,
   `My Bugs`, `Critical Bugs`, `Resolved Bugs`. Bugs are also created from a
   failed result with **Report Bug**.
4. **Who can access it?**
   - Read: all QA users in member projects.
   - Create/edit: QA Engineer, Automation Engineer, QA Lead, QA Administrator.
   - Developer: create, read and edit bugs and comments; **no delete**.
   - Delete: QA Engineer, Automation Engineer, QA Lead, QA Administrator.
5. **Required configuration.** A project. Recommended: website, environment,
   module, developer and reproduction steps.
6. **Step-by-step usage instructions.**
   1. Open `Defect Management > All Bugs > New`, or click **Report Bug** on a
      failed result.
   2. Enter a clear title.
   3. Select project, website, environment and module.
   4. Set severity and priority.
   5. Assign a developer.
   6. Enter reproduction steps, expected result and actual result.
   7. Attach screenshots or files.
   8. Save.
   9. Move the bug through the lifecycle using the header buttons.
7. **Available buttons and their purposes.**

   | Button | Purpose | Visible when |
   |---|---|---|
   | **Confirm** | Accepts the bug as valid | New or Reopened |
   | **Assign** | Assigns it to the selected developer | Confirmed or Reopened |
   | **Start Work** | Developer starts work | Assigned |
   | **Mark Fixed** | Records the resolution | In Progress |
   | **Ready for Retest** | Signals that QA can retest | Fixed |
   | **Verify** | QA confirms the fix | Ready for Retest |
   | **Close** | Closes the bug | Verified, Won't Fix or Duplicate |
   | **Reopen** | Reopens a fixed/verified/closed bug | Fixed, Ready for Retest, Verified, Closed |
   | **Won't Fix** | Closes as not to be fixed | Not Closed, Duplicate or Won't Fix |
   | **Mark Duplicate** | Links to the original bug | Not Closed, Duplicate or Won't Fix |
   | **Create Jira Issue** | Creates a Jira issue | QA Lead/Admin and no Jira ID yet |

8. **Explanation of important fields.**

   | Field | Meaning |
   |---|---|
   | Title | Short defect summary |
   | Reference | `BUG/YYYY/NNNNN`, unique per company |
   | Description | Rich text |
   | Project / Website / Environment / Module | Where the defect occurs |
   | Test Case / Test Run / Test Result | Traceability to execution |
   | Severity | Minor, Major, Critical, Blocker |
   | Priority | Low, Medium, High, Critical |
   | Assigned Developer | Fix owner |
   | Reported By | Defaults to the current user |
   | Reproduction Steps | How to reproduce |
   | Expected / Actual Result | Behaviour comparison |
   | Jira ID / URL | External issue link |
   | Resolution | Required before Fixed or Won't Fix |
   | Resolved Date | Set when Verified or Closed |
   | Duplicate Of | Original bug |
   | Related Bugs | Cross-references |
   | Attachments | Evidence |
   | Age (days) | Computed from creation |

9. **Business rules and validations.**
   - Website, module and test case must belong to the selected project.
   - Reference is unique per company.
   - **Assign** requires a developer.
   - **Mark Fixed** requires a resolution.
   - **Won't Fix** requires a resolution/justification.
   - **Mark Duplicate** requires **Duplicate Of**.
   - Status changes are validated against the allowed source states and write an
     audit log plus a chatter message.
   - **Create Jira Issue** requires an active Jira integration for the company and
     refuses bugs that already have a Jira ID.
10. **Workflow and status transitions.**

    ```mermaid
    stateDiagram-v2
        [*] --> New
        New --> Confirmed: Confirm
        Confirmed --> Assigned: Assign (developer required)
        Assigned --> InProgress: Start Work
        InProgress --> Fixed: Mark Fixed (resolution required)
        Fixed --> ReadyForRetest: Ready for Retest
        ReadyForRetest --> Verified: Verify
        Verified --> Closed: Close
        New --> Reopened: Reopen? (no)
        Fixed --> Reopened: Reopen
        ReadyForRetest --> Reopened: Reopen
        Verified --> Reopened: Reopen
        Closed --> Reopened: Reopen
        Reopened --> Confirmed: Confirm
        New --> WontFix: Won't Fix
        Confirmed --> WontFix: Won't Fix
        Assigned --> WontFix: Won't Fix
        InProgress --> WontFix: Won't Fix
        Reopened --> WontFix: Won't Fix
        WontFix --> Closed: Close
        New --> Duplicate: Mark Duplicate
        Confirmed --> Duplicate: Mark Duplicate
        Assigned --> Duplicate: Mark Duplicate
        InProgress --> Duplicate: Mark Duplicate
        Duplicate --> Closed: Close
    ```

11. **Expected results.** The bug appears in the right menu (open, critical,
    resolved), its age and status update, and linked results/cases show the
    defect.
12. **Related features.** Results, cases, requirements, integrations, reports,
    dashboard.
13. **Common mistakes.**
    - Assigning a developer who does not work on the project.
    - Marking Fixed without a resolution.
    - Using **Close** before **Verify** (blocked unless Verified, Won't Fix or
      Duplicate).
    - Creating a bug without linking it to the result, which loses traceability.
14. **Troubleshooting.** See
    [Troubleshooting](16-troubleshooting.md#166-bug-status-buttons-are-missing).

---

## F15. Automation and Worker Management

1. **What is this feature?** A separate Playwright worker executes automated
   runs. Odoo stores worker records, tokens, job queues, results, logs and
   artifacts.
2. **Why is it used?** To run browser tests outside Odoo so a slow or hung browser
   never blocks Odoo, while keeping Odoo as the system of record.
3. **Where can users find it?** `QA Dashboard > Automation > Automation Workers`,
   `Automation Jobs`, and `Configuration > Workers`.
4. **Who can access it?**
   - Read workers: Automation Engineer, QA Team Lead, QA Administrator.
   - Create/edit/delete workers: QA Administrator only.
   - Generate tokens: QA Administrator only.
   - Queue runs: users who can edit runs (Engineer and above).
5. **Required configuration.** A worker record, a token, the worker service
   running with network access to Odoo, and a run with a non-manual type and
   framework.
6. **Step-by-step usage instructions.**
   1. Create a worker with name, code, frameworks and max concurrency.
   2. Click **Generate New Token** and copy the token immediately.
   3. Put the token in the worker environment as `QA_WORKER_TOKEN` and set
      `QA_ODOO_URL`.
   4. Start the worker.
   5. Confirm the worker becomes **Online** (register + heartbeat).
   6. Create an automated run, select cases/suites, choose framework and
      environment.
   7. Click **Queue for Automation**.
   8. Watch the run move to Running, then Completed or Failed.
   9. Inspect Results, Logs and Artifacts.
7. **Available buttons and their purposes.**

   | Button | Purpose |
   |---|---|
   | **Generate New Token** | Issues a new token (shown once) and stores only its SHA-256 hash |
   | **Queue for Automation** (on a run) | Makes the run available to workers |
   | **Start Manual Run** (on a run) | Not used for automated runs |
   | **Cancel** (on a run) | Cancels an unfinished run |

8. **Explanation of important fields.**

   | Worker field | Meaning |
   |---|---|
   | Name / Code | Identification; code unique per company |
   | State | Offline, Online, Busy, Disabled |
   | Last seen | Last heartbeat |
   | Hostname / Version | Reported by the worker |
   | Frameworks | Comma-separated supported frameworks |
   | Max concurrency | Maximum parallel jobs |
   | Active jobs | Current job count |
   | Token hash | Stored hash; the token itself is never stored |

   Run fields relevant to automation: run type, framework, worker, retries,
   parallelism, timeout, idempotency key, branch, commit, build number.

9. **Business rules and validations.**
   - Worker endpoints require the `X-QA-Worker-Token` header (or a token in the
     payload) and reject disabled workers.
   - Tokens are compared using a SHA-256 hash and a constant-time comparison.
   - The stale-worker cron marks Online/Busy workers Offline after 5 minutes
     without a heartbeat.
   - A worker can only upload results/artifacts for jobs it owns.
   - Artifacts are limited to 100 MB and are checksum-verified.
   - Job claiming uses `FOR UPDATE SKIP LOCKED`, so two workers do not claim the
     same job.
   - A manual run cannot be queued.
   - An automated run with framework **Manual** cannot be started by a user.
10. **Workflow and status transitions.**

    ```mermaid
    sequenceDiagram
        participant U as User
        participant O as Odoo
        participant W as Worker
        U->>O: Queue for Automation
        O-->>O: status = queued
        W->>O: POST /qa/api/worker/poll (token)
        O-->>W: job payload
        O-->>O: status = running
        W->>O: POST result / log / artifact
        O-->>O: results updated
        W->>O: final result callback
        O-->>O: status completed or failed
    ```

11. **Expected results.** The worker appears Online, claims queued jobs, writes
    results/logs/artifacts, and the run completes with a pass rate.
12. **Related features.** Runs, results, script generator, webhooks, CI/CD runs,
    reports.
13. **Common mistakes.**
    - Losing the token: it is shown once; generate a new one.
    - Starting the worker with the wrong `QA_ODOO_URL`.
    - Using a private/loopback URL that the worker's SSRF guard blocks.
    - Installing Playwright in the Odoo virtualenv (forbidden by design).
    - Forgetting to set the run framework.
14. **Troubleshooting.** See
    [Troubleshooting](16-troubleshooting.md#168-automation-worker-problems).

---

## F16. Script Generator

1. **What is this feature?** Generates automation code from test cases for
   Playwright, Cypress, Selenium, Postman/Newman or k6.
2. **Why is it used?** To turn documented manual steps into a starting point for
   automation, reducing repetitive coding.
3. **Where can users find it?** `QA Dashboard > Automation > Script Generator`.
4. **Who can access it?**
   - Read: all QA users.
   - Create/edit: QA Engineer, Automation Engineer, QA Lead, QA Administrator.
   - Delete: Automation Engineer, QA Lead, QA Administrator.
5. **Required configuration.** A project; at least one suite or case with steps
   and selectors for meaningful output.
6. **Step-by-step usage instructions.**
   1. Open `Script Generator > New`.
   2. Enter a name.
   3. Choose framework and language.
   4. Select project, optional environment.
   5. Select suites and/or cases.
   6. Save.
   7. Click **Generate**.
   8. Review the code in the **Generated Code** tab.
   9. Click **Download** or **Download ZIP**.
7. **Available buttons and their purposes.**

   | Button | Purpose |
   |---|---|
   | **Generate** | Produces code and sets status Generated |
   | **Download** | Downloads the raw code file |
   | **Download ZIP** | Downloads a ZIP containing the code file |

8. **Explanation of important fields.**

   | Field | Meaning |
   |---|---|
   | Framework | Playwright, Cypress, Selenium, Postman/Newman, k6 |
   | Language | JavaScript, TypeScript, Python, Java, JSON |
   | Project / Environment | Base URL and context |
   | Suites / Cases | Input cases |
   | Code | Generated source (read-only) |
   | Status | Draft, Generated, Error |
   | Error message | Generation failure detail |
   | Notes | Free text |

9. **Business rules and validations.**
   - Project is required.
   - Generation uses the steps, selectors, automation actions and expected
     results of the selected cases.
   - Unsupported framework/language combinations raise an error; the record
     stores the error message.
   - Generated code is a starting point; review it before running it.
10. **Workflow and status transitions.** Draft → Generated, or Draft → Error →
    retry.
11. **Expected results.** A code file is generated and downloadable; the form
    shows the generation timestamp.
12. **Related features.** Test cases, steps, workers, automation.
13. **Common mistakes.** Generating without steps; missing selectors; expecting
    the generator to produce a fully runnable suite for complex applications;
    choosing a language that the selected framework does not support in the
    generator.
14. **Troubleshooting.** If generation fails, read **Error message**, add
    selectors/automation actions to the steps and regenerate.

---

## F17. Integrations (Jira, Slack, GitHub, GitLab)

1. **What is this feature?** Configuration records for external tools, with
   connection tests and logs.
2. **Why is it used?** To link QA defects to Jira, send Slack messages, and
   receive Git provider events.
3. **Where can users find it?** `QA Dashboard > Integrations > Jira / Slack /
   GitHub / GitLab`; all types under `Configuration > Integrations`.
4. **Who can access it?** Read: QA Team Lead and QA Administrator. Create/edit/
   delete: QA Administrator only.
5. **Required configuration.** Base URL, credentials/token, project key or
   channel, and a public network path that passes the SSRF guard.
6. **Step-by-step usage instructions.**
   1. Open the relevant integration menu and click **New**.
   2. Select the type.
   3. Enter name, base URL and credentials.
   4. For Jira: enter username, API token, project key and issue type.
   5. For Slack: enter the webhook URL and channel label.
   6. For GitHub/GitLab: enter the API/repository URL and token.
   7. Save.
   8. Click **Test Connection**.
   9. Check the logs and last status.
7. **Available buttons and their purposes.**

   | Button | Purpose |
   |---|---|
   | **Test Connection** | Calls the provider and records status/log |
   | **Create Jira Issue** (on a bug) | Creates a Jira issue and stores the key/URL |

8. **Explanation of important fields.**

   | Field | Meaning |
   |---|---|
   | Type | Jira, Slack, GitHub, GitLab, Generic Webhook, AI Provider |
   | Base URL | Provider endpoint |
   | Username / API token | Credentials (admin-only fields) |
   | Project key | Jira project or repository path |
   | Channel | Slack channel label |
   | Webhook URL | Slack/webhook endpoint |
   | Secret | Shared secret (admin-only) |
   | Jira issue type | Defaults to Bug |
   | Sync enabled | Flag |
   | Last sync / status / error | Health of the integration |

9. **Business rules and validations.**
   - URLs are validated by the SSRF guard on save and on test.
   - Credentials are hidden from non-admin users.
   - Jira issue creation requires base URL, project key and an active Jira
     integration for the company.
   - GitHub/GitLab callbacks are accepted at
     `/qa/webhook/git/<provider>/<integration_id>` and require a matching
     signature/token.
   - Jira callbacks are accepted at `/qa/webhook/jira/<integration_id>` and post a
     chatter message and update the Jira URL; they do not change the bug status.
10. **Workflow and status transitions.** Integration status moves between
    Unknown, OK and Error based on connection tests.
11. **Expected results.** A successful test stores OK and a log entry; a Jira
    issue created from a bug stores the Jira key and URL on the bug.
12. **Related features.** Bugs, webhooks, notifications, audit log.
13. **Common mistakes.** Using an internal URL; expired tokens; wrong Jira
    project key; expecting Slack messages to be sent automatically (no automatic
    Slack notification path was found in the verified code).
14. **Troubleshooting.** See
    [Troubleshooting](16-troubleshooting.md#1610-integration-test-fails).

---

## F18. Webhooks

1. **What is this feature?** Incoming and outgoing HTTP callbacks with HMAC
   signatures.
2. **Why is it used?** To connect QA with CI/CD and external issue trackers
   without polling.
3. **Where can users find it?** `QA Dashboard > Integrations > Webhooks`.
4. **Who can access it?** Read: QA Team Lead and QA Administrator. Create/edit/
   delete: QA Administrator only.
5. **Required configuration.** Direction, target URL (outgoing), secret, event
   types and active state.
6. **Step-by-step usage instructions (outgoing).**
   1. Create a webhook, direction **Outgoing**.
   2. Enter a public target URL.
   3. Enter a secret.
   4. Set event types (comma-separated) or `*`.
   5. Save and click **Send Test Delivery**.
   6. Check the delivery log.
7. **Available buttons and their purposes.**

   | Button | Purpose |
   |---|---|
   | **Send Test Delivery** | Sends a `webhook.test` event |
   | Delivery count / logs | Shows attempts and responses |

8. **Explanation of important fields.**

   | Field | Meaning |
   |---|---|
   | Direction | Incoming or Outgoing |
   | Event types | Comma-separated, or `*` for all |
   | Target URL | Outgoing destination |
   | Secret | HMAC-SHA256 key (admin-only) |
   | Retry count | Delivery attempts (default 3) |
   | State | Active, Error, Disabled |
   | Last delivery | Last attempt timestamp |

9. **Business rules and validations.**
   - Outgoing target URLs pass the SSRF guard.
   - Outgoing payload is `{"event": "...", "payload": {...}}`, signed with
     HMAC-SHA256 in `X-QA-Signature`.
   - Delivery retries with exponential backoff (capped at 10 seconds).
   - Incoming requests must match the secret via `X-QA-Signature`,
     `X-Hub-Signature-256`, `X-Gitlab-Token` or a `signature` query parameter.
   - Incoming events: `ping`/`webhook.test` → pong; `run.trigger`/
     `run.requested` → queue a run; `bug.updated`/`bug.sync`/`issue.updated` →
     synchronise bug status; `review.decision`/`review.updated` → recorded only;
     unknown events → recorded.
   - Only `run.completed` is dispatched automatically by the current code. The
     default event list also mentions `bug.created` and `review.decided`, but no
     verified dispatch call exists for those events.
   - Outgoing dispatch searches all active outgoing webhooks without a company
     filter. Ensure only intended webhooks are active.
10. **Workflow and status transitions.** Active → Error on failed delivery;
    Active again after a successful delivery.
11. **Expected results.** The receiver gets a signed JSON body; the log records
    the response code and duration.
12. **Related features.** Runs, bugs, reviews, integrations, CI/CD.
13. **Common mistakes.** Not verifying the signature on the receiver; using an
    internal URL; expecting `bug.created` to be sent automatically; forgetting
    that incoming `run.trigger` requires a non-manual run type/framework.
14. **Troubleshooting.** See
    [Troubleshooting](16-troubleshooting.md#1611-webhook-delivery-fails).

---

## F19. AI Provider Configuration

**Partially implemented.**

1. **What is this feature?** A configuration record for an external AI provider:
   provider type, endpoint, API key, model and a confidential-data flag.
2. **Why is it used?** To prepare optional AI assistance without making it
   mandatory.
3. **Where can users find it?** `QA Dashboard > Integrations > AI Providers`.
4. **Who can access it?** QA Administrator only.
5. **Required configuration.** Endpoint, API key and model.
6. **Step-by-step usage instructions.**
   1. Open `AI Providers > New`.
   2. Choose provider (OpenAI, Azure OpenAI, Anthropic, Custom).
   3. Enter endpoint and API key.
   4. Enter the model name.
   5. Save.
   6. Click **Test Connection**.
7. **Available buttons and their purposes.**

   | Button | Purpose |
   |---|---|
   | **Test Connection** | Sends a minimal request to the provider |

8. **Explanation of important fields.**

   | Field | Meaning |
   |---|---|
   | Provider | OpenAI, Azure OpenAI, Anthropic, Custom |
   | Endpoint | Defaults to the OpenAI chat completions URL |
   | API key | Admin-only |
   | Model | Defaults to `gpt-4o-mini` |
   | Allow confidential | Intended to allow confidential data |
   | Last status / error | Connection result |

9. **Business rules and validations.**
   - API key is required for the test.
   - The endpoint passes the SSRF guard.
   - No verified code path uses the AI provider to generate test cases, review
     results or modify records.
   - The **Enable AI Features** setting does not gate any verified operation.
10. **Workflow and status transitions.** Unknown → OK or Error after a test.
11. **Expected results.** A successful test sets status OK; a failure stores the
    error text.
12. **Related features.** Settings, integrations.
13. **Common mistakes.** Assuming AI features are active because a provider is
    configured; sending confidential data without approval; using an internal
    endpoint.
14. **Troubleshooting.** If the test fails, check the API key, endpoint, model
    name and outbound network access.

---

## F20. Teams and Memberships

1. **What is this feature?** Teams group QA users; memberships link users to
   projects with a role and allocation.
2. **Why is it used?** To organise the QA function and control project
   visibility.
3. **Where can users find it?** `QA Dashboard > Team Management`; memberships are
   edited on the project's **Members** tab.
4. **Who can access it?** Read: all QA users. Create/edit/delete teams and
   memberships: QA Team Lead and QA Administrator.
5. **Required configuration.** Users; a project for memberships.
6. **Step-by-step usage instructions.**
   1. Open `Team Management > New`.
   2. Enter name, code, lead and members.
   3. Link projects.
   4. Save.
   5. On a project, add **Memberships** with user, role and allocation.
7. **Available buttons and their purposes.** Standard save/discard/archive.
8. **Explanation of important fields.**

   | Field | Meaning |
   |---|---|
   | Team lead | Responsible user |
   | Members | Users in the team |
   | Projects | Linked projects |
   | Membership role | Role on the project |
   | Allocation | Percentage of time |

9. **Business rules and validations.**
   - Team code is optional; name is required.
   - Membership user is required.
   - Membership contributes to `member_user_ids`, which drives record rules.
10. **Workflow and status transitions.** None; teams and memberships are
    archived with the standard archive action.
11. **Expected results.** Members see the project and its records.
12. **Related features.** Projects, roles and permissions.
13. **Common mistakes.** Adding a user to a team but not to the project
    memberships: team membership alone does not grant project visibility.
14. **Troubleshooting.** If a user still cannot see a project, add a project
    membership or set them as owner/QA lead.

---

## F21. Audit Log

1. **What is this feature?** An append-only log of critical QA operations.
2. **Why is it used?** To prove who changed or approved what, and to investigate
   disputes.
3. **Where can users find it?** `QA Dashboard > Audit Logs` (lead/admin only).
4. **Who can access it?** QA Team Lead and QA Administrator, read-only.
5. **Required configuration.** None; logging is automatic for audited models and
   explicit actions.
6. **Step-by-step usage instructions.**
   1. Open `Audit Logs`.
   2. Search by model, record name, user or operation.
   3. Open a log entry to read old/new values and the context note.
7. **Available buttons and their purposes.** Read-only list and form; no create/
   edit/delete buttons.
8. **Explanation of important fields.**

   | Field | Meaning |
   |---|---|
   | User | Who performed the action |
   | Model / Record | Target record |
   | Operation | Create, Update, Delete, Override, Status Change, Import, Export, Login |
   | Old / New values | JSON snapshots (sensitive fields excluded) |
   | Context note | Reason or context |
   | IP address | Optional |
   | Company | Company scope |

9. **Business rules and validations.**
   - Users cannot create, edit or delete audit entries through the interface.
   - The audit mixin logs stored, non-computed, non-related fields; fields whose
     names contain password/token/secret/api_key/private_key/access_key are
     excluded; binary values are stored as `<binary>`.
   - Audit writes never block a business transaction: failures are logged and
     ignored.
10. **Workflow and status transitions.** None.
11. **Expected results.** Critical actions appear with a timestamp and user.
12. **Related features.** Approvals, overrides, imports, exports, bug status
    changes.
13. **Common mistakes.** Expecting every field change to be logged (only audited
    models and whitelisted fields are); expecting audit entries to be editable.
14. **Troubleshooting.** If an action is missing, check whether the model inherits
    the audit mixin or writes an explicit audit entry.

---

## F22. Reports and Scheduled Reports

1. **What is this feature?** The Report Center generates quality reports in CSV,
   XLSX, JSON or PDF, manually or on a schedule. Two QWeb PDF reports are also
   available from the Print menu.
2. **Why is it used?** To share quality status with managers, customers or
   auditors and to keep a historical record.
3. **Where can users find it?** `QA Dashboard > Reports` (Project, Module,
   Execution, Defect, Review, Report Center, Export Center).
4. **Who can access it?** Read: all QA users. Create/edit: QA Engineer and above.
   Delete: QA Lead and QA Administrator.
5. **Required configuration.** A report type, optional project and date range;
   SMTP for email delivery.
6. **Step-by-step usage instructions.**
   1. Open `Reports > Report Center > New`.
   2. Enter a name.
   3. Choose the report type.
   4. Select a project (optional).
   5. Set the date range.
   6. Choose the format.
   7. Choose a schedule (Manual, Daily, Weekly, Monthly).
   8. Add recipients if needed.
   9. Save and click **Generate Report**.
   10. Click **Download**.
7. **Available buttons and their purposes.**

   | Button | Purpose |
   |---|---|
   | **Generate Report** | Builds the file and stores it as an attachment |
   | **Download** | Downloads the generated file |
   | **Print → QA Test Execution Report** | QWeb PDF for a run |
   | **Print → QA Defect Report** | QWeb PDF for a bug |

8. **Explanation of important fields.**

   | Field | Meaning |
   |---|---|
   | Report type | Executive, Project, Execution, Coverage, Defect, Regression, Review, Automation, Team, Traceability |
   | Project | Optional scope |
   | Date from/to | Creation-date range |
   | Export format | CSV, XLSX, JSON, PDF |
   | Schedule | Manual, Daily, Weekly, Monthly |
   | Recipients | Comma-separated emails |
   | State | Draft, Generated, Error |
   | Last generated / Next run | Timing |
   | Attachment | Generated file |
   | Row count | Number of exported rows |

9. **Business rules and validations.**
   - Project is optional; when set, data is limited to that project.
   - Date range filters on `create_date`.
   - The hourly cron generates due scheduled reports.
   - After generation, the next run is set to +1 day, +7 days or +30 days.
   - Recipients receive a plain email with the file attached.
   - Failures store the error message and set state Error.
10. **Workflow and status transitions.** Draft → Generated, or Draft → Error.
11. **Expected results.** A downloadable attachment exists and, if configured,
    recipients receive an email.
12. **Related features.** Dashboard, exports, audit log, notifications.
13. **Common mistakes.** Leaving recipients empty and expecting an email; using a
    date range that excludes the data; expecting the Module Reports menu to filter
    by module (it uses the project report action).
14. **Troubleshooting.** See
    [Reports and Analytics](12-reports-and-analytics.md#1210-troubleshooting-reports).

---

## F23. Import, Export and Bulk Operations

1. **What is this feature?**
   - **Import** test cases from CSV, TSV, XLSX, JSON or pasted data.
   - **Export** QA data at nine levels and in five formats (including ZIP).
   - **Bulk operation** to archive, activate, assign, prioritise or change state
     for selected records.
2. **Why is it used?** To migrate from spreadsheets, share data, back up QA
   content and update many records at once.
3. **Where can users find it?**
   - Import: Test Cases list → **Action** menu → **Import Test Cases**.
   - Export: `Reports > Export Center`, or Test Cases list → **Action** menu.
   - Bulk: Test Cases list → **Action** menu → **Bulk Operation**.
4. **Who can access it?** QA Engineer, Automation Engineer, QA Lead, QA
   Administrator. Viewers and Developers have no wizard access.
5. **Required configuration.** A target project for import; a project/filters for
   export.
6. **Step-by-step usage instructions.** See
   [Import and Export Guide](13-import-export-guide.md).
7. **Available buttons and their purposes.**

   | Button | Purpose |
   |---|---|
   | **Step 1: Parse & Preview** | Parses the file and builds a preview |
   | **Step 2: Import** | Creates/updates cases |
   | **Download CSV Template** | Downloads a template with example data |
   | **Export** | Generates and downloads the export |
   | **Apply** (bulk) | Applies the selected bulk operation |

8. **Explanation of important fields.** Import: project, default module/suite/
   website/engineer, mode, file, paste data, format, mapping JSON, preview
   counts. Export: level, project, website, module, suite, case, run, bug,
   review, format, dates, include archived, filename. Bulk: model, operation,
   engineer/developer, priority, case/bug state, record IDs.
9. **Business rules and validations.**
   - Import requires a name/title column and a target project.
   - Import modes: create only, create or update by reference, skip duplicates.
   - Imported steps use `action | input | expected | selector` per line.
   - Errors are collected in a CSV attachment; the history state is Completed,
     Partial or Failed.
   - Export date filters use `create_date`.
   - Bulk state changes bypass the normal approval/transition checks (verified
     caveat).
10. **Workflow and status transitions.** Import: Upload → Preview → Imported.
    Export: immediate download + audit log. Bulk: immediate update +
    notification + audit log.
11. **Expected results.** Cases are created/updated with steps and tags; export
    files download; bulk changes are applied and logged.
12. **Related features.** Test cases, reports, audit log.
13. **Common mistakes.** Missing name column; duplicate codes; wrong mapping;
    importing XLSX without `openpyxl`; using bulk state changes without
    authorisation.
14. **Troubleshooting.** See
    [Import and Export Guide](13-import-export-guide.md#134-import-troubleshooting)
    and [Troubleshooting](16-troubleshooting.md#1612-import-and-export-problems).

---

## F24. Configuration (Settings)

1. **What is this feature?** The QA Settings form stores workflow, execution,
   storage, AI and public URL parameters.
2. **Why is it used?** To control review-on-change, independent review, worker
   polling and other operational behaviour.
3. **Where can users find it?** `QA Dashboard > Configuration > Settings` or
   `Automation > Framework Configuration`.
4. **Who can access it?** QA Administrator only.
5. **Required configuration.** None to open; values have defaults.
6. **Step-by-step usage instructions.** Open the form, change values, click
   **Save**. See [Initial Configuration](04-initial-configuration.md).
7. **Available buttons and their purposes.** Standard **Save** and **Discard**.
8. **Explanation of important fields.** See the settings reference in
   [Initial Configuration](04-initial-configuration.md#42-settings-reference).
9. **Business rules and validations.** Only the two review settings and the
   worker poll interval have verified runtime effects. The others are stored but
   not consumed (see the status column).
10. **Workflow and status transitions.** None.
11. **Expected results.** Implemented settings change behaviour immediately after
    save; partially implemented settings only change the stored parameter.
12. **Related features.** Approvals, automation, dashboard.
13. **Common mistakes.** Assuming every checkbox changes behaviour; see the
    verified status table.
14. **Troubleshooting.** If a setting seems ignored, check the status column and
    [Troubleshooting](16-troubleshooting.md#1614-settings-have-no-effect).

---

## 8.25 Screenshot references

Screenshots are placeholders because no running instance was available. The full
list with exact capture instructions is in the
[Screenshot Checklist](screenshots/README.md).

| Feature | Placeholder files |
|---|---|
| F2 Projects | `screenshots/08-01-project-form.png` |
| F3 Websites | `screenshots/08-02-website-form.png` |
| F4 Environments | `screenshots/08-03-environment-form.png` |
| F5 Modules | `screenshots/08-04-module-form.png` |
| F6 Suites | `screenshots/08-06-suite-form.png` |
| F7 Test cases | `screenshots/08-07-case-form-draft.png`, `08-08-case-form-approved.png`, `08-09-case-steps.png`, `08-10-case-versions.png` |
| F8 Test data | `screenshots/08-11-test-data.png` |
| F9 Requirements | `screenshots/08-12-requirement-form.png` |
| F10 Tags | `screenshots/08-13-tags.png` |
| F11 Runs | `screenshots/08-14-run-form-manual.png`, `08-15-run-form-running.png`, `08-19-run-completed.png` |
| F12 Results | `screenshots/08-16-results-list.png`, `08-17-result-form.png`, `08-18-result-override.png` |
| F13 Reviews | `screenshots/08-20-review-form-pending.png`, `08-21-review-comment.png`, `08-22-review-approved.png`, `08-23-review-history.png` |
| F14 Defects | `screenshots/08-24-bug-form-new.png`, `08-25-bug-lifecycle.png`, `08-26-bug-list.png` |
| F15 Automation | `screenshots/08-27-worker-form.png`, `08-28-worker-token.png` |
| F16 Script generator | `screenshots/08-29-script-generator.png`, `08-30-script-list.png` |
| F17 Integrations | `screenshots/08-31-jira-integration.png` |
| F18 Webhooks | `screenshots/08-32-webhook-form.png`, `08-33-webhook-logs.png` |
| F19 AI providers | `screenshots/08-34-ai-config.png` |
| F20 Teams | `screenshots/08-05-team-form.png` |
| F21 Audit log | `screenshots/15-03-audit-log.png` |
| F22 Reports | `screenshots/12-01-report-center.png`, `12-02-report-form.png`, `12-03-execution-pdf.png`, `12-04-defect-pdf.png` |
| F23 Import/export/bulk | `screenshots/13-01-import-upload.png`, `13-02-import-preview.png`, `13-03-import-history.png`, `13-04-export-wizard.png`, `13-05-bulk-operation.png` |
| F24 Settings | `screenshots/04-01-settings.png` |

To replace a placeholder, follow the instructions in the
[Screenshot Checklist](screenshots/README.md#how-to-replace-a-placeholder).
