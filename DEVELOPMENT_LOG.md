# Development Log

Chronological record of the implementation and verification of QA Dashboard for
Odoo 19. Times are local to the development host.

---

## 2026-10-30 — Foundation

### Skeleton and manifest

- Created the addon at
  `/home/mirinfo/misl_proj/odoo/odoo19/custom/mehedi/qa_dashboard`.
- Declared dependencies `base`, `mail`, `web`.
- Added `application=True`, version `19.0.1.0.0`, LGPL-3.
- Registered all data files, demo data, assets and the post-install hook.

### Models

- Implemented the domain in grouped files rather than one file per model:
  - `qa_project.py`: project, website, environment, module, team, member.
  - `qa_test_case.py`: tag, suite, case, step, test data, version.
  - `qa_test_run.py`: run, result, step execution, log, worker, artifact.
  - `qa_review.py`: review, comment, history.
  - `qa_bug.py`: bug, comment.
  - `qa_requirement.py`: requirement and coverage.
  - `qa_report.py`: report, import history, script generation.
  - `qa_integration.py`: integration, webhook, AI config and logs.
  - `qa_audit.py`: audit log.
  - `qa_mixin.py`: audit and project-scope mixins.
- Added sequences, constraints, computed fields and lifecycle methods.

### Services and controllers

- Added dashboard, export, execution, script generation, Jira, Slack and URL
  guard services.
- Added worker/dashboard API, webhook and utility controllers.
- Added import, export and bulk-operation wizards.
- Added views, menus, QWeb reports, mail templates and cron data.

### Initial Odoo 19 compatibility pass

Confirmed and applied:

- `models.Constraint` instead of `_sql_constraints`.
- `<list>` views instead of `<tree>`.
- `_read_group` instead of `read_group`.
- `res.groups.privilege` with `privilege_id`.
- No `numbercall`/`doall` on `ir.cron`.
- No `expand`/`string` attributes on search `<group>`.
- One2many is not copied by default; set `copy=True` explicitly.
- `request.make_json_response` for HTTP responses.
- `request.env(user=SUPERUSER_ID, su=True)` for service calls.
- `readonly=False` on mutating HTTP routes.
- Admin QA role granted by `post_init_hook`.

---

## 2026-10-31 — Verification and fixes

### Fresh install failure and fix

The first fresh install failed because `__init__.py` did not import the hook:

```
AttributeError / missing post_init_hook
```

Fixed by adding:

```python
from .hooks import post_init_hook
```

A second fresh install into `qa_dashboard_verify` with `--with-demo` succeeded.

### Demo dataset

Created `demo/demo_data.xml` with real records and verified counts:

| Model | Count |
| --- | --- |
| Projects | 2 |
| Websites | 2 |
| Environments | 2 |
| Modules | 3 |
| Suites | 2 |
| Test cases | 5 |
| Test steps | 9 |
| Runs | 1 |
| Results | 3 |
| Bugs | 3 |
| Requirements | 3 |

Demo dashboard values: projects 2 (1 when filtered), cases 5, pass rate 66.67%,
open bugs 2, critical bugs 1.

### Test suite and fixes

Ran the suite repeatedly and fixed each failure:

1. **Approval role tests** — in Odoo tests `self.env.user` is the superuser
   (uid 1), not `base.user_admin` (uid 2). Approval calls now use
   `.with_user(self.admin)`.
2. **Duplicate test case did not copy steps** — Odoo 19 One2many fields default
   to `copy=False`. Set `copy=True` on `step_ids` and `data_ids`.
3. **`last_result` search returned stale data** — replaced the ORM search with a
   `DISTINCT ON (case_id)` SQL query ordered by `write_date DESC, id DESC`, and
   added `env.flush_all()` before the query. Also handled string values
   correctly instead of iterating over characters.
4. **Report domain used an invalid field** — `qa.project` has no `project_id`
   field. Introduced a separate `project_domain` using `('id', '=', project.id)`
   for project-level reports.
5. **Queued run was not claimed** — pending ORM writes were invisible to the raw
   `FOR UPDATE SKIP LOCKED` query. Added `env.flush_all()` before the query.
6. **Worker and webhook routes used a read-only cursor** — Odoo 19 serves
   mutating HTTP routes with a read-only cursor unless `readonly=False` is
   declared, then retries on a read/write cursor. Added `readonly=False` to all
   worker and webhook POST routes.
7. **Dashboard HTTP test authenticated the wrong user** — tests now authenticate
   with `self.admin.login`.
8. **Script error status expectation** — `assertRaises` rolls back to a
   savepoint, so the status write before the exception is discarded. The test
   now expects `draft` and documents the behaviour.
9. **Tag order expectation** — tags are not guaranteed to preserve insertion
   order in the mapped result; the test compares sorted names.

Result:

```
0 failed, 0 error(s) of 94 tests
```

Test command:

```bash
cd /home/mirinfo/misl_proj/odoo/odoo19/community
./venv/bin/python odoo-bin \
  -c /home/mirinfo/misl_proj/odoo/odoo19/odoo.conf \
  -d qa_dashboard_test -u qa_dashboard \
  --test-enable --stop-after-init --log-level=info
```

### Shell verification on the fresh database

Ran an Odoo shell script against `qa_dashboard_verify`:

- **Reports:** all 10 types (`executive`, `project`, `execution`, `coverage`,
  `defect`, `regression`, `review`, `automation`, `team`, `traceability`)
  reached `state=generated`, produced an attachment and a non-zero row count.
