# 12. Reports and Analytics

QA Dashboard provides three reporting layers:

1. **The live dashboard** — interactive KPIs and charts.
2. **The Report Center** — ten report types in CSV, XLSX, JSON or PDF, manual or
   scheduled.
3. **QWeb PDF reports** — printable execution and defect documents from the
   Print menu.

It also provides an **Export Center** for raw data exports and ZIP backups
(covered in [Import and Export Guide](13-import-export-guide.md)).

## 12.1 Choosing the right tool

| Need | Use |
|---|---|
| Daily quality status | Dashboard |
| Release readiness snapshot | Dashboard + Executive report |
| Management presentation | Executive or Project report (PDF) |
| Audit evidence for one execution | Print → QA Test Execution Report |
| Audit evidence for one defect | Print → QA Defect Report |
| Raw data analysis in a spreadsheet | Export Center (XLSX/CSV) |
| Recurring status email | Report Center with a schedule |
| Historical archive | Report Center or Export Center with a date range |

## 12.2 Report Center

### Opening it

`QA Dashboard > Reports > Report Center`

> **Screenshot placeholder — `screenshots/12-01-report-center.png`**
> Open `Reports > Report Center` with several reports in different states.
> Capture the list showing name, type, project, format, schedule, state, row
> count and next run. Caption: “Report Center with manual and scheduled reports.”

> **Screenshot placeholder — `screenshots/12-02-report-form.png`**
> Open a report in state **Generated**. Capture the header buttons, the report
> type, date range, format, schedule, recipients and the attachment. Caption:
> “Generated report with download and schedule.”

### Creating a report

1. Click **New**.
2. Enter a **Name**.
3. Select a **Report Type** (see 12.3).
4. Optionally select a **Project**. Leave empty for all projects in the company.
5. Set **Date From** and **Date To**.
6. Choose **Export Format**: CSV, XLSX, JSON or PDF.
7. Choose **Schedule**: Manual, Daily, Weekly or Monthly.
8. Enter **Recipients** (comma-separated emails) if the report must be emailed.
9. Save.
10. Click **Generate Report**.

### Result

- The file is stored as an attachment on the report.
- **State** becomes **Generated** (or **Error**).
- **Last Generated** and **Row Count** are filled.
- **Next Run** is set for scheduled reports.
- If recipients exist, an email with the file attached is sent.

### Buttons

| Button | Purpose | Visible when |
|---|---|---|
| **Generate Report** | Builds the file and stores it | Always |
| **Download** | Downloads the attachment | State = Generated |

### Fields

| Field | Meaning |
|---|---|
| Name | Report title, also used in the file name |
| Report Type | One of the ten types below |
| Project | Optional scope |
| Date From / Date To | Filters results by run start date; other sections by creation date |
| Export Format | csv, xlsx, json, pdf |
| Schedule | Manual, Daily, Weekly, Monthly |
| Recipients | Comma-separated email addresses |
| State | Draft, Generated, Error |
| Error Message | Reason for a failed generation |
| Last Generated | Timestamp |
| Next Run | Next scheduled generation |
| Attachment | Generated file |
| Row Count | Number of data rows in the report |

## 12.3 The ten report types

Each report produces a title, generation timestamp, filter summary, KPI list and
one or more data sections.

### 1. QA Executive Summary (`executive`)

**Purpose:** one-page quality overview for management.

**KPIs:** Projects, Test cases, Automated cases, Executions, Pass rate, Open
bugs, Critical bugs, Pending reviews.

**Section — Project Quality:**

| Column | Content |
|---|---|
| Project | Project name |
| Reference | Project code |
| Test Cases | Number of cases |
| Runs | Number of runs |
| Bugs | Number of bugs |
| Pass Rate (%) | Passed ÷ executed results |

### 2. Project Quality Report (`project`)

**Purpose:** status of every project.

**KPI:** number of projects.

