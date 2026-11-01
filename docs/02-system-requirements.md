# 2. System Requirements

This chapter lists what must exist before QA Dashboard can be installed. The
module has no exotic infrastructure requirement: it runs inside a normal Odoo
19 server. The only optional extra service is the Playwright worker.

## 2.1 Summary

| Component | Requirement | Status |
|---|---|---|
| Odoo | 19.0 | Required |
| Odoo modules | `base`, `mail`, `web` | Required (installed by default) |
| Database | PostgreSQL supported by your Odoo 19 installation | Required |
| Python | The Python version used by your Odoo 19 virtualenv | Required |
| Python library `requests` | Used for health checks and integrations (tested with 2.31.0) | Required for those features |
| Python library `openpyxl` | Used for XLSX import and export (tested with 3.1.2) | Required for XLSX |
| Python library `reportlab` | Used for PDF report/export rendering (tested with 4.1.0) | Required for PDF exports |
| `wkhtmltopdf` | Used by Odoo for QWeb PDF reports (execution and defect reports) | Required for Print → PDF |
| SMTP server | Used to email scheduled reports | Optional |
| Web browser | Modern browser for the Odoo backend | Required for users |
| Playwright worker | Python 3.12 + Playwright + Chromium, separate environment | Optional (automation only) |

## 2.2 Odoo server

- **Version 19.0**. The manifest declares `19.0.1.0.0` and uses Odoo 19 APIs
  such as `models.Constraint`, `<chatter/>` and the OWL action service.
- The module is an **application** (`'application': True`), so it gets its own
  entry in the Apps menu and its own root menu.
- It depends only on `base`, `mail` and `web`. It does not require Odoo Project,
  CRM, Inventory, Helpdesk or any other business module.
- Compatibility with Odoo Enterprise-only features is **Requires
  Verification**. Only standard Community APIs are used.

## 2.3 Database

- A PostgreSQL database managed by Odoo. The module creates its own tables
  (`qa_*`) and does not alter core tables except through standard Odoo models.
- The database user must have normal Odoo privileges (create/alter tables,
  sequences, indexes).
- Multi-company use requires the standard Odoo multi-company setup.
- Demo data is loaded only when the database is created with demo data enabled.
  It creates two demo projects and related records; see
  [Installation](03-installation-guide.md#35-demo-data).

## 2.4 Python libraries

Install these in the **Odoo** virtualenv (not in the worker virtualenv):

```bash
# Example using the project virtualenv
cd /home/mirinfo/misl_proj/odoo/odoo19/community
./venv/bin/pip install "requests>=2.31,<3" openpyxl reportlab
```

| Library | Used by | Effect if missing |
|---|---|---|
| `requests` | Website/environment health checks, Jira/Slack/GitHub/GitLab connection tests | Health checks and integrations fail with an import or request error |
| `openpyxl` | XLSX import and XLSX report/export rendering | XLSX import shows “openpyxl is required to import XLSX files”; XLSX exports fail |
| `reportlab` | PDF rendering in the Report Center and Export Center | PDF report/export generation fails |
| `wkhtmltopdf` (system binary) | Odoo QWeb PDF reports (Print menu) | PDF printing of the execution and defect reports fails |

`openpyxl`, `reportlab` and `requests` are present in the project's reference
environment. Verify in your own environment:

```bash
cd /home/mirinfo/misl_proj/odoo/odoo19/community
./venv/bin/python -c "import requests, openpyxl, reportlab; print('ok')"
```

## 2.5 Browser

Users need a current browser supported by Odoo 19. The dashboard uses OWL,
CSS grid, native `<select>` and `<input type="date">` controls. No browser
plugin is required.

## 2.6 Network access

| Direction | Purpose | Notes |
|---|---|---|
| Users → Odoo | Normal backend access | HTTPS recommended |
| Odoo → website/environment URLs | Health checks | Public HTTP/HTTPS only by default |
| Odoo → Jira/Slack/GitHub/GitLab | Integration tests and issue creation | Public HTTP/HTTPS only by default |
| Odoo → SMTP | Scheduled report emails | Standard Odoo mail configuration |
| Worker → Odoo | Register, heartbeat, poll, result, log, artifact | Token header `X-QA-Worker-Token` |
| Odoo → external webhook target | Outgoing webhook delivery | HMAC-SHA256 signature |
| External system → Odoo | Incoming webhooks | HMAC-SHA256 signature over the raw body |

The Odoo-side URL guard blocks loopback, private, link-local, reserved and cloud
metadata addresses. URLs containing credentials are rejected. Plan integrations
accordingly: a staging site on `http://192.168.x.x` or `http://localhost` will
be rejected by health checks and integration tests unless the code is changed
(which is outside the scope of this documentation).

## 2.7 Playwright worker requirements (optional)

Only needed for automated runs:

- Python **3.12** (the provided Docker image uses `python:3.12-slim`).
- `playwright>=1.45,<2` and `requests>=2.31,<3` from
  `qa_automation_worker/requirements.txt`.
- Chromium installed with `playwright install --with-deps chromium`.
- Network access to Odoo and to the applications under test.
- A worker record and token generated in Odoo.
- A **separate** virtualenv. Playwright must never be installed in the Odoo
  virtualenv.

```bash
cd /home/mirinfo/misl_proj/odoo/odoo19/custom/mehedi/qa_dashboard/qa_automation_worker
python3.12 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
playwright install --with-deps chromium
```

See `qa_automation_worker/README.md` for the full worker guide.

## 2.8 Disk and performance considerations

- Each artifact (screenshot, video, trace, log, report) can be up to **100 MB**;
  larger uploads are rejected.
- Execution results, step executions and logs grow with every run. Plan database
  growth and archival.
- Dashboard queries load at most **20,000 results** for the trend chart and use
  grouped reads for the other widgets.
- Report exports and imports run synchronously in the Odoo worker; very large
  files increase request time.
- Scheduled jobs run hourly (reports) and daily (artifact cleanup); see
  [Administrator Guide](15-administrator-guide.md#157-scheduled-actions).

## 2.9 Minimum recommended setup

For a small team:

- 1 Odoo 19 server with 2 CPU / 4 GB RAM (more for large databases).
- PostgreSQL on the same host or a managed service.
- 20 GB free disk for Odoo, database and artifacts.
- SMTP configured if scheduled reports must be emailed.
- One worker container or virtualenv if automation is used.

These are recommendations, not enforced limits. Size according to your test
volume.
