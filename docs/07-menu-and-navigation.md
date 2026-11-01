# 7. Menu and Navigation

This chapter maps every menu entry to the screen it opens. Use it as a reference
when following the feature and workflow chapters.

## 7.1 Complete menu tree

```text
QA Dashboard
├── Overview                         → Quality Command Centre (dashboard)
├── Projects                         → Projects list
├── Websites                         → Websites / applications list
├── Environments                     → Environments list
├── Modules                          → Functional modules list
├── Test Management
│   ├── Test Suites                  → Test suites list
│   ├── Test Cases                   → Test cases list
│   ├── Test Data                    → Test data list
│   ├── Requirements                 → Requirements list
│   └── Test Tags                    → Tags list
├── Test Execution
│   ├── New Test Run                 → New run form
│   ├── Execution History            → All runs
│   ├── Active Executions            → Runs in Queued or Running
│   └── Scheduled Executions         → Runs of type Scheduled or CI/CD
├── QA Reviews
│   ├── Pending Reviews              → Reviews in Pending
│   ├── Approved Reviews             → Reviews in Approved
│   ├── Changes Requested            → Reviews in Changes Requested
│   └── Review History               → Review history entries
├── Defect Management
│   ├── All Bugs                     → All bugs
│   ├── My Bugs                      → Bugs reported by or assigned to me
│   ├── Critical Bugs                → Open Critical/Blocker bugs
│   └── Resolved Bugs                → Verified or Closed bugs
├── Automation
│   ├── Automation Jobs              → Active executions (Queued/Running)
│   ├── Script Generator             → Generated scripts list
│   ├── Automation Workers           → Worker list
│   └── Framework Configuration      → QA Settings (administrator only)
├── Integrations
│   ├── Jira                         → Jira integrations (lead/admin)
│   ├── Slack                        → Slack integrations (lead/admin)
│   ├── GitHub                       → GitHub integrations (lead/admin)
│   ├── GitLab                       → GitLab integrations (lead/admin)
│   ├── Webhooks                     → Webhooks (lead/admin)
│   ├── CI/CD Runs                   → Scheduled/CI-CD runs (all QA users)
│   └── AI Providers                 → AI configuration (administrator only)
├── Reports
│   ├── Executive Dashboard          → Quality Command Centre
│   ├── Project Reports              → Reports of type Project/Coverage/Traceability
│   ├── Module Reports               → Same action as Project Reports
│   ├── Execution Reports            → Reports of type Execution/Regression
│   ├── Defect Reports               → Reports of type Defect
│   ├── Review Reports               → Reports of type Review
│   ├── Report Center                → All QA reports
│   └── Export Center                → Export wizard
├── Team Management                  → Teams list
├── Configuration                    (administrator only)
│   ├── Settings                     → QA Settings
│   ├── Workers                      → Worker list
│   ├── Integrations                 → All integrations
│   └── Import History               → Import history
└── Audit Logs                       (lead/admin only)
```

> **Screenshot placeholder — `screenshots/07-01-root-menu.png`**
> Log in as a QA Administrator, open the **QA Dashboard** application and expand
> the root menu so the full tree is visible. Capture the menu panel only.
> Caption: “QA Dashboard menu tree.”

> **Screenshot placeholder — `screenshots/07-02-app-switcher.png`**
> Open the Odoo application switcher and capture the **QA Dashboard** tile with
> its neighbours. Caption: “QA Dashboard in the application switcher.”

## 7.2 Menu-by-menu reference

### Overview

| Property | Value |
|---|---|
| Action | Client action `qa_dashboard.dashboard` |
| Screen | Quality Command Centre |
| Who sees it | All QA users |
| Documentation | [Dashboard Guide](06-dashboard-guide.md) |

### Projects

