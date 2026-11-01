# 18. Best Practices

These recommendations are based on the module's actual behaviour and on standard
QA and Odoo practice. They are advisory, not enforced by the code.

## 18.1 Project and data modelling

| Practice | Why |
|---|---|
| One project per product or programme | Keeps membership, reporting and dashboards meaningful |
| Always set a QA Lead and a Project Owner | Enables review routing and accountability |
| Add explicit memberships | Non-leads only see member projects |
| Use functional modules that mirror the product | Enables automation coverage and module reporting |
| Keep module names stable | Reports and imports resolve modules by name or code |
| Use one website per application surface | Health checks and run targeting become precise |
| Use separate environments for staging and production | Prevents accidental production execution |
| Keep project codes short and stable | Used in references, imports and exports |
| Archive instead of delete | Preserves execution history |

## 18.2 Test case authoring

| Practice | Why |
|---|---|
| Give every case a unique code | Imports, exports and reports rely on codes |
| Write steps with an observable expected result | Makes evidence reviewable |
| Fill the selector for automated cases | Required by the script generator and worker |
| Keep one action per step | Produces precise step-level evidence |
| Use tags consistently (`smoke`, `regression`, `payment`) | Avoids duplicate tags with different casing |
| Store reusable inputs as test data records | Avoids copy-paste drift |
| Mark secrets as **Sensitive** | Masks them in lists and audit output |
| Review and re-approve after edits | Keeps approved content equal to executed content |
| Deprecate instead of deleting used cases | Preserves historical result meaning |
| Use **Duplicate** for variants | Copies steps and data cleanly |

### Naming conventions

| Item | Suggested pattern | Example |
|---|---|---|
| Project code | `<PRODUCT>-<SCOPE>` | `AURORA-ECOM` |
| Case code | `<MODULE>-<NNN>` | `CHK-014` |
| Suite code | `<MODULE>-<TYPE>` | `CHK-REG` |
| Module code | `<AREA>` | `CHECKOUT` |
| Tag | lower-case, hyphenated | `smoke`, `payment-card` |

## 18.3 Test execution

| Practice | Why |
|---|---|
| Execute approved cases for release evidence | Unapproved cases weaken the review |
| Use **Blocked** when the environment prevents execution | Distinguishes environment problems from defects |
| Use **Flaky** only for intermittent behaviour | Keeps failure signals meaningful |
| Add comments and evidence on failures | Speeds up defect triage |
| Create defects from the failed result | Preserves traceability |
| Complete a run only when all results are executed | The module enforces it anyway |
| Use **Rerun Failed** after fixes | Produces a focused regression run |
| Do not edit finished runs | Use a rerun or an override |
| Record the environment, branch and build | Makes results reproducible |

## 18.4 Reviews and approvals

| Practice | Why |
|---|---|
| Keep **Test Case Review** enabled | Prevents silent changes to approved assets |
| Keep **Independent Review** enabled | Prevents self-review |
| Maintain at least two QA Leads per active project | Independent review needs an alternative |
| Use blocking comments only for must-fix issues | They stop approval entirely |
| Write a specific decision note | Becomes the audit record |
| Review pending reviews daily | Turnaround is a quality signal |
| Investigate every override weekly | Overrides are the highest-risk action |
| Do not use bulk state changes to approve | Bypasses checks and audit intent |

## 18.5 Defect management

| Practice | Why |
|---|---|
| Report from the failed result | Links bug to run, result and case |
| Write reproducible steps | Reduces back-and-forth |
| Set severity based on impact, not urgency | Drives the severity dashboard |
| Assign a developer before **Assign** | Required by the action |
| Write a resolution before **Mark Fixed** | Required by the action |
| Verify before **Close** | Required by the transition |
| Use **Won't Fix** with a justification | Keeps the audit trail honest |
| Use **Duplicate** with the original bug | Consolidates counts |
| Review critical bugs daily | Protects release decisions |

## 18.6 Automation

| Practice | Why |
|---|---|
| Keep Playwright in the worker only | Protects Odoo stability |
| Use a dedicated worker host or container | Isolates browser resource use |
| Rotate worker tokens periodically | Limits exposure |
| Set `QA_WORKER_ALLOW_PRIVATE_HOSTS=false` in production | Prevents SSRF |
| Match concurrency to CPU and memory | Avoids worker thrash |
| Keep poll interval moderate (5–30 s) | Balances latency and load |
| Use idempotency keys for CI-triggered runs | Prevents duplicates |
| Store screenshots and traces for failures | Makes triage possible |
| Enforce artifact retention | Controls disk growth |
| Treat generated scripts as a starting point | Review before running in CI |

