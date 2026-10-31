# AGENTS.md

Guidance for AI agents working on the QA Dashboard Odoo addon.

## Read first

1. `docs/AI_CONTEXT.md` — concise, stable project context.
2. The specific documentation for the area you touch:
   - Architecture: `ARCHITECTURE.md`
   - Models/schema: `DATABASE_SCHEMA.md`
   - APIs: `API_DOCUMENTATION.md`
   - Security: `SECURITY.md`
   - Install/deploy: `INSTALLATION.md`, `DEPLOYMENT.md`
   - Worker: `qa_automation_worker/README.md`

Do not re-read the whole repository to update docs. Inspect the changed files
and their direct dependencies only.

## Non-negotiable invariants

- Odoo is the system of record. Never introduce mock data, fake metrics or
  frontend-only data paths.
- Playwright runs only in `qa_automation_worker/`. Odoo must never import or
  execute it in-process.
- Every company-scoped model keeps multi-company record rules. Project-scoped
  records keep membership rules with lead/admin overrides.
- Worker endpoints stay token-authenticated; inbound webhooks stay
  HMAC-SHA256 signed over the raw body.
- All saved/outbound URLs pass the SSRF guard. Keep
  `QA_WORKER_ALLOW_PRIVATE_HOSTS=false` in production.
- Mutating HTTP routes declare `readonly=False`.
- One2many fields that must duplicate lines declare `copy=True`.

## Verification

Use the project virtualenv and config:

```bash
cd /home/mirinfo/misl_proj/odoo/odoo19/community
./venv/bin/python odoo-bin -c /home/mirinfo/misl_proj/odoo/odoo19/odoo.conf \
  -d qa_dashboard_test -u qa_dashboard --test-enable --stop-after-init --log-level=info
```

Expected: `0 failed, 0 error(s) of 94 tests`. Report exact results; never claim
a check passed without running it.

## Documentation maintenance

- Update only sections affected by the change. Never regenerate all docs.
- Update `docs/AI_CONTEXT.md` only when essential, stable context changes.
- Do not document unverified assumptions as facts.
- If no lasting knowledge changed, leave documentation untouched and say so.
- Report: code files changed, docs updated and why, and knowledge preserved.
