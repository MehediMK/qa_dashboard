# Installation Guide

This guide covers installing, upgrading and removing **QA Dashboard** on an
existing Odoo 19 server. For a container-based deployment, see
[DEPLOYMENT.md](DEPLOYMENT.md).

---

## 1. Prerequisites

| Component | Minimum | Recommended |
| --- | --- | --- |
| Odoo | 19.0 Community or Enterprise | 19.0 latest patch |
| PostgreSQL | 13 | 16 |
| Python | 3.10 | 3.12 |
| Disk | 200 MB for the addon and attachments | 5 GB+ for artifacts |
| Browser worker | optional | Docker with Playwright/Chromium |

The addon depends on `base`, `mail` and `web` only. No Python package outside
the Odoo requirements is needed to install the module. The worker has its own
dependencies and must not be installed into the Odoo virtualenv.

---

## 2. Place the addon in an addons path

The directory must be named exactly `qa_dashboard`.

```bash
# Example layout
/opt/odoo/custom-addons/
└── qa_dashboard/
    ├── __manifest__.py
    ├── models/
    ├── ...
```

Confirm the path is present in the Odoo configuration:

```ini
[options]
addons_path = /opt/odoo/odoo/addons,/opt/odoo/custom-addons
```

Check that Odoo can see the module:

```bash
odoo-bin -c /etc/odoo/odoo.conf --addons-path=/opt/odoo/custom-addons,/opt/odoo/odoo/addons --stop-after-init
```

The log should list `qa_dashboard` during the addons scan, or you can update the
apps list from the UI (**Apps → Update Apps List** with developer mode on).

---

## 3. Install the module

### Command line

```bash
odoo-bin -c /etc/odoo/odoo.conf -d your_db -i qa_dashboard --stop-after-init
```

### User interface

1. Enable developer mode (**Settings → Activate the developer mode**).
2. Open **Apps**, click **Update Apps List**.
3. Search for **QA Dashboard**.
4. Click **Activate**.

### What installation does

- Creates all `qa.*` tables and constraints.
- Loads six security groups and their record rules.
- Loads sequences, mail templates and three cron jobs.
- Loads views, menus, wizards and report templates.
- Runs `post_init_hook`, which grants the **QA Administrator** group to the
  default administrator (`base.user_admin`) if it is not already assigned.
  This makes the app usable immediately without editing XML security data.

The cron jobs are:

| Job | Interval | Purpose |
| --- | --- | --- |
| Mark stale automation workers offline | 5 minutes | Worker liveness |
| Generate scheduled reports | 1 hour | Due report generation |
| Clean expired artifacts | 1 day | Retention enforcement |

---

## 4. Demo data (optional)

Demo data is only loaded when explicitly requested. It is useful for evaluating
the dashboard and reports.

```bash
odoo-bin -c /etc/odoo/odoo.conf -d your_db -i qa_dashboard \
    --with-demo --stop-after-init
```

Demo records created:

| Model | Count |
| --- | --- |
| Projects | 2 |
| Websites | 2 |
| Environments | 2 |
| Modules | 3 |
| Suites | 2 |
| Test cases | 5 |
| Test steps | 9 |
| Test runs | 1 |
| Results | 3 |
| Bugs | 3 |
| Requirements | 3 |

Demo data is marked `noupdate="1"`, so upgrades do not overwrite edits you make
to it. Remove it before going live if you do not want example records.

---

## 5. Post-installation configuration

Open **QA Dashboard → Configuration → Settings**.

| Setting | Default | Meaning |
| --- | --- | --- |
| Require review on change | off | Force a review when an approved case changes |
| Require independent review | off | Reviewer must differ from the executor |
| Default execution timeout | 300 s | Fallback timeout for runs |
| Artifact retention | 30 days | Age after which artifacts are deleted |
| Worker poll interval | 5 s | Suggested poll interval returned to workers |
| Dashboard refresh | 60 s | Auto-refresh interval in the OWL dashboard |
| AI enabled | off | Enables AI provider configuration |
| Webhook public URL | empty | Base URL used when displaying webhook endpoints |