| Property | Value |
|---|---|
| Model | `qa.project` |
| View modes | List, form |
| Filters | Active, My Projects, Archived |
| Group by | Status, Owner, Company |
| Who sees it | All QA users; non-leads see member projects only |
| Documentation | [Feature F2](08-feature-documentation.md#f2-projects) |

The form shows stat buttons for Websites, Modules, Test Cases, Runs and Bugs,
plus tabs for Websites, Environments, Modules, Members, Test Suites, Recent Runs
and Attachments. **Run Health Checks** checks every website of the project.

### Websites

| Property | Value |
|---|---|
| Model | `qa.website` |
| View modes | List, form |
| Who sees it | All QA users (member projects) |
| Documentation | [Feature F3](08-feature-documentation.md#f3-websites-and-applications) |

Website form includes a health status, last check time, response code, response
duration, error text and a chatter.

### Environments

| Property | Value |
|---|---|
| Model | `qa.environment` |
| View modes | List, form |
| Who sees it | All QA users (member projects) |
| Documentation | [Feature F4](08-feature-documentation.md#f4-environments) |

Environment form includes type, URL, default flag, SSL verification, timeout,
parallelism, retries, headers JSON, variables JSON and a **Test Connection**
action.

### Modules

| Property | Value |
|---|---|
| Model | `qa.module` |
| View modes | List, form |
| Who sees it | All QA users (member projects) |
| Documentation | [Feature F5](08-feature-documentation.md#f5-functional-modules) |

Modules can have a parent, an owner, suites, cases and requirements. The list
shows case count and coverage.

### Test Suites

| Property | Value |
|---|---|
| Model | `qa.test.suite` |
| View modes | List, form |
| Who sees it | All QA users |
| Documentation | [Feature F6](08-feature-documentation.md#f6-test-suites) |

Suite form includes type, module, assigned engineer, tags, cases, requirements
and case/automated counts.

### Test Cases

| Property | Value |
|---|---|
| Model | `qa.test.case` |
| View modes | List, form |
| Filters | Approved, Draft, Automated, Manual, Last Result Failed, Archived |
| Group by | Project, Module, Type, State |
| Who sees it | All QA users; only engineers/leads/admins can edit |
| Documentation | [Feature F7](08-feature-documentation.md#f7-test-cases) |

The form is the richest screen in the module: header workflow buttons, stat
button for executions, identification fields, automation fields, steps, test
data, versions, requirements, defects, description and chatter.

### Test Data

| Property | Value |
|---|---|
| Model | `qa.test.data` |
| View modes | List, form |
| Who sees it | All QA users |
| Documentation | [Feature F8](08-feature-documentation.md#f8-test-data) |

Test data records have a type (text, JSON, CSV, credentials, file, URL), a value,
a description and a sensitive flag. Sensitive values are masked in lists.

### Requirements

| Property | Value |
|---|---|
| Model | `qa.requirement` |
| View modes | List, form |
| Filters | Uncovered, Failing |
| Group by | Project, State, Coverage |
| Who sees it | All QA users; only leads/admins can edit |
| Documentation | [Feature F9](08-feature-documentation.md#f9-requirements-and-traceability) |

The form shows coverage state and percentage, linked cases, suites and defects,
and buttons **Traceable Cases** and **Defects**.

### Test Tags

| Property | Value |
|---|---|
| Model | `qa.test.tag` |
| View modes | List, form |
| Who sees it | All QA users; engineers and above can edit |
| Documentation | [Feature F10](08-feature-documentation.md#f10-tags) |

### New Test Run

| Property | Value |
|---|---|
| Model | `qa.test.run` |
| View mode | Form |
| Defaults | `run_type = manual`, `framework = manual` |
| Who sees it | All QA users; only engineers/leads/admins can save |
| Documentation | [Feature F11](08-feature-documentation.md#f11-test-runs) |

### Execution History

| Property | Value |
|---|---|
| Model | `qa.test.run` |
| View modes | List, form |
| Filters | Running, Queued, Failed, Pending Review, Automated |
| Group by | Project, Status, Run Type, Date |
| Who sees it | All QA users |
| Documentation | [Feature F11](08-feature-documentation.md#f11-test-runs) |

### Active Executions

| Property | Value |
|---|---|
| Model | `qa.test.run` |
| Domain | `status in (queued, running)` |
| Who sees it | All QA users |
| Documentation | [Feature F11](08-feature-documentation.md#f11-test-runs) |

### Scheduled Executions

| Property | Value |
|---|---|
| Model | `qa.test.run` |
| Domain | `run_type in (scheduled, cicd)` |
| Who sees it | All QA users |
| Documentation | [Feature F11](08-feature-documentation.md#f11-test-runs) |

### Pending Reviews

| Property | Value |
|---|---|
| Model | `qa.review` |
| Domain | `state = pending` |
| Who sees it | All QA users; only leads/admins can decide |
| Documentation | [Feature F13](08-feature-documentation.md#f13-execution-reviews) |

### Approved Reviews

| Property | Value |
|---|---|
| Model | `qa.review` |
| Domain | `state = approved` |
| Who sees it | All QA users |

### Changes Requested

| Property | Value |
|---|---|
| Model | `qa.review` |
| Domain | `state = changes_requested` |
| Who sees it | All QA users |

### Review History

| Property | Value |
|---|---|
| Model | `qa.review.history` |
| View mode | List only |
| Who sees it | All QA users |
| Documentation | [Approval Workflow](11-approval-workflow.md) |

### All Bugs

| Property | Value |
|---|---|
| Model | `qa.bug` |
| View modes | List, form |
| Filters | Open, Critical, My Bugs, Resolved |
| Group by | Project, Status, Severity, Developer |
| Who sees it | All QA users |
| Documentation | [Feature F14](08-feature-documentation.md#f14-defect-management) |

### My Bugs

| Property | Value |
|---|---|
| Model | `qa.bug` |
| Domain | `reporter_id = me OR developer_id = me` |
| Who sees it | All QA users |

### Critical Bugs

| Property | Value |
|---|---|
| Model | `qa.bug` |
| Domain | severity in (critical, blocker) and status not in (closed, verified, duplicate, wont_fix) |
| Who sees it | All QA users |

### Resolved Bugs

| Property | Value |
|---|---|
| Model | `qa.bug` |
| Domain | status in (verified, closed) |
| Who sees it | All QA users |

### Automation Jobs

| Property | Value |
|---|---|
| Action | Same as Active Executions |
| Domain | `status in (queued, running)` |
| Who sees it | All QA users |
| Documentation | [Feature F15](08-feature-documentation.md#f15-automation-and-worker-management) |

This menu shows active jobs, not the full automation history. Use
**Execution History** for all runs.

### Script Generator

| Property | Value |
|---|---|
| Model | `qa.script.generation` |
| View modes | List, form |
| Who sees it | All QA users; engineers and above can create |
| Documentation | [Feature F16](08-feature-documentation.md#f16-script-generator) |

### Automation Workers

| Property | Value |
|---|---|
| Model | `qa.execution.worker` |
| View modes | List, form |
| Who sees it | Menu visible to all; records readable only by Automation Engineers, Leads and Admins |
| Documentation | [Feature F15](08-feature-documentation.md#f15-automation-and-worker-management) |

### Framework Configuration

| Property | Value |
|---|---|
| Action | Same as QA Settings |
| Who sees it | QA Administrator only |
| Documentation | [Initial Configuration](04-initial-configuration.md) |

### Jira / Slack / GitHub / GitLab

| Property | Value |
|---|---|
| Model | `qa.integration` filtered by type |
| View modes | List, form |
| Who sees it | QA Team Lead and QA Administrator |
| Edit rights | QA Administrator only; leads have read-only |
| Documentation | [Feature F17](08-feature-documentation.md#f17-integrations-jira-slack-github-gitlab) |

### Webhooks

| Property | Value |
|---|---|
| Model | `qa.webhook` |
| View modes | List, form |
| Who sees it | QA Team Lead and QA Administrator |
| Edit rights | QA Administrator only |
| Documentation | [Feature F18](08-feature-documentation.md#f18-webhooks) |

### CI/CD Runs

| Property | Value |
|---|---|
| Action | Same as Scheduled Executions |
| Domain | `run_type in (scheduled, cicd)` |
| Who sees it | All QA users |

### AI Providers

| Property | Value |
|---|---|
| Model | `qa.ai.config` |
| View modes | List, form |
| Who sees it | QA Administrator only |
| Documentation | [Feature F19](08-feature-documentation.md#f19-ai-provider-configuration) |

### Reports menus

| Menu | Action domain |
|---|---|
| Executive Dashboard | Dashboard client action |
| Project Reports | `report_type in (project, coverage, traceability)` |
| Module Reports | Same action as Project Reports |
| Execution Reports | `report_type in (execution, regression)` |
| Defect Reports | `report_type = defect` |
| Review Reports | `report_type = review` |
| Report Center | All reports |
| Export Center | Export wizard |

Report types **executive**, **automation** and **team** are available in the
Report Center but do not have a dedicated side menu.

### Team Management

| Property | Value |
|---|---|
| Model | `qa.team` |
| View modes | List, form |
| Who sees it | All QA users; only leads/admins can edit |
| Documentation | [Feature F20](08-feature-documentation.md#f20-teams-and-memberships) |

### Configuration

| Menu | Action |
|---|---|
| Settings | QA Settings |
| Workers | Worker list (same as Automation Workers) |
| Integrations | All integrations, regardless of type |
| Import History | Import history list |

Only QA Administrators see this section.

### Audit Logs

| Property | Value |
|---|---|
| Model | `qa.audit.log` |
| View modes | List, form |
| Who sees it | QA Team Lead and QA Administrator |
| Documentation | [Feature F21](08-feature-documentation.md#f21-audit-log) |

## 7.3 Screens that exist without a side menu

Some implemented screens are reached from buttons or list actions rather than the
side menu:

| Screen | How to reach it |
|---|---|
| All Reviews | No menu; reviews are reached from the run's **Reviews** stat button or review menus |
| Test Results | From a run's **Results** button or a case's **Executions** stat button |
| Execution Logs | From the run form's Logs tab |
| Import Test Cases wizard | Test Cases list → **Action** menu (list binding) |
| Export Center wizard | Reports > Export Center, or Test Cases list → **Action** menu |
| Bulk Operation wizard | Test Cases list → **Action** menu |
| Import History detail | Configuration > Import History |
| Script code | Script Generator form → Generated Code tab |
| Report attachments | Report form → generated file |

## 7.4 Navigation tips

- Use the **breadcrumb** at the top left to return to a list after opening a
  record.
- Use the search bar's **Filters** and **Group By** menus on list screens.
- The **Action** menu (gear icon or list action menu) contains the import, export
  and bulk wizards where bound.
- Chatter is available at the bottom of project, website, team, suite, case, run,
  result, review, bug, requirement and report forms.
- Stat buttons (smart buttons) open related records with a pre-filtered domain.
- The dashboard is a client action, so the browser back button returns to the
  previous Odoo action rather than reloading the page.