- **Exports:** `csv`, `xlsx`, `json`, `pdf` and `zip` all produced files. The ZIP
  contained the expected datasets.
- **Import:** a CSV row created a case `VERIFY-001`, one step and the `verify`
  tag.
- **Script generation:** Playwright JS, Playwright TS, Cypress, Selenium Python,
  Selenium Java, Postman and k6 all reached `status=generated` with non-empty
  code.
- **Worker:** token issue and `authenticate(token)` succeeded; a wrong token was
  rejected.

### HTTP and asset verification

Started Odoo on port 8019 against `qa_dashboard_verify`:

| Check | Result |
| --- | --- |
| `GET /qa/health` | 200, module/version JSON |
| `GET /qa/api/version` | 200, module/Odoo versions |
| `POST /qa/api/dashboard` (authenticated) | 200, projects 2, cases 5, pass rate 66.67 |
| Backend JS bundle | 200, contains `qa_dashboard.dashboard` and "Quality Command Centre" |
| Backend CSS bundle | 200, contains `o_qa_dashboard` |

Removed a manifest asset glob (`static/src/components/**/*.js`) that matched no
files and produced a warning. Re-verified the asset bundle afterward.

The server was stopped and no process remains on port 8019.

### Worker package

Built `qa_automation_worker/`:

- `config.py`: environment configuration with validation.
- `client.py`: Odoo client with retries and auth errors.
- `runner.py`: Playwright execution, retries, artifacts, timeouts.
- `security.py`: SSRF guard.
- `main.py`: registration, heartbeat, polling, graceful shutdown.
- `Dockerfile`, `requirements.txt`, `.env.example`, `.dockerignore`.

Playwright is not installed in the Odoo virtualenv. This is intentional: the
worker runs in its own image, and Odoo never imports Playwright. Local browser
execution outside Docker is therefore not part of the Odoo test run.

### Docker and configuration

- Added `docker-compose.yml` with PostgreSQL, Odoo and worker services.
- Added `docker/odoo.conf`.
- Added root `.env.example`.
- Generated `static/description/icon.png`.

---

### Documentation and final re-verification

Wrote the complete documentation set: `README.md`, `INSTALLATION.md`,
`DEPLOYMENT.md`, `ARCHITECTURE.md`, `DATABASE_SCHEMA.md`,
`API_DOCUMENTATION.md`, `SECURITY.md`, `IMPLEMENTATION_PLAN.md`,
`DEVELOPMENT_LOG.md` and `qa_automation_worker/README.md`.

After the documentation and manifest asset-glob cleanup, the checks were run
again:

- Test suite: `0 failed, 0 error(s) of 94 tests`.
- Fresh install into a recreated `qa_dashboard_verify` with `--with-demo`:
  exit code 0, no warnings.
- Demo counts re-confirmed: 2 projects, 2 websites, 2 environments, 3 modules,
  2 suites, 5 cases, 9 steps, 1 run, 3 results, 3 bugs, 3 requirements.
- Dashboard KPIs re-confirmed: projects 1 (filtered), cases 5, pass rate 66.67,
  open bugs 2, critical bugs 1.
- Backend asset bundle re-confirmed: contains `qa_dashboard.dashboard`,
  "Quality Command Centre" and `o_qa_dashboard`.

---

## Final state

| Item | Status |
| --- | --- |
| Module install (fresh, with demo) | Passed |
| Automated tests | 0 failed, 0 error(s) of 94 tests |
| Reports | 10/10 |
| Exports | 5/5 |
| Import | Passed |
| Script generation | 7/7 |
| Worker auth | Passed |
| HTTP endpoints | Passed |
| Backend assets | Passed |
| Documentation | Complete |

### Known constraints

- Playwright execution requires the worker image or a dedicated Python
  environment; it is not installed in Odoo.
- PDF output depends on the host's `wkhtmltopdf` installation.
- AI provider records are configuration only; no automatic data egress.
- The bundled worker executes Playwright. Other frameworks are generated as
  scripts for external CI.

### Remaining tasks

No blocking implementation tasks remain. Optional future work is listed at the
end of [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md).

### Useful paths and commands

- Odoo venv: `/home/mirinfo/misl_proj/odoo/odoo19/community/venv/bin/python`
- Odoo binary: `/home/mirinfo/misl_proj/odoo/odoo19/community/odoo-bin`
- Config: `/home/mirinfo/misl_proj/odoo/odoo19/odoo.conf`
- Test DB: `qa_dashboard_test`
- Fresh verification DB: `qa_dashboard_verify`
- Test log: `/tmp/qa_tests.log`
- Fresh install log: `/tmp/qa_fresh_install.log`

Re-run tests:

```bash
cd /home/mirinfo/misl_proj/odoo/odoo19/community
./venv/bin/python odoo-bin \
  -c /home/mirinfo/misl_proj/odoo/odoo19/odoo.conf \
  -d qa_dashboard_test -u qa_dashboard \
  --test-enable --stop-after-init --log-level=info
```

Re-run a fresh install:

```bash
PGPASSWORD=password dropdb -h localhost -U misl_user --if-exists qa_dashboard_verify
PGPASSWORD=password createdb -h localhost -U misl_user qa_dashboard_verify
./venv/bin/python odoo-bin \
  -c /home/mirinfo/misl_proj/odoo/odoo19/odoo.conf \
  -d qa_dashboard_verify -i qa_dashboard --with-demo --stop-after-init
```