Then:

1. Create at least one **Project**.
2. Add **Websites** and **Environments** (the environment base URL is used by
   script generation and automation).
3. Add **Modules**, **Suites** and **Test Cases** with steps.
4. Assign users to the QA groups under **Settings → Users**.

---

## 6. Roles

| Group | Typical user | Capabilities |
| --- | --- | --- |
| Product Manager / Viewer | Stakeholders | Read-only access to member projects |
| QA Engineer | Testers | Create/edit cases, runs, results, bugs |
| QA Team Lead | QA leads | Approve cases, review runs, override results |
| Automation Engineer | Automation engineers | Manage automation runs and scripts |
| Developer | Developers | Read projects and work on assigned bugs |
| QA Administrator | QA managers | Full configuration, integrations, security |

Group hierarchy:

```
QA Administrator
├── QA Team Lead
│   └── QA Engineer
│       └── Viewer
└── Automation Engineer
    └── QA Engineer
        └── Viewer

Developer ── Viewer
```

A user needs an Odoo internal-user account. Portal users are not supported.

---

## 7. Upgrading

```bash
odoo-bin -c /etc/odoo/odoo.conf -d your_db -u qa_dashboard --stop-after-init
```

Upgrade notes:

- Security groups, rules and views are reloaded (`noupdate="0"`).
- Sequences, mail templates and cron jobs are `noupdate="1"` and are preserved.
- The post-install hook runs again but only adds the admin group when missing;
  it never removes manually assigned roles.
- Existing test case versions and results are preserved. New version snapshots
  are only created when content changes after approval or when a result already
  references the current version.

Always back up the database before upgrading:

```bash
pg_dump -Fc your_db > your_db_before_qa_upgrade.dump
```

---

## 8. Uninstalling

1. Remove or archive attachments if you need to keep evidence.
2. **Apps → QA Dashboard → Uninstall**.

Uninstalling drops the `qa.*` tables and their data. Attachments created by the
module (`ir.attachment` records) follow normal Odoo attachment cleanup rules.
Export anything you need first.

The worker container can be stopped and removed independently; it holds no
authoritative data.

---

## 9. Troubleshooting

### Module not listed

- Confirm the folder is named `qa_dashboard`.
- Confirm its parent directory is in `addons_path`.
- Restart Odoo, then update the apps list.
- Check the log for import errors; a syntax error prevents the module from
  appearing.

### `post_init_hook` not found

The module `__init__.py` must import it:

```python
from .hooks import post_init_hook
```

This is already present. If you copied only part of the addon, copy `hooks.py`
and `__init__.py` too.

### Permission denied after install

Only the default administrator receives the QA Administrator group
automatically. Grant the group to other users manually, or assign a role that
implies it.

### Dashboard shows zeros

- Confirm records exist and belong to the current company.
- Check the company switcher; the dashboard is company-scoped.
- Verify the user belongs to a QA group and to the project (viewers only see
  member projects).
- Open the browser console and check `/qa/api/dashboard` returns data.

### Worker cannot authenticate

- Generate a new token from the worker record; the old token is replaced.
- Ensure the token is passed as `QA_WORKER_TOKEN`.
- Check the worker is not **Disabled**.
- Confirm the Odoo URL is reachable from the worker container.

### Reports fail to generate

- Check the Odoo log for the traceback; the report record also stores
  `error_message`.
- Ensure `wkhtmltopdf` is installed for PDF output if you use PDF reports.
- Ensure the selected project belongs to the report company.

### Import rejects every row

- Confirm the file has a `name` column (and `code` where required).
- Check the delimiter; use the preview to inspect parsed columns.
- Review the generated error report for row-level reasons.
