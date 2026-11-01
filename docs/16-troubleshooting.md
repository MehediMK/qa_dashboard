# 16. Troubleshooting

This chapter is a symptom → cause → diagnosis → solution knowledge base. Each
entry reflects verified behaviour in the source code.

## 16.1 How to diagnose a problem

1. **Read the exact error message.** Odoo shows the business error text; it is
   usually precise.
2. **Check the user's group.** Most "missing button" issues are permission
   issues.
3. **Check the record state.** Most "button does nothing" issues are state
   issues.
4. **Check the Odoo log.** `~/.local/share/Odoo/log/odoo.log` or the configured
   log file.
5. **Check the browser console** for dashboard issues.
6. **Enable developer mode** to see technical menus, scheduled actions and
   server actions.

## 16.2 Dashboard does not load

| Symptom | Possible cause | Diagnosis | Solution |
|---|---|---|---|
| Blank area or spinner forever | RPC `/qa/api/dashboard` failing | Browser console → Network | Check the Odoo log for a traceback; verify the user is internal |
| Owl error message | Client action component failure | Browser console | Clear the asset cache: **Settings → Technical → Assets**, or restart Odoo after an upgrade |
| "Access Denied" | User is not an internal user or lacks QA access | Check the user's groups | Assign a QA group and an internal user type |
| KPIs all zero | No records, or filters exclude everything | Click **Clear** | Create data or clear filters |
| KPIs zero but records exist | Company mismatch | Check the company switcher | Switch to the correct company |
| Old data after a change | Auto refresh off | Click **Refresh** | Enable auto refresh if needed |
| Charts missing | No results in scope | Check results exist | Record results or clear filters |
| Error after upgrade | Stale assets | Odoo log | Restart Odoo and reload with cache cleared |

The dashboard is a client action backed by real ORM data. It never fabricates
values; zeros mean no matching records.

## 16.3 A run will not start

| Error message | Cause | Solution |
|---|---|---|
| *Select at least one test case or suite before starting.* | Empty selection | Add suites or cases |
| *Only draft or queued runs can be started.* | Run already running/finished | Create a new run or use Rerun Failed |
| *Automated runs must be executed by an automation worker.* | Automated run type with a non-manual framework | Use **Queue for Automation**, or change the type/framework |
| *Manual runs are started directly; switch the run type to automated.* | Queueing a manual run | Change run type to Automated |
| *Select an automation framework before queueing.* | Framework is Manual | Choose Playwright, Cypress, Selenium, Postman or k6 |
| *This run is already queued or running.* | Double queue | Wait for the worker |
| *All test results must be executed before completing the run.* | Not Run results remain | Execute every result first |
| *Finished runs cannot be cancelled.* | Cancel on a finished run | Nothing to cancel |

## 16.4 Results cannot be changed

| Symptom | Cause | Solution |
|---|---|---|
| *This execution is no longer running.* | Run is Completed, Failed or Cancelled | Create a rerun, or override as a lead |
| Pass/Fail buttons missing | No write access | Check the group |
| **Apply Override** missing | Not a QA Lead/Administrator | Ask a lead to override |
| *An override justification is required.* | Override reason empty | Fill the reason |
| Result status resets | Run was cancelled | Reopen by creating a new run |

## 16.5 Review actions are blocked

| Error message | Cause | Solution |
|---|---|---|
| *Only QA Leads and QA Administrators can decide reviews.* | Missing group | Assign QA Team Lead |
| *Only the assigned reviewer can decide this review.* | Another lead opened it | Ask the assigned reviewer, or use an administrator |
| *Resolve all blocking comments before approving.* | Blocking comment exists | Resolve or unmark the comment |
| *Only pending reviews can be approved.* | Review already decided | Open the correct review |
| *Describe the requested changes in the decision note.* | Empty note | Fill **Decision note** |
| *Describe the escalation reason in the decision note.* | Empty note | Fill **Decision note** |
| *An override justification is mandatory.* | Empty note | Fill **Decision note** |
| *Select the override outcome.* | No outcome | Choose Passed or Failed |
| *This review has already been decided.* | Override on approved/changes requested | Use the correct action |
| *Only finished runs can be submitted for review.* | Draft/queued/running run | Complete the run first |
| *This run already has a pending review.* | Duplicate submission | Decide the existing review |
| *No independent reviewer is available. Configure a QA Lead.* | No second lead | Set a QA lead or add another QA Team Lead |

