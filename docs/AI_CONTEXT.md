# AI Context — QA Dashboard

Concise, stable context for AI-assisted work on this addon. Read this first.
Detailed material lives in the root documentation; do not duplicate it here.

## Project

- **Addon:** `qa_dashboard`, Odoo 19 Community/Enterprise.
- **Path:** `/home/mirinfo/misl_proj/odoo/odoo19/custom/mehedi/qa_dashboard`
- **Depends on:** `base`, `mail`, `web` only.
- **No Git repository** in this directory. Use file inspection, not `git diff`,
  to identify changes.

## Architecture invariants

- Odoo is the system of record. Dashboard, reports and exports must use real
  ORM/`_read_group` data; never add mock or frontend-only data paths.
- Browser automation runs in the separate `qa_automation_worker/` service.
  Odoo must never import or run Playwright in-process.
- Worker communication is pull-based, token-authenticated
  (`X-QA-Worker-Token`, SHA-256 hash at rest).
- Inbound webhooks use HMAC-SHA256 over the raw body.
- All outbound/saved URLs pass the SSRF guard (`services/url_guard.py`, plus the
  worker's `worker/security.py`).
- Multi-company rules apply globally; project membership rules apply to
  viewer/engineer roles, with lead/admin overrides.

## Odoo 19 gotchas already handled

- `models.Constraint` instead of `_sql_constraints`.
- `<list>` views, not `<tree>`.
- `_read_group`, not `read_group`.
- `res.groups.privilege` with `privilege_id`.
- `ir.cron` has no `numbercall`/`doall`.
- One2many is **not** copied by default; set `copy=True` where required.
- Mutating HTTP routes need `readonly=False`.
- Tests: `self.env.user` is superuser (uid 1); use `.with_user(...)` for role
  checks.
- `assertRaises` rolls back writes made before the exception (savepoint).

## Key files

- `models/qa_test_case.py` — case versioning, `last_result` search, step copy.
- `models/qa_test_run.py` — runs, results, workers, artifacts.
- `services/execution_service.py` — job payload, claim, callbacks, artifacts.
- `services/dashboard_service.py` — dashboard aggregations.
- `services/export_service.py` — report data and rendering.
- `controllers/api.py` — worker + dashboard endpoints.
- `controllers/webhook.py` — signed inbound webhooks.
- `qa_automation_worker/worker/` — config, client, runner, security, main.

## Documentation map

Root: `README.md`, `INSTALLATION.md`, `DEPLOYMENT.md`, `ARCHITECTURE.md`,
`DATABASE_SCHEMA.md`, `API_DOCUMENTATION.md`, `SECURITY.md`,
`IMPLEMENTATION_PLAN.md`, `DEVELOPMENT_LOG.md`.
Worker: `qa_automation_worker/README.md`.

## Verification

Environment:

- Odoo venv: `/home/mirinfo/misl_proj/odoo/odoo19/community/venv/bin/python`
- Odoo binary: `/home/mirinfo/misl_proj/odoo/odoo19/community/odoo-bin`
- Config: `/home/mirinfo/misl_proj/odoo/odoo19/odoo.conf`
- Test DB: `qa_dashboard_test`
- Fresh DB: `qa_dashboard_verify`

Test command:

```bash
cd /home/mirinfo/misl_proj/odoo/odoo19/community
./venv/bin/python odoo-bin -c /home/mirinfo/misl_proj/odoo/odoo19/odoo.conf \
  -d qa_dashboard_test -u qa_dashboard --test-enable --stop-after-init --log-level=info
```

Last verified: `0 failed, 0 error(s) of 94 tests`; fresh install with
`--with-demo` succeeded; dashboard/assets verified.

## Maintenance policy

- Update only the docs affected by a change; never regenerate the whole set.
- Update this file only when essential, stable context changes.
- Do not document unverified assumptions.
- Report which docs changed and why; if none, say so explicitly.
