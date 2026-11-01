# 15. Administrator Guide

This chapter is for the **QA Administrator** and for Odoo system administrators
who operate the module.

## 15.1 Administrator responsibilities

| Area | Responsibility |
|---|---|
| Users and roles | Assign QA groups, keep at least two QA leads |
| Companies | Create projects in the right company; verify record rules |
| Settings | Maintain QA Settings and understand which are wired |
| Automation | Register workers, rotate tokens, monitor health |
| Integrations | Configure and test Jira, Slack, GitHub, GitLab, webhooks |
| Scheduled actions | Monitor crons and fix failures |
| Storage | Watch artifact growth and database size |
| Reporting | Configure SMTP and scheduled reports |
| Security | Review audit logs and overrides |
| Upgrades | Test upgrades and run the test suite |

## 15.2 Users and roles

### Assigning a role

1. **Settings → Users & Companies → Users**.
2. Open the user.
3. In the **Quality Assurance** section, select the group(s).
4. Save.

> **Screenshot placeholder — `screenshots/15-02-users-groups.png`**
> Open a user form in **Settings → Users & Companies → Users** and scroll to the
> **Quality Assurance** group section with at least one group selected. Blur the
> user's personal data. Caption: “Assigning QA roles to a user.”

### Role checklist

| Check | Why |
|---|---|
| At least two **QA Team Lead** users per active project | Independent review requires a second lead |
| Every project has a **QA Lead** | Run review submission needs one |
| Developers have **Developer** or **QA Engineer** | Developer can edit bugs but not delete them |
| Automation staff have **Automation Engineer** | Needed to read workers |
| Only trusted users have **QA Administrator** | Can generate tokens and edit integrations |
| Viewers have no write groups | Read-only access |

### Removing a role

Remove the group from the user. Existing records are unaffected, but the user
loses the related menu and actions immediately.

## 15.3 Multi-company administration

### How company isolation works

Every company-scoped QA model has a global record rule:

```text
company_id in company_ids
```

`company_ids` is the set of companies enabled for the current user in the
company switcher.

### Rules for administrators

1. Create each project in the correct company. The project's company is derived
   from `company_id` on the project record and is propagated to related records.
2. Never move records between companies by direct SQL.
3. A user who needs records from two companies must have both companies enabled
   in their allowed companies.
4. Sequences are shared, but references are unique per company where
   constraints exist.
5. Scheduled reports are company-scoped. Create one report per company if each
   company needs its own schedule and recipients.

### Verifying isolation

1. Create two companies.
2. Create one project per company.
3. Log in as a user with only company A enabled.
4. Confirm that only company A's project appears.

## 15.4 Settings administration

`QA Dashboard > Configuration > Settings`

| Setting | Verified behaviour | Administrator action |
|---|---|---|
| Test Case Review | Returns approved cases to In Review after content changes | Keep on |
| Independent Review | Prevents self-review when another lead exists | Keep on and ensure two leads |
| Default Timeout | Stored but not read by run creation | Do not rely on it |
| Worker Poll Interval | Returned to registering workers | Tune for load |
| Artifact Retention | Cron deletes artifacts with an expired `retention_until` only | Ensure retention dates are set |
| Dashboard Refresh | Stored but not read by the dashboard | Use the on-screen selector |
| Enable AI Features | No verified gating | Leave off |
| Public Odoo URL | Stored for documentation | Set the HTTPS base URL |

Full details: [Initial Configuration](04-initial-configuration.md).

## 15.5 Automation worker administration

### Registering a worker

1. `QA Dashboard > Automation > Automation Workers > New`.
2. Enter a unique **Code** (unique per company).
3. Set **Frameworks** (comma-separated, e.g. `playwright`).
4. Set **Max concurrency**.
5. Save.
6. Click **Generate New Token** and copy the token immediately.

> **Important:** a token hash is created automatically when the worker record is
> created, but that first token is never displayed. Always click **Generate New
> Token** to obtain a token you can copy. Generating a new token invalidates the
> previous one.

### Deploying the worker

```bash
cd qa_automation_worker
python3.12 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
playwright install --with-deps chromium

export QA_ODOO_URL="https://odoo.example.com"
export QA_WORKER_TOKEN="<token from Odoo>"
export QA_WORKER_ALLOW_PRIVATE_HOSTS="false"
python -m worker
```

