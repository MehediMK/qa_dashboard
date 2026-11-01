# 17. Frequently Asked Questions

Every answer below is based on verified source behaviour. Where a feature is
partial or missing, the answer says so.

---

### 1. What is QA Dashboard?

An Odoo 19 application for managing quality assurance: projects, test assets,
manual and automated execution, reviews, defects, automation workers,
integrations and reporting. See [Introduction](01-introduction.md).

### 2. Does it require Odoo Enterprise?

No. It depends only on `base`, `mail` and `web`, which are standard Community
modules. Enterprise compatibility is **Requires Verification**, but only
standard APIs are used.

### 3. Does it replace Odoo Project or Helpdesk?

No. It has its own project, test case and bug models and does not depend on or
modify Odoo Project, Helpdesk or CRM.

### 4. Can I use it without the automation worker?

Yes. Manual testing, reviews, defect management, reports, imports and exports
all work without any worker. The worker is optional and only needed for
automated runs.

### 5. Where does Playwright run?

Only in `qa_automation_worker/`, a separate Python process. Odoo never imports
or executes Playwright in-process. Installing Playwright in the Odoo virtualenv
is not supported.

### 6. How do I install the module?

Through **Apps → Update Apps List → QA Dashboard → Install**, or from the
command line with `-i qa_dashboard`. See
[Installation Guide](03-installation-guide.md).

### 7. How many user roles are there?

Six groups: Product Manager / Viewer, QA Engineer, QA Team Lead, Automation
Engineer, Developer and QA Administrator. See
[Roles and Permissions](05-user-roles-and-permissions.md).

### 8. Who can approve a test case?

Only QA Team Lead and QA Administrator. The **Approve** button is hidden for
other groups and the server also checks the group.

### 9. Who can decide an execution review?

The assigned reviewer must be a QA Team Lead or QA Administrator. Other leads
cannot decide a review assigned to someone else; QA Administrators can decide
any review.

### 10. Why can't I submit a run for review?

Common causes:

- The run is not **Completed** or **Failed**.
- The run already has a pending review.
- There is no QA lead on the project.
- Independent review is enabled and no second lead exists.