**Section — Projects:** Project, Reference, Status, Health, Owner, QA Lead,
Websites, Modules, Cases, Runs, Bugs, Pass Rate.

### 3. Test Execution Report (`execution`)

**Purpose:** execution history without drafts.

**Section — Executions:** Reference, Name, Project, Type, Framework, Status,
pass/fail counts, Pass Rate, Started, Finished.

### 4. Test Case Coverage Report (`coverage`)

**Purpose:** the test asset inventory with ownership and automation state.

**Section — Test Case Coverage:** Reference, Name, Project, Module, Suite, Type,
Priority, State, Automation Status, Engineer, Version, Step count.

### 5. Defect Summary (`defect`)

**Purpose:** defect inventory and ageing.

**Section — Defects:** Reference, Title, Project, Module, Severity, Priority,
Status, Developer, Reporter, Age, Created.

### 6. Regression Report (`regression`)

**Purpose:** results for a date range, focused on failures.

**Section — Regressions:** Run, Case, Title, Project, Status, Actual Result,
Executed By, Executed At.

### 7. QA Review Report (`review`)

**Purpose:** review decisions and turnaround.

**Section — Reviews:** Review, Run, Project, Reviewer, Requested By, State,
Original Pass Rate, Reviewed At, Decision Note.

### 8. Automation Coverage Report (`automation`)

**Purpose:** which cases are automated and with which framework.

**Section — Automation Coverage:** Reference, Name, Project, Automation Status,
Framework, Module, Engineer, Last Result.

### 9. Team Performance Report (`team`)

**Purpose:** workload distribution.

**Section — Team Workload:** User, Assigned Cases, Runs Triggered, Assigned
Bugs, Reviews.

### 10. Requirement Traceability Report (`traceability`)

**Purpose:** requirement coverage and defects.

**Section — Requirement Traceability:** Reference, Requirement, Project, Module,
State, Test Cases, Defects, Coverage State, Coverage %.

## 12.4 Scheduled reports

### How scheduling works

- **Manual** — generated only when a user clicks **Generate Report**.
- **Daily** — next run = now + 1 day.
- **Weekly** — next run = now + 7 days.
- **Monthly** — next run = now + 30 days.

The cron **QA: Generate scheduled reports** runs **hourly** and generates every
active report whose `next_run` is empty or due.

### Setting up a scheduled report

1. Create the report and choose a schedule.
2. Enter recipients.
3. Save and click **Generate Report** once to validate the output.
4. Confirm that **Next Run** is populated.
5. Verify that Odoo's outgoing mail server is configured in
   **Settings → Technical → Outgoing Mail Servers**.
6. Wait for the hourly cron, or run it manually in developer mode.

### Email behaviour

- The email subject is `QA Report: <name>`.
- The body is a short message in HTML.
- The generated file is attached.
- No recipients → no email, but the file is still generated.
- A mail failure is not retried by the module; the report remains Generated and
  the mail error appears in Odoo's mail logs.

### Operational notes

- `next_run` advances only after a successful generation.
- A report that fails generation stores **Error** and the exception text; the
  cron logs the failure and continues with other reports.
- Scheduled reports run as the Odoo cron user, so company and record rules apply
  to the report's company. Reports are created with a `company_id`; create one
  report per company in multi-company setups.

## 12.5 QWeb PDF reports

Two PDF reports are bound to the Print menu:

| Report | Model | Menu |
|---|---|---|
| QA Test Execution Report | `qa.test.run` | Print → QA Test Execution Report |
| QA Defect Report | `qa.bug` | Print → QA Defect Report |

They require `wkhtmltopdf` to be installed on the Odoo host. The file name uses
the record reference:

- `QA Execution - RUN/2026/00001`
- `QA Defect - BUG/2026/00001`

These reports are generated by Odoo's QWeb engine, independently of the Report
Center.

## 12.6 Dashboard as an analytics tool

The dashboard is the fastest way to read quality. Full detail is in
[Dashboard Guide](06-dashboard-guide.md). Summary of the analytics it provides:

| Widget | Analytical question answered |
|---|---|
| KPI cards | How many projects, cases, executions, defects and reviews are there right now? |
| Pass rate / failure rate | Is quality improving or degrading? |
| Execution trend | How did results evolve day by day? |
| Defects by severity | How serious is the open defect load? |
| Project comparison | Which project is healthiest? |
| Automation coverage | How much of the suite is automated, by module? |
| Engineer workload | Who owns the most test cases? |
| Flaky hotspots | Which tests are unstable? |
| Recent executions | What ran most recently and how did it go? |

### Interpreting the numbers honestly

| Signal | What it means | What it does not mean |
|---|---|---|
| High pass rate | Most executed results passed | That coverage is complete or the product is defect-free |
| Low pass rate | Many failures in the selected scope | That the release must be blocked (use severity and review) |
| Many blocked results | Environment or dependency problems | That tests are wrong |
| Many flaky results | Unstable tests | That the product is unstable |
| High open bug count | Many unresolved defects | That all are critical (check severity) |
| Zero pending reviews | No review outstanding | That reviews were performed (check approved reviews) |
| High automation coverage | Many cases are automated | That automation is executed regularly |

## 12.7 Export Center

The Export Center produces raw data files.

1. `Reports > Export Center`.
2. Choose the **Export Level**: Global backup, Project, Website, Module, Suite,
   Test case, Execution run, Bug or Review history.
3. Select the scope record.
4. Choose the format: CSV, XLSX, JSON, PDF or ZIP backup.
5. Set the date range and **Include archived**.
6. Click **Export**.
7. The file downloads and an audit entry records the level, format and count.

ZIP backup bundles several files. See
[Import and Export Guide](13-import-export-guide.md) for the field lists per
level.

## 12.8 Report performance

| Factor | Impact | Mitigation |
|---|---|---|
| Large date range | More records, longer generation | Use the narrowest range that answers the question |
| All projects | Cross-project scans | Select a project for operational reports |
| PDF format | Slower than CSV/XLSX | Use CSV/XLSX for large data sets |
| Scheduled daily reports | Repeated load | Schedule weekly unless daily is required |
| Many sections | Multiple ORM searches per report | Keep reports focused |

Reports run synchronously in the Odoo worker. A very large export can hit the
HTTP timeout of the reverse proxy. For very large data sets, use the Export
Center with a narrower scope.

## 12.9 Report security

- Reports are company-scoped.
- Project-scoped records obey project membership rules for non-leads.
- The Report Center menu is visible to all QA users; creating and editing
  reports requires QA Engineer or above; deleting requires QA Lead or
  Administrator.
- Generated attachments inherit the access rules of the report record.

## 12.10 Troubleshooting reports

| Symptom | Likely cause | Solution |
|---|---|---|
| *Unable to generate report: ...* | Exception in data generation | Read the error text; check the project and date range |
| PDF generation fails | `reportlab` missing | Install `reportlab` in the Odoo virtualenv |
| XLSX generation fails | `openpyxl` missing | Install `openpyxl` |
| Scheduled report never runs | Cron disabled or `next_run` in the future | Check **Scheduled Actions**; run the cron manually |
| Email not received | No recipients, no SMTP, spam filter | Check recipients and outgoing mail server |
| Empty report | Date range excludes the data | Widen the range or clear the project filter |
| Module Reports menu shows project reports | The menu uses the project report action | Use the Coverage report type for module analysis |
| Report is slow | Wide range and many records | Narrow the range or use CSV |

## 12.11 Related chapters

- [Dashboard Guide](06-dashboard-guide.md)
- [Feature F22 — Reports](08-feature-documentation.md#f22-reports-and-scheduled-reports)
- [Import and Export Guide](13-import-export-guide.md)
- [Administrator Guide](15-administrator-guide.md)
- [Best Practices](18-best-practices.md)