### Monitoring

| Signal | Meaning | Action |
|---|---|---|
| State Online | Heartbeat received recently | None |
| State Busy | Executing a job | None |
| State Offline with recent `last_seen` | Worker stopped | Restart it |
| State Offline for hours | Worker down | Check the service and logs |
| Active jobs stuck | Job crashed | Cancel the run and investigate |
| Frequent token errors | Token rotated or wrong | Generate and redeploy |

The cron **QA: Mark stale automation workers offline** runs every 5 minutes and
marks Online/Busy workers Offline when `last_seen` is older than 5 minutes.

### Token rotation

1. Open the worker.
2. Click **Generate New Token**.
3. Copy the new token.
4. Update the worker environment and restart it.
5. Confirm the worker returns Online.

Rotating invalidates the old token immediately.

## 15.6 Integrations administration

### Jira

1. `Integrations > Jira > New`.
2. Base URL, username, API token, project key, issue type.
3. Save and click **Test Connection**.
4. Use **Create Jira Issue** on a bug to test end to end.

### Slack

1. `Integrations > Slack > New`.
2. Webhook URL and channel label.
3. Save and click **Test Connection**.

Note: no verified automatic Slack message path exists. Use the integration
record and logs for manual or custom sending.

### GitHub / GitLab

1. `Integrations > GitHub` or `GitLab > New`.
2. API/repository URL and token.
3. Save and click **Test Connection**.
4. Configure the provider to call
   `/qa/webhook/git/<provider>/<integration_id>` with the shared secret.

### Webhooks

1. `Integrations > Webhooks > New`.
2. Direction: incoming or outgoing.
3. For outgoing: public target URL, secret, event types (`run.completed` is the
   only verified automatic event).
4. For incoming: secret only; distribute the URL `/qa/webhook/<id>`.
5. Save and, for outgoing, click **Send Test Delivery**.

### AI providers

`Integrations > AI Providers` is configuration only. No verified code path uses
it to modify records. Keep **Enable AI Features** off unless a custom
implementation uses it.

## 15.7 Scheduled actions

> **Screenshot placeholder — `screenshots/15-01-scheduled-actions.png`**
> Enable developer mode and open **Settings → Technical → Automation →
> Scheduled Actions**, then search `QA:`. Capture the three QA jobs with their
> intervals and last-run information. Caption: “QA scheduled actions.”

Enable developer mode, then open **Settings → Technical → Automation →
Scheduled Actions** and search `QA:`.

| Job | Interval | Function | What it does |
|---|---|---|---|
| QA: Mark stale automation workers offline | 5 minutes | `_cron_mark_offline` | Sets stale Online/Busy workers to Offline |
| QA: Generate scheduled reports | 1 hour | `_cron_generate_due` | Generates due reports and emails recipients |
| QA: Clean expired artifacts | 1 day | `_cron_clean_expired` | Deletes artifacts whose `retention_until` has passed |

### Monitoring crons

1. Open the scheduled action.
2. Check **Last Run** and **Next Execution**.
3. Open **Ir. Cron Log** (developer mode) to inspect failures.
4. Run manually with **Run Manually** to test.

### Common cron problems

| Problem | Cause | Fix |
|---|---|---|
| Reports never generated | Cron inactive or next_run in future | Activate the cron; clear `next_run` |
| Workers never marked offline | Cron inactive | Activate it |
| Artifacts never deleted | No `retention_until` set | Set retention on artifacts |
| Cron runs but errors | Missing library, bad record | Read the log and fix the record |

## 15.8 Storage and retention

### Where data lives

| Data | Location |
|---|---|
| Business records | PostgreSQL |
| Attachments and artifacts | Odoo filestore |
| Generated reports | Attachments (filestore) |
| Import error reports | Attachments (filestore) |

### Growth drivers

- Execution results and step executions (one row per case/step per run).
- Execution logs.
- Artifacts (up to 100 MB each).
- Audit logs.
- Generated report attachments.
- Import history.

### Retention recommendations

| Data | Suggested policy |
|---|---|
| Artifacts (screenshots/videos) | 30–90 days |
| Execution logs | 90 days |
| Step executions | Keep with results |
| Audit logs | 1–7 years depending on compliance |
| Generated reports | Keep the latest per report; archive older |
| Import history | 1 year |