## 16.6 Bug status buttons are missing

| Symptom | Cause | Solution |
|---|---|---|
| All transition buttons missing | No write access | Assign Developer, QA Engineer, QA Lead or Admin |
| **Close** missing | Status not Verified / Won't Fix / Duplicate | Follow the lifecycle |
| **Assign** missing | Status not Confirmed/Reopened | Click **Confirm** first |
| **Mark Fixed** missing | Status not In Progress | Click **Start Work** |
| *Select a developer before assigning the bug.* | Developer empty | Choose a developer |
| *Enter a resolution before marking the bug fixed.* | Resolution empty | Write a resolution |
| *Select the original bug before marking a duplicate.* | Duplicate Of empty | Choose the original bug |
| *The website does not belong to the selected project.* | Cross-project link | Fix the website/module/case |

## 16.7 Approval and versioning problems

| Symptom | Cause | Solution |
|---|---|---|
| **Approve** button missing | Not a lead, or wrong state | Check group and state |
| Case returned to In Review after edit | Test Case Review enabled | Re-approve, or disable the setting |
| No new version created | Current version not yet used in a result | Expected behaviour; a version is created only when needed |
| Version number skipped | Normal after multiple edits | Check the **Versions** tab |
| Approved content differs from executed content | Case edited without review | Enable Test Case Review and re-approve |

## 16.8 Automation worker problems

| Symptom | Cause | Solution |
|---|---|---|
| Worker stays Offline | Wrong URL, token or network | Check `QA_ODOO_URL`, token and firewall |
| `401` / unauthorised | Token rotated or wrong | Generate a new token and redeploy |
| Worker Online but no jobs | No queued runs, or framework mismatch | Queue a run with a supported framework |
| Run stays Queued | Worker not polling | Check worker logs and poll interval |
| Run stays Running | Worker crashed mid-job | Cancel the run and investigate the worker |
| *Artifact exceeds the 100 MB limit.* | Large file | Reduce screenshot/video size |
| *Artifact checksum mismatch.* | Corrupted upload | Retry the upload |
| *This job is owned by another worker.* | Two workers racing | Let the owner finish; check for duplicate workers |
| Worker blocks a private URL | SSRF guard | Use a public URL or set `QA_WORKER_ALLOW_PRIVATE_HOSTS` only in isolated dev |
| Playwright import error in Odoo | Installed in the wrong venv | Install Playwright only in the worker venv |

### Worker log checklist

1. Registration succeeds.
2. Heartbeat succeeds every poll.
3. Poll returns a job.
4. Browser launches.
5. Steps execute.
6. Results post with `2xx`.
7. Final callback received.

## 16.9 Health check fails

| Symptom | Cause | Solution |
|---|---|---|
| Health status Down | URL unreachable | Verify the URL from the Odoo server |
| Health status Down with "private" error | SSRF guard blocked the URL | Use a public URL |
| Health status Degraded | HTTP 4xx/5xx | Fix the target or accept degraded |
| Redirect causes Degraded | Redirects are not followed | Use the final URL |
| Check does nothing | Base URL empty | Fill the URL |
| `requests` import error | Library missing | `pip install requests` |
| Timeout | Target slower than 10 s | Investigate the target |

## 16.10 Integration test fails

| Symptom | Cause | Solution |
|---|---|---|
| Jira test fails | Wrong URL, credentials or project key | Verify credentials and URL |
| Slack test fails | Invalid webhook URL | Recreate the Slack webhook |
| GitHub/GitLab test fails | Expired token | Regenerate the token |
| "Unsafe URL" | SSRF guard | Use a public endpoint |
| Test OK but action fails | Missing project key or permission | Check the provider permissions |
| No log entry | Test not executed | Click **Test Connection** and check **Logs** |
| *Create Jira Issue* missing | Not a lead/admin, or Jira ID exists | Check group and the existing Jira ID |

## 16.11 Webhook delivery fails

| Symptom | Cause | Solution |
|---|---|---|
| State Error | Receiver returned 4xx/5xx | Read the delivery log |
| State Error with "Unsafe URL" | SSRF guard | Use a public URL |
| No delivery at all | Webhook inactive or event mismatch | Check **Active** and **Event types** |
| Receiver rejects signature | Secret mismatch or body modified | Verify HMAC-SHA256 over the raw body |
| Duplicate deliveries | Retries after a timeout | Make the receiver idempotent |
| Incoming webhook 404 | Wrong ID or direction | Check the webhook ID and set direction Incoming |
| Incoming webhook 403 | Signature mismatch | Recompute the signature |
| `run.trigger` does nothing | Manual run type or framework | Use an automated run |

