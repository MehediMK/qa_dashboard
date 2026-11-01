# 6. Dashboard Guide

The dashboard is the **Quality Command Centre**: a single screen showing live
quality signals from projects, executions, reviews and defects.

## 6.1 Opening the dashboard

Use either menu:

- `QA Dashboard > Overview`
- `QA Dashboard > Reports > Executive Dashboard`

Both open the same client action (`qa_dashboard.dashboard`). The data is loaded
from the Odoo database through the authenticated JSON-RPC endpoint
`/qa/api/dashboard`. No mock or frontend-only data is used.

> **Screenshot placeholder — `screenshots/06-01-dashboard-overview.png`**
> Open `QA Dashboard > Overview` on a database with demo data. Capture the whole
> page at 1440 px width, showing the header, filters, all eight KPI cards and the
> top of the Execution trend chart. Caption: “Quality Command Centre with KPI
> cards and filters.”

## 6.2 Header controls

| Control | What it does |
|---|---|
| **Quality Command Centre** title | Identifies the dashboard |
| “Updated …” label | Time of the last successful data load |
| **Auto refresh** selector | Off (default), 30 seconds, 1 minute, 5 minutes |
| **Refresh** button | Reloads the data immediately; the icon spins while loading |

Auto refresh is a per-session UI choice. It is not saved to the user profile and
is not controlled by the **Dashboard Refresh** setting (that setting is not read
by the dashboard code; see
[Initial Configuration](04-initial-configuration.md#426-dashboard-refresh)).

> **Screenshot placeholder — `screenshots/06-02-dashboard-header.png`**
> Capture the header area with the Auto refresh selector open and the Refresh
> button visible. Caption: “Dashboard header: auto refresh and manual refresh.”

## 6.3 Filters

The filter bar has ten controls. Changes apply immediately; there is no separate
Apply button.

| Filter | Values | Affects |
|---|---|---|
| **Project** | All projects in the allowed companies | Projects, cases, runs, results, bugs, reviews |
| **Website** | All websites | Cases, runs, results, bugs |
| **Environment** | All environments | Runs and results only |
| **Module** | All modules | Cases and results; bugs |
| **Suite** | All suites | Cases and results |
| **Engineer** | All internal users | Cases and results |
| **Test type** | Functional, UI, API, Integration, Regression, Smoke, Sanity, Security, Performance, Accessibility, Compatibility, Exploratory | Cases and results |
| **Run status** | Draft, Queued, Running, Completed, Failed, Cancelled | Runs and results |
| **From** | Date | Run start date for runs/results; creation date for bugs and reviews |
| **To** | Date | Same as From, inclusive to end of day |
| **Clear** | Link | Resets every filter |

### Filter behaviour you should know

- Filters combine with **AND**. Selecting a project and an environment shows only
  data that satisfies both.
- The **Environment** filter does not affect the bug counts, because bugs are not
  linked to an environment filter in the dashboard query.
- The **Website** filter for results uses the run's website, not the case's
  website.
- The **From/To** filter uses `started_at` for runs and results. A run without a
  start date is excluded when a date filter is set.
- Bugs use `create_date`; reviews use `create_date`.
- Clearing filters restores the all-time, all-project view.

> **Screenshot placeholder — `screenshots/06-03-dashboard-filters.png`**
> Capture the filter bar with a project selected and a date range filled in.
> Caption: “Dashboard filters apply immediately.”

## 6.4 KPI cards

There are eight cards. Each card is a button that opens the related records.

| # | Card | Main value | Secondary value | Click opens |
|---|---|---|---|---|
| 1 | **Projects** | Number of projects | Number active | All projects |
| 2 | **Test cases** | Number of test cases | Number automated | Test cases with the current filters |
| 3 | **Executions** | Number of runs | Average duration of finished runs (seconds) | All runs |
| 4 | **Pass rate** | Passed ÷ executed results | Failure rate | All results |
| 5 | **Open bugs** | Open defects | Critical/blocker count | Open bugs |
| 6 | **Pending reviews** | Reviews in Pending | Average review turnaround (hours) | Pending reviews |
| 7 | **Automated** | Automated test cases | Manual case count | Automated cases |
| 8 | **Flaky results** | Flaky results | Blocked result count | Failed results |

### How the figures are calculated

| Figure | Formula / rule |
|---|---|
| Projects | All projects in scope; "active" means project status `Active` |
| Test cases | Cases matching the case filters |
| Executions | All runs matching the run filters, including draft runs |
| Average duration | Mean `duration` of runs in status Completed or Failed |
| Pass rate | `passed × 100 ÷ (passed + failed + flaky)`; Not Run, Blocked and Skipped are excluded from the denominator |
| Failure rate | `failed × 100 ÷ (passed + failed + flaky)` |
| Open bugs | Bugs not in Closed, Verified, Duplicate or Won't Fix |
| Critical bugs | Open bugs with severity Critical or Blocker |
| Pending reviews | Reviews in state Pending |
| Review turnaround | Mean hours between review creation and `reviewed_at`, for reviews already decided |
| Flaky results | Results with status Flaky |
| Blocked | Results with status Blocked |

> **UI inconsistency (verified):** the **Flaky results** card displays the flaky
> count, but clicking it opens results with status **Failed**, not Flaky. Use the
> **Flaky hotspots** list or the result list filter to inspect flaky results.

> **Screenshot placeholder — `screenshots/06-04-dashboard-kpis.png`**
> Capture the eight KPI cards in one row (or two rows on a smaller screen) with
> non-zero values. Caption: “Eight KPI cards; each card drills down to records.”

## 6.5 Execution trend

A stacked bar chart with one column per day on which results finished.

- Segments, from bottom to top: **passed**, **failed**, **blocked**, **flaky**,
  **skipped**.
- Hovering a column shows the date and the total number of results for that day.
- The x-axis label shows `MM-DD`.
- If no results exist for the filters, the chart shows a message instead of
  empty bars.
- When the database has no results at all, the backend returns 14 zero-filled
  days so the chart still renders a baseline.

The backend loads at most 20,000 results for this chart.

> **Screenshot placeholder — `screenshots/06-05-dashboard-trend.png`**
> Capture the Execution trend card with at least five days of data. Caption:
> “Execution trend by day and status.”

## 6.6 Defects by severity

- Shows the total number of open defects.
- One horizontal bar per severity present in the data: Minor, Major, Critical,
  Blocker (and Unknown if a record has no severity).
- Bar length is proportional to the count.
- **View all** opens the open-bug list.

> **Screenshot placeholder — `screenshots/06-06-dashboard-severity.png`**
> Capture the Defects by severity card with at least three severities. Caption:
> “Open defects by severity.”

## 6.7 Project comparison

A table of results grouped by project:

| Column | Meaning |
|---|---|
| Project | Project display name, or “Unassigned” |
| Passed | Number of passed results |
| Failed | Number of failed results |
| Total | Total results in the group |
| Health | A progress bar showing passed ÷ total |

The table uses the current result filters. It is a comparison of execution
outcomes, not the project's manually set **Health** field.

> **Screenshot placeholder — `screenshots/06-07-dashboard-projects.png`**
> Capture the Project comparison table with two projects. Caption: “Project
> comparison by result status.”

## 6.8 Automation coverage

- Groups test cases by functional module.
- Shows `automated / total` for each module and a progress bar.
- Sorted by total cases, limited to 12 modules.
- “Unassigned” appears for cases without a module.

> **Screenshot placeholder — `screenshots/06-08-dashboard-coverage.png`**
> Capture the Automation coverage card. Caption: “Automated share of test cases
> per functional module.”

## 6.9 Engineer workload

- Counts test cases assigned to each engineer.
- Sorted descending, limited to 12 engineers.
- Shows initials, name and case count.
- “Unassigned” appears for cases without an engineer.

This is workload by **test case ownership**, not by execution activity.

> **Screenshot placeholder — `screenshots/06-09-dashboard-workload.png`**
> Capture the Engineer workload card. Caption: “Test cases owned per engineer.”

## 6.10 Flaky hotspots

- Lists the top 10 test cases with results in status **Flaky**.
- Shows the case name, the number of flaky results and the total number of
  results for that case.
- Helps identify unstable tests that need stabilisation.

> **Screenshot placeholder — `screenshots/06-10-dashboard-flaky.png`**
> Capture the Flaky hotspots card. Caption: “Cases with the most flaky results.”

## 6.11 Recent executions

A table of the 10 most recently created runs matching the filters:

| Column | Meaning |
|---|---|
| Reference | `RUN/YYYY/NNNNN` |
| Run | Run name |
| Project | Project name |
| Type | Manual, Automated, Scheduled, CI/CD |
| Status | Coloured status badge |
| Progress | `(total - failed) / total` |
| Pass rate | Percentage, coloured by threshold |
| Started | Start date/time |

Clicking a row opens the run form. **Execution history** opens the full run list.

> **Screenshot placeholder — `screenshots/06-11-dashboard-recent.png`**
> Capture the Recent executions table with several runs. Caption: “Recent
> executions with progress and pass rate.”

## 6.12 Drill-down behaviour

| Element | Opens |
|---|---|
| Projects card | Project list |
| Test cases card | Test case list with the current case filters |
| Executions card | Run list |
| Pass rate card | Result list |
| Open bugs card | Bug list filtered to open statuses |
| Pending reviews card | Review list filtered to Pending |
| Automated card | Test case list filtered to `automation_status = automated` |
| Flaky results card | Result list filtered to `status = failed` (see the note above) |
| Recent execution row | The run form |
| **View all** in severity card | Open bug list |
| **Execution history** link | Run list |

Drill-downs open standard Odoo list views. The dashboard filters are translated
into domains where the action supports them; some drill-downs open the full list
(for example the Projects card).

## 6.13 Loading and error states

- **Loading:** a spinner and “Loading quality data…” while the RPC runs.
- **Error:** a red alert with the error message returned by the server. The
  previous data is replaced by the error state until a successful refresh.
- **Empty data:** cards show explanatory text such as “No executions yet. Start
  a run from Test Execution.”

If the dashboard shows an Owl error or never leaves the loading state, see
[Troubleshooting](16-troubleshooting.md#162-dashboard-does-not-load).

## 6.14 Performance guidance

- Use a date range for day-to-day monitoring; an all-time view scans more
  results.
- Select a project or module before investigating a specific release.
- Auto refresh every 30 seconds is intended for release war rooms, not for
  permanent use.
- The trend query is capped at 20,000 results. Very large installations should
  prefer report exports for historical analysis.

## 6.15 Related screens

- [Menu and Navigation](07-menu-and-navigation.md)
- [Reports and Analytics](12-reports-and-analytics.md)
- [Feature Documentation — Dashboard](08-feature-documentation.md#f1-dashboard)
