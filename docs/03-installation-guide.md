# 3. Installation Guide

This chapter explains how to install QA Dashboard in Odoo 19, both from the
Apps menu and from the command line, and how to verify that the installation
worked.

> **Before you start:** back up the database and the Odoo filestore. Installation
> adds tables, menus, groups and scheduled actions. A backup is the fastest way
> to recover from an unexpected conflict.

## 3.1 Prerequisites

1. Odoo 19.0 is installed and running.
2. The module folder `qa_dashboard` is inside an addons path that Odoo reads.
3. The Python libraries from [System Requirements](02-system-requirements.md)
   are installed in the Odoo virtualenv.
4. You can log in as an administrator (`base.user_admin` or a user with
   Settings access).
5. The database is backed up.

Typical layout:

```text
/home/mirinfo/misl_proj/odoo/odoo19/
├── community/            # Odoo source + venv
├── odoo.conf             # Odoo configuration
└── custom/mehedi/
    └── qa_dashboard/     # this module
```

Confirm that the parent folder of `qa_dashboard` is in `addons_path` in
`odoo.conf`. Example:

```ini
addons_path = /home/mirinfo/misl_proj/odoo/odoo19/community/addons,/home/mirinfo/misl_proj/odoo/odoo19/custom
```

## 3.2 Install from the Apps menu (recommended for first-time users)

1. Log in to Odoo as an administrator.
2. Open **Apps**.
3. Click **Update Apps List**.
   - If the button is not visible, enable developer mode: **Settings →
     General Settings → Developer Tools → Activate the developer mode**.
4. Remove the default **Apps** filter if necessary and search for
   `QA Dashboard`.
5. Open the **QA Dashboard** card and click **Install**.
6. Wait until the installation finishes. Odoo reloads the page.
7. The **QA Dashboard** application icon appears in the application switcher.

The module is an Odoo application, so it also appears as a top-level menu entry
after installation.

## 3.3 Install from the command line

Use this method for scripted deployments, CI, or when the Apps menu is not
available.

### Install into an existing database

```bash
cd /home/mirinfo/misl_proj/odoo/odoo19/community
./venv/bin/python odoo-bin \
  -c /home/mirinfo/misl_proj/odoo/odoo19/odoo.conf \
  -d YOUR_DATABASE \
  -i qa_dashboard \
  --stop-after-init
```

Then restart the Odoo service (or start Odoo again if you run it manually).

### Install into a new database with demo data

```bash
cd /home/mirinfo/misl_proj/odoo/odoo19/community
./venv/bin/python odoo-bin \
  -c /home/mirinfo/misl_proj/odoo/odoo19/odoo.conf \
  -d qa_dashboard_demo \
  -i qa_dashboard \
  --stop-after-init
```

Odoo loads demo data by default when it creates a new database. Add
`--without-demo=all` to skip demo data.

### Upgrade an existing installation

```bash
cd /home/mirinfo/misl_proj/odoo/odoo19/community
./venv/bin/python odoo-bin \
  -c /home/mirinfo/misl_proj/odoo/odoo19/odoo.conf \
  -d YOUR_DATABASE \
  -u qa_dashboard \
  --stop-after-init
```

Upgrading reloads XML data, security rules and assets. It does **not** remove
business records.

## 3.4 What happens during installation

| Step | Result |
|---|---|
| Module records are created | App entry, menus, actions, views, reports |
| Security is loaded | Six QA groups, ACLs and record rules |
| Sequences are created | `RUN/YYYY/00001`, `BUG/YYYY/00001`, `REV/YYYY/00001` |
| Scheduled actions are created | Worker offline check, scheduled reports, artifact cleanup |
| Mail templates are created | QA Review Request, QA Bug Assigned |
| Assets are registered | Dashboard JS, XML template and SCSS in `web.assets_backend` |
| Post-install hook runs | The default administrator receives **QA Administrator** if not already a member |
| Demo data (optional) | Two demo projects and related test assets |

The post-install hook only touches `base.user_admin` and only adds the group; it
never removes manually assigned roles.

## 3.5 Demo data

When the database is created with demo data, the module adds a small but
realistic data set:

