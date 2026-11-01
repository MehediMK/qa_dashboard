# Screenshot Checklist

## Status: placeholders only

No running Odoo instance or browser capture tooling was available when this
documentation was generated. **No screenshot has been captured, and no image in
this folder is real.** Nothing here is a mock-up or a fabricated UI.

Every screenshot reference in the documentation is a placeholder block that
states the filename, the navigation path, the viewport, the content to show and
the caption. When a running instance is available, capture the images listed
below and replace the placeholder blocks with standard Markdown images.

## Capture rules

1. **Use real data.** Capture a database with the module installed and demo data
   loaded, or real anonymised data. Never stage a fake number or a mocked screen.
2. **Anonymise.** Hide or replace personal names, emails, tokens, secrets, Jira
   keys and customer data before publishing.
3. **Viewport.** 1440 × 900 for full-page shots; crop to the widget for detail
   shots.
4. **Theme.** Default Odoo 19 light theme, 100 % zoom, browser chrome excluded.
5. **Format.** PNG, optimised, under 500 KB where possible.
6. **Naming.** Use the exact filenames below so the documentation links resolve.
7. **State.** Set records to the state described in the instruction so the
   screenshot matches the text.
8. **No secrets.** Blur or crop worker tokens, API keys, webhook secrets and
   integration credentials.

## How to replace a placeholder

A placeholder looks like:

```markdown
> **Screenshot placeholder — `screenshots/06-01-dashboard-overview.png`**
> Open `QA Dashboard > Overview` ... Caption: “...”
```

After capturing the image, replace the whole block with:

```markdown
![Quality Command Centre with KPI cards and filters](screenshots/06-01-dashboard-overview.png)
```

Keep the caption text as the alt text.

## 1. Dashboard (chapter 06)

| File | Screen and state | What to show | Caption |
|---|---|---|---|
| `06-01-dashboard-overview.png` | `QA Dashboard > Overview` with demo data | Header, filters, all eight KPI cards, top of trend chart | Quality Command Centre with KPI cards and filters |
| `06-02-dashboard-header.png` | Same, Auto refresh selector open | Title, “Updated”, selector, Refresh button | Dashboard header: auto refresh and manual refresh |
| `06-03-dashboard-filters.png` | Same, one project and a date range selected | Full filter bar | Dashboard filters apply immediately |
| `06-04-dashboard-kpis.png` | Same, non-zero data | Eight KPI cards in one or two rows | Eight KPI cards; each card drills down to records |
| `06-05-dashboard-trend.png` | Same, ≥5 days of results | Execution trend card | Execution trend by day and status |
| `06-06-dashboard-severity.png` | Same, ≥3 severities open | Defects by severity card | Open defects by severity |
| `06-07-dashboard-projects.png` | Same, two projects | Project comparison table | Project comparison by result status |
| `06-08-dashboard-coverage.png` | Same | Automation coverage card | Automated share of test cases per functional module |
| `06-09-dashboard-workload.png` | Same | Engineer workload card | Test cases owned per engineer |
| `06-10-dashboard-flaky.png` | Same, flaky results present | Flaky hotspots card | Cases with the most flaky results |
| `06-11-dashboard-recent.png` | Same, several runs | Recent executions table | Recent executions with progress and pass rate |

## 2. Organisation screens

| File | Screen and state | What to show | Caption |
|---|---|---|---|
| `08-01-project-form.png` | `QA Dashboard > Projects > New`, saved with members | Header, stat buttons, Members tab | Project form with memberships and stat buttons |
| `08-02-website-form.png` | `Websites > New`, after a health check | Health status, response code, duration | Website with health check results |
| `08-03-environment-form.png` | `Environments > New` | Type, URL, timeout, parallelism, headers JSON | Environment execution settings |
| `08-04-module-form.png` | `Modules > New` | Parent, owner, counts | Functional module with coverage |
| `08-05-team-form.png` | `Team Management > New` | Lead, members, projects | QA team and linked projects |

## 3. Test assets

| File | Screen and state | What to show | Caption |
|---|---|---|---|
| `08-06-suite-form.png` | `Test Suites > New` | Type, module, engineer, tags, case counts | Test suite definition |
| `08-07-case-form-draft.png` | `Test Cases > New`, Draft, steps filled | Header buttons, identification fields, steps tab | Draft test case with steps |
| `08-08-case-form-approved.png` | Same case after approval | Statusbar Approved, version, last result | Approved test case |
| `08-09-case-steps.png` | Case → Test Steps tab | Action, input, expected, selector, automation action, timeout | Test steps with automation metadata |
| `08-10-case-versions.png` | Case → Versions tab | Version list with change summaries | Test case version history |
| `08-11-test-data.png` | `Test Data > New`, sensitive ticked | Type, value, masked value | Test data with sensitive masking |
| `08-12-requirement-form.png` | `Requirements > New`, cases linked | Coverage state and percentage | Requirement coverage and traceability |
| `08-13-tags.png` | `Test Tags` list | Several tags with colours | Reusable test tags |

## 4. Execution

| File | Screen and state | What to show | Caption |
|---|---|---|---|
| `08-14-run-form-manual.png` | `New Test Run`, manual, saved | Header buttons, execution settings, selection | Manual test run in Draft |
| `08-15-run-form-running.png` | Same run after Start Manual Run | Statusbar Running, counts | Running manual execution |
| `08-16-results-list.png` | Run → Results | Result rows with statuses | Execution results |
| `08-17-result-form.png` | Open a result | Status buttons, actual result, steps | Result with status buttons |
| `08-18-result-override.png` | Result with override filled | Original status, override reason, override by | Audited result override |
| `08-19-run-completed.png` | Completed run | Summary, pass rate, progress | Completed execution with summary |