## 16.12 Import and export problems

| Symptom | Cause | Solution |
|---|---|---|
| *Select a target project.* | No project | Select one |
| *A "name" or "title" column is required.* | Header not recognised | Rename the column or edit the mapping |
| *openpyxl is required to import XLSX files.* | Library missing | Install openpyxl |
| *Invalid JSON* | Malformed JSON | Validate the file |
| Duplicates not updated | Mode is Create only | Use Create or update by reference |
| Steps missing after import | Steps column not mapped | Map the steps column |
| Tags duplicated with different case | Case-sensitive matching | Normalise tag names before import |
| Export file empty | Date range/scope too narrow | Widen the range |
| PDF export fails | reportlab missing | Install reportlab |
| XLSX export fails | openpyxl missing | Install openpyxl |
| ZIP export missing files | Generation error for one format | Check the log; install missing libraries |

## 16.13 Reports and scheduled reports problems

| Symptom | Cause | Solution |
|---|---|---|
| *Unable to generate report: ...* | Data generation error | Read the message; check project and dates |
| State Error | Exception during generation | Fix the cause and click **Generate Report** again |
| Download missing | Not generated | Generate first |
| Scheduled report not sent | No recipients / SMTP down | Check recipients and outgoing mail |
| Report generated twice | Manual click plus cron | Expected; check **Last Generated** |
| Empty rows | Filters exclude data | Adjust dates/project |
| Slow generation | Large range | Narrow the range |

## 16.14 Settings have no effect

| Setting | Reality | What to do |
|---|---|---|
| Default Timeout | Not read by run creation | Set the timeout on the run |
| Artifact Retention | Only deletes artifacts with `retention_until` | Set retention dates |
| Dashboard Refresh | Not read by the dashboard | Use the on-screen selector |
| Enable AI Features | Not gated in code | Leave off |
| Public Odoo URL | Informational | Use it for documentation |
| Worker Poll Interval | Read at registration | Restart the worker to pick up a new value |
| Test Case Review | Works | — |
| Independent Review | Works | Ensure a second lead exists |

## 16.15 Access and visibility problems

| Symptom | Cause | Solution |
|---|---|---|
| A user sees no projects | Not a member, owner or QA lead | Add a membership |
| A user sees another project's tags/teams/test data | No membership rule on those models | Verified limitation; add rules if required |
| Menu visible but action denied | Menus are not permissions | Check the ACL/group |
| Cannot create a test case | Viewer or Developer group | Assign QA Engineer |
| Cannot delete a bug | Developer has no delete ACL | Use a QA Engineer or Lead |
| Cannot read workers | Not Automation Engineer/Lead/Admin | Assign the group |
| Cannot open Audit Logs | Not Lead/Admin | Assign the group |
| Cannot open Settings | Not QA Administrator or no Settings rights | Assign the group |

## 16.16 Performance problems

| Symptom | Cause | Solution |
|---|---|---|
| Dashboard slow | Large result history, no filters | Use date/project filters |
| Dashboard RPC timeout | Very large data set | Narrow filters; the trend is capped at 20,000 results |
| Run preparation slow | Many cases with many steps | Split runs by suite/module |
| Import slow | Thousands of rows | Split the file |
| Report slow | Large range | Narrow the range; use CSV |
| Database growth | Results, logs, artifacts | Apply retention and archive projects |

## 16.17 Getting support information

When reporting an issue, collect:

1. Module version (`19.0.1.0.0`) and Odoo version (19.0).
2. Exact error text and the screen.
3. User group.
4. Record reference (for example `RUN/2026/00042`).
5. Odoo log excerpt with the traceback.
6. Whether the issue reproduces on a clean database with demo data.
7. Test suite result: `0 failed, 0 error(s) of 94 tests`.

## 16.18 Related chapters

- [Administrator Guide](15-administrator-guide.md)
- [Feature Documentation](08-feature-documentation.md)
- [Workflows](09-step-by-step-workflows.md)
- [FAQ](17-frequently-asked-questions.md)