| Record | Demo content |
|---|---|
| Team | Aurora Quality Guild |
| Projects | Aurora Commerce Platform (`DEMO-ECOM`), Aurora Mobile Companion (`DEMO-MOBILE`) |
| Websites | Aurora Storefront, Aurora Back Office |
| Environments | Staging (default), UAT |
| Modules | Product Catalogue, Checkout, Customer Account |
| Tags | smoke, regression, payment |
| Suites | Storefront Smoke Suite, Checkout Regression Suite |
| Requirements | Catalogue search, guest checkout, secure sign-in |
| Test cases | 5 cases with 9 steps |
| Test data | Valid customer credentials |
| Run | 1 completed demo run with 3 results |
| Bugs | 3 demo bugs (including a duplicate) |

Demo records are useful for training. Do not use them as production data.

## 3.6 Post-installation verification

Perform these checks in order.

### 1. Menu and application

- The application switcher shows **QA Dashboard**.
- The root menu contains **Overview**, **Projects**, **Test Management**,
  **Test Execution**, **QA Reviews**, **Defect Management**, **Automation**,
  **Integrations**, **Reports**, **Team Management**, and — for
  administrators — **Configuration** and **Audit Logs**.

### 2. Dashboard loads

1. Open `QA Dashboard > Overview`.
2. The **Quality Command Centre** header appears.
3. KPI cards show numbers or `0` (not an error).
4. If demo data is loaded, recent executions and charts show data.

If the dashboard shows an Owl error instead, see
[Troubleshooting](16-troubleshooting.md#162-dashboard-does-not-load).

### 3. Administrator access

1. Open **Settings → Users & Companies → Users**.
2. Open your administrator user.
3. Under **Other** or the QA section, confirm **QA Administrator** is assigned.

### 4. Settings screen

1. Open `QA Dashboard > Configuration > Settings`.
2. The QA Settings form shows blocks: Quality Workflow, Execution, Storage and
   Dashboard, Optional AI Assistance, Public URL.

### 5. Sequences

Create a test run in a scratch project and confirm that its reference looks like
`RUN/2026/00001` (the year is the current year).

### 6. Scheduled actions

1. Enable developer mode.
2. Open **Settings → Technical → Automation → Scheduled Actions**.
3. Search for `QA:` and confirm three jobs:
   - `QA: Mark stale automation workers offline` (every 5 minutes)
   - `QA: Generate scheduled reports` (hourly)
   - `QA: Clean expired artifacts` (daily)

### 7. Automated test suite (developers)

Run the module test suite:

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

Expected result:

```text
0 failed, 0 error(s) of 94 tests
```

The reference run for this documentation produced exactly that result.

## 3.7 Database considerations

- **Do not copy only the database** when moving an installation. Copy the
  filestore too: artifacts, attachments, report files and import error files are
  stored there.
- Sequences are company-independent (`company_id = False`). References are
  unique per company through model constraints where defined (bug reference,
  worker code, idempotency key).
- The audit log is append-only in the user interface (read-only ACL). It grows
  over time; archive or purge it according to your retention policy.
- Scheduled reports store generated files as attachments. Plan filestore
  cleanup.
- Uninstalling the module removes its tables and data. Export anything you need
  first.

## 3.8 Uninstall

1. Back up the database and filestore.
2. Log in as an administrator.
3. Open **Apps**, remove the **Installed** filter, search `QA Dashboard`, open
   the card and click **Uninstall**.
4. Confirm.

Effects:

- QA menus, actions, views and reports disappear.
- QA tables and their data are dropped.
- QA groups and rules are removed.
- Worker tokens stop working; stop the worker service first.
- Integrations and webhooks stop; disable external callers first.

## 3.9 Docker and production deployment

The repository contains `docker-compose.yml`, `docker/odoo.conf` and
`DEPLOYMENT.md`. Use them as a reference for containerised deployment. The
module itself has no Docker-specific requirement. In production:

- keep `QA_WORKER_ALLOW_PRIVATE_HOSTS=false`;
- serve Odoo over HTTPS;
- protect the worker token;
- configure SMTP for scheduled reports;
- run Odoo with the standard multi-worker setup only after checking that the
  worker claim query (`FOR UPDATE SKIP LOCKED`) behaves as expected in your
  database.

## 3.10 Next step

Continue with [Initial Configuration](04-initial-configuration.md) to create your
first project and test assets.