## 5. Reviews

| File | Screen and state | What to show | Caption |
|---|---|---|---|
| `08-20-review-form-pending.png` | `QA Reviews > Pending Reviews`, open a review | State, reviewer, run link, decision note | Pending execution review |
| `08-21-review-comment.png` | Review → Add Comment, blocking ticked | Comment form with blocking flag | Blocking review comment |
| `08-22-review-approved.png` | Approved review | State Approved, reviewed at, history | Approved execution review |
| `08-23-review-history.png` | `QA Reviews > Review History` | Action, from/to state, user, note | Review decision history |

## 6. Defects

| File | Screen and state | What to show | Caption |
|---|---|---|---|
| `08-24-bug-form-new.png` | `All Bugs > New`, saved | Header buttons, severity, developer, steps | New defect with reproduction details |
| `08-25-bug-lifecycle.png` | Bug in Fixed with resolution | Statusbar and resolution | Defect fixed and ready for retest |
| `08-26-bug-list.png` | `All Bugs` list with filters | Statuses, severities, developers | Defect list with filters |

## 7. Automation

| File | Screen and state | What to show | Caption |
|---|---|---|---|
| `08-27-worker-form.png` | `Automation Workers > New`, Online | State, last seen, frameworks, concurrency | Automation worker online |
| `08-28-worker-token.png` | After Generate New Token | The one-time token notification (blur the token) | One-time worker token notification |
| `08-29-script-generator.png` | Script Generator form, Generated | Framework, language, code tab | Generated Playwright script |
| `08-30-script-list.png` | Script Generator list | Status badges, frameworks | Generated script inventory |

## 8. Integrations and webhooks

| File | Screen and state | What to show | Caption |
|---|---|---|---|
| `08-31-jira-integration.png` | `Integrations > Jira`, Test Connection OK | URL, project key, last status | Jira integration with successful test |
| `08-32-webhook-form.png` | `Integrations > Webhooks`, outgoing | Direction, events, target URL, secret blurred | Outgoing webhook configuration |
| `08-33-webhook-logs.png` | Webhook → Delivery Logs | Event, response code, success, duration | Webhook delivery logs |
| `08-34-ai-config.png` | `Integrations > AI Providers` | Provider, endpoint, status (key blurred) | AI provider configuration (configuration only) |

## 9. Reports

| File | Screen and state | What to show | Caption |
|---|---|---|---|
| `12-01-report-center.png` | `Reports > Report Center` | Report list with types, states, next run | Report Center |
| `12-02-report-form.png` | Report form, Generated | Type, dates, format, schedule, attachment | Generated report with download |
| `12-03-execution-pdf.png` | Print → QA Test Execution Report | First page of the PDF | PDF execution report |
| `12-04-defect-pdf.png` | Print → QA Defect Report | First page of the PDF | PDF defect report |

## 10. Import, export, bulk

| File | Screen and state | What to show | Caption |
|---|---|---|---|
| `13-01-import-upload.png` | Import wizard, Upload state | Project, defaults, mode, file/paste | Import wizard before parsing |
| `13-02-import-preview.png` | Import wizard, Preview state | Counts and preview table with valid/invalid/duplicate colours | Import preview with validation |
| `13-03-import-history.png` | Import Result / Import History | Counts, state, Download Errors | Import result and error report |
| `13-04-export-wizard.png` | `Reports > Export Center` | Level, scope, format, dates | Export wizard |
| `13-05-bulk-operation.png` | Bulk Operation wizard | Model, operation, value | Bulk operation wizard |

## 11. Configuration and audit

| File | Screen and state | What to show | Caption |
|---|---|---|---|
| `04-01-settings.png` | `Configuration > Settings` | All settings blocks | QA Settings |
| `15-01-scheduled-actions.png` | Settings → Technical → Scheduled Actions, filter `QA:` | Three QA crons | QA scheduled actions |
| `15-02-users-groups.png` | User form with QA groups | Quality Assurance group section | Assigning QA roles |
| `15-03-audit-log.png` | `Audit Logs` list | Operations, users, records | QA audit log |
| `05-01-role-matrix.png` | Optional diagram | The role matrix (render as an image or keep the table) | QA role matrix |

## 12. Menus

| File | Screen and state | What to show | Caption |
|---|---|---|---|
| `07-01-root-menu.png` | QA Dashboard root menu expanded | Full menu tree | QA Dashboard menu tree |
| `07-02-app-switcher.png` | Odoo app switcher | QA Dashboard icon | QA Dashboard application |

## 13. Verification after capture

- [ ] Every file name matches a placeholder in the docs.
- [ ] No personal data, token, secret or API key is visible.
- [ ] The record state in each image matches the surrounding text.
- [ ] Captions match the placeholder captions.
- [ ] Images render in the Markdown preview.
- [ ] No image is a mock-up or a fabricated UI.

## 14. When screenshots cannot be captured

Keep the placeholders. They are honest, precise and sufficient for a reader to
reproduce the screen. Do not replace them with invented images.

## 15. Related chapters

- [Documentation Maintenance](../MAINTENANCE.md)
- [Feature Coverage Matrix](../COVERAGE_MATRIX.md)
- [Dashboard Guide](../06-dashboard-guide.md)