Because artifact retention is not set automatically, either:

- set `retention_until` from a server action or customisation, or
- clean artifacts manually on a schedule.

### Backups

Back up both:

1. the PostgreSQL database;
2. the Odoo filestore directory.

A database-only restore loses artifacts, attachments and generated reports.

## 15.9 Security administration

### Reviewing access

| Check | How |
|---|---|
| Who has QA Administrator | Settings → Users, filter by group |
| Who can approve | Users with QA Team Lead |
| Who can generate tokens | Users with QA Administrator |
| Project visibility | Project → Members |
| Record-rule exceptions | Understand the models without membership rules (teams, tags, test data, import history, script generation) |

### Reviewing audit logs

1. `QA Dashboard > Audit Logs`.
2. Filter by operation `override`, `import`, `export` or `status_change`.
3. Investigate unexpected entries.

### Security configuration

- Keep `QA_WORKER_ALLOW_PRIVATE_HOSTS=false` in production.
- Serve Odoo over HTTPS.
- Protect worker tokens like passwords.
- Restrict the **Bulk Operation** wizard if state changes must follow approvals.
- Do not store production secrets in test data records; **Sensitive** masks
  display only, it does not encrypt.

## 15.10 Upgrades

### Before upgrading

1. Back up the database and filestore.
2. Read `CHANGELOG`/release notes for the new version.
3. Test on a copy of production.
4. Run the module test suite.

### Upgrade command

```bash
cd /home/mirinfo/misl_proj/odoo/odoo19/community
./venv/bin/python odoo-bin \
  -c /home/mirinfo/misl_proj/odoo/odoo19/odoo.conf \
  -d YOUR_DATABASE \
  -u qa_dashboard \
  --stop-after-init
```

### After upgrading

1. Restart the Odoo service.
2. Open the dashboard and confirm it loads.
3. Confirm workers reconnect.
4. Run one manual and one automated run.
5. Generate one report.
6. Check the scheduled actions.

### Test suite

```bash
cd /home/mirinfo/misl_proj/odoo/odoo19/community
./venv/bin/python odoo-bin \
  -c /home/mirinfo/misl_proj/odoo/odoo19/odoo.conf \
  -d qa_dashboard_test \
  -u qa_dashboard \
  --test-enable \
  --stop-after-init \
  --log-level=info
```

Expected: `0 failed, 0 error(s) of 94 tests`.

## 15.11 Monitoring checklist

Run these checks weekly:

| Check | Expected |
|---|---|
| Dashboard loads with data | No Owl or RPC error |
| Workers Online | All expected workers Online |
| Scheduled actions | All three active with recent runs |
| Failed cron runs | None, or investigated |
| Disk usage | Stable or growing as planned |
| Audit overrides | Reviewed and justified |
| Pending reviews | Reviewed within the target turnaround |
| Old artifacts | Retention policy applied |
| Integrations | Last status OK |

## 15.12 Performance tuning

| Area | Tuning |
|---|---|
| Dashboard | Encourage date filters and project selection |
| Reports | Prefer weekly over daily; prefer CSV/XLSX for large data |
| Worker poll interval | 5 s small teams, 10–30 s larger installations |
| Worker concurrency | Match CPU and browser capacity |
| Artifacts | Lower resolution/length in the worker; enforce retention |
| Database | Regular vacuum/analyse as per Odoo operations |
| Odoo workers | Do not run Playwright inside Odoo workers |

## 15.13 Disaster recovery

| Scenario | Recovery |
|---|---|
| Corrupted database | Restore the latest database backup |
| Lost filestore | Restore the filestore backup; artifacts and attachments return |
| Worker host lost | Rebuild the worker environment and redeploy the token |
| Integration token revoked | Update the integration record and retest |
| Accidental deletion | Restore from backup; there is no undo |
| Bad import | Delete the created cases by import time or restore a backup |

## 15.14 Related chapters

- [Installation Guide](03-installation-guide.md)
- [Initial Configuration](04-initial-configuration.md)
- [Roles and Permissions](05-user-roles-and-permissions.md)
- [Troubleshooting](16-troubleshooting.md)
- `../DEPLOYMENT.md` and `../SECURITY.md` at the repository root