## 18.7 Imports and exports

| Practice | Why |
|---|---|
| Download and use the CSV template | Guarantees recognised headers |
| Back up before a large import | No undo exists |
| Import in small batches | Easier to diagnose errors |
| Parse and preview before importing | Catches mapping problems |
| Use **Create or update by reference** only with stable codes | Otherwise duplicates appear |
| Download the error report | Shows exactly which rows failed |
| Approve imported cases through the workflow | Imports create Draft cases |
| Use the Export Center for archival | ZIP backups include metadata |

## 18.8 Reporting

| Practice | Why |
|---|---|
| Use the dashboard for daily status | Fast and live |
| Use the Executive report for management | Concise KPI view |
| Narrow date ranges | Faster and more relevant |
| Schedule weekly rather than daily reports | Reduces load and inbox noise |
| Keep recipients current | Reports silently skip email without recipients |
| Interpret pass rate with coverage and severity | A high pass rate alone is not release readiness |
| Archive generated reports you no longer need | Controls filestore growth |

## 18.9 Security and permissions

| Practice | Why |
|---|---|
| Follow the principle of least privilege | Viewers and developers do not need admin rights |
| Limit QA Administrator to a small group | Can generate tokens and edit integrations |
| Review the group assignment quarterly | Prevents privilege creep |
| Keep audit logs for the compliance period | They are the evidence trail |
| Do not store production secrets in test data | Sensitive masking is not encryption |
| Use HTTPS for Odoo | Protects credentials and tokens |
| Verify webhook signatures on the receiver | Prevents forged events |
| Understand the models without membership rules | Teams, tags, test data, import history, script generation |

## 18.10 Performance and operations

| Practice | Why |
|---|---|
| Apply artifact retention | The largest storage driver |
| Archive completed projects | Keeps lists and dashboards fast |
| Split large runs by suite | Faster preparation and clearer results |
| Avoid all-time dashboard ranges in daily use | The trend query scans up to 20,000 results |
| Monitor the three QA crons | Silent failures otherwise |
| Back up database **and** filestore | Both are required for a full restore |
| Test upgrades on a copy | Protects production data |
| Run the test suite after upgrades | Confirms `0 failed, 0 error(s) of 94 tests` |

## 18.11 Multi-company

| Practice | Why |
|---|---|
| Create projects in the correct company | Company is propagated to related records |
| Do not share a project across companies | Record rules prevent it |
| Create one scheduled report per company | Reports are company-scoped |
| Create one worker per company if needed | Workers are company-scoped |
| Verify visibility with a test user | Rules combine company and membership |

## 18.12 Documentation and training

| Practice | Why |
|---|---|
| Train testers on result statuses | Misuse distorts every metric |
| Train leads on blocking comments | Prevents accidental approval blocks |
| Document your project's QA process | The module enforces mechanics, not policy |
| Keep this documentation updated with code changes | See [Maintenance](MAINTENANCE.md) |
| Record conventions in your own onboarding notes | Codes, tags, severities |

## 18.13 Anti-patterns to avoid

| Anti-pattern | Consequence |
|---|---|
| One giant project for everything | Weak isolation and noisy dashboards |
| Marking everything Passed to finish | Reviews and overrides expose it; metrics become useless |
| Using Flaky for every failure | Hides real regressions |
| Skipping steps in test cases | No step-level evidence for automation or audits |
| Storing secrets in plain test data | Exposure risk |
| Ignoring pending reviews | Release decisions lack evidence |
| Using bulk **Set State** to approve | Bypasses the approval trail |
| Deleting projects after a release | Loses historical quality data |
| Installing Playwright in the Odoo venv | Unsupported and destabilising |
| Assuming email templates are automatic | Notifications silently do not happen |

## 18.14 Related chapters

- [Workflows](09-step-by-step-workflows.md)
- [Approval Workflow](11-approval-workflow.md)
- [Administrator Guide](15-administrator-guide.md)
- [FAQ](17-frequently-asked-questions.md)