See [Review actions are blocked](16-troubleshooting.md#165-review-actions-are-blocked).

### 11. What is the difference between a blocked and a skipped result?

**Blocked** means the test could not be executed because of an environment or
dependency problem. **Skipped** means it was intentionally not executed. Neither
counts in the pass-rate denominator.

### 12. How is the pass rate calculated?

`passed ÷ (passed + failed + flaky) × 100`. Not Run, Blocked and Skipped are
excluded. The same formula is used on runs, the dashboard and reports.

### 13. Why did my approved test case go back to In Review?

The **Test Case Review** setting is enabled (default) and the case content
changed. Approval must be repeated so the approved version matches what will be
executed. Disable the setting if you do not want this behaviour.

### 14. When is a new test case version created?

When content changes and the current version has already been used in a result.
If the current version has never been executed, it is updated in place. Duplicate
resets the version to 1.

### 15. Can I delete a test case that was executed?

Only if your group has delete rights (QA Engineer and above) and you accept that
the case's history is removed. In practice, archive or deprecate cases instead so
historical results remain meaningful.

### 16. Does the module send emails automatically?

Only scheduled Report Center emails are sent automatically. The two installed
mail templates (QA Review Request, QA Bug Assigned) are **not** sent by the
current code. See
[Notifications and Activities](14-notifications-and-activities.md).

### 17. Which webhook events are sent automatically?

Only `run.completed`. The default event list also names `bug.created` and
`review.decided`, but no verified dispatch call exists for them.

### 18. How do I create a worker token?

Open the worker and click **Generate New Token**. The token is shown once; only
its SHA-256 hash is stored. A token hash is also created automatically when the
worker record is created, but that first token is not displayed.

### 19. Why does my worker stay Offline?

Check the Odoo URL, the token, network access and the worker log. The cron marks
workers Offline after 5 minutes without a heartbeat. See
[Automation worker problems](16-troubleshooting.md#168-automation-worker-problems).

### 20. Can two workers run the same job?

No. Job claiming uses `FOR UPDATE SKIP LOCKED`, and a worker can only post
results for jobs it owns.

### 21. Which formats can I import?

CSV, TSV (pasted), XLSX and JSON. XLSX requires `openpyxl`. A name/title column
is mandatory. See [Import and Export Guide](13-import-export-guide.md).

### 22. Which formats can I export?

CSV, XLSX, JSON, PDF and ZIP backup. PDF requires `reportlab`; XLSX requires
`openpyxl`.

### 23. Are the QA Settings all active?

No. Only **Test Case Review**, **Independent Review** and **Worker Poll
Interval** have verified runtime effects. The other settings are stored but not
consumed by the current code. See
[Initial Configuration](04-initial-configuration.md#42-settings-reference).

### 24. Is the AI provider feature functional?

The configuration record and **Test Connection** button exist, but no verified
code path uses an AI provider to generate tests, review results or modify
records. Treat it as configuration-only.

### 25. Does the dashboard use mock data?

No. It is a custom OWL client action backed by `/qa/api/dashboard`, which reads
real ORM records. Zeros mean there are no matching records.

### 26. Why does the Flaky card open failed results?

This is a verified UI inconsistency: the card shows the flaky count but its
drill-down filters `status = failed`. Use the **Flaky hotspots** widget or the
result list filter instead.

### 27. Can I use the module in multiple companies?

Yes. Every company-scoped model has a company record rule. Users only see
records from companies enabled for them. Projects must be created in the correct
company.

### 28. Why can a user see tags or teams from a project they are not a member of?

Five models have **no record rules at all**: `qa.team`, `qa.test.tag`,
`qa.test.data`, `qa.import.history` and `qa.script.generation`. They are limited
only by ACLs, so users can see these records across projects and companies. This
is a verified limitation. Add record rules if strict isolation is required.

### 29. Can a Developer close a bug?

Yes. Bug transition buttons are not restricted by group, and the Developer ACL
includes write and create. If only QA should verify fixes, enforce it by process
or customise the security rules.

### 30. Can bulk operations bypass approvals?

Yes. The **Bulk Operation** wizard writes states directly and does not run the
approval or bug-transition checks. Restrict its use or customise it if that is
not acceptable.

### 31. How do I print a test execution report?

Open a test run and use **Print → QA Test Execution Report**. This is a QWeb PDF
and requires `wkhtmltopdf` on the Odoo host.

### 32. How do I schedule a report?

Create a report in the Report Center, choose Daily, Weekly or Monthly, add
recipients, and save. The hourly cron generates and emails it when due.

### 33. Why is my scheduled report not emailed?

Check that recipients are filled, the outgoing mail server works, and the report
generated successfully. A generation failure sets the state to Error.

### 34. What happens to artifacts after 90 days?

Nothing automatically unless the artifact has a `retention_until` date. The daily
cron deletes only artifacts whose retention date has passed. The retention
setting itself is not applied during upload.

### 35. Where are artifacts stored?

In the Odoo filestore as attachments. Back up the filestore with the database.

### 36. How do I know who overrode a result?

Open **Audit Logs** and filter operation **Override**. The result form also shows
**Original Status**, **Override By**, **Override Date** and the reason.

### 37. Can I undo a deletion?

No general undo exists. Restore from a database and filestore backup.

### 38. How do I upgrade safely?

Back up, test on a copy, run `-u qa_dashboard`, run the test suite, then verify
the dashboard, workers, reports and scheduled actions.

### 39. What is the expected test suite result?

`0 failed, 0 error(s) of 94 tests` on the project reference environment.

### 40. Where can I find exact field and route names?

See [Technical Reference](19-technical-reference.md) and the repository root
documents `../DATABASE_SCHEMA.md` and `../API_DOCUMENTATION.md`.

---

## 17.1 Still stuck?

1. Read [Troubleshooting](16-troubleshooting.md).
2. Reproduce on a demo database.
3. Collect the log traceback and the record reference.
4. Report with the module version `19.0.1.0.0`.

## 17.2 Related chapters

- [Troubleshooting](16-troubleshooting.md)
- [Best Practices](18-best-practices.md)
- [Glossary](20-glossary.md)
