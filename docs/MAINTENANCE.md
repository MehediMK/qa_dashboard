# Documentation Maintenance

This guide explains how to keep the QA Dashboard documentation correct as the
module evolves.

## 1. Principles

1. **Source is the truth.** Document only behaviour that exists in the code.
2. **Mark uncertainty.** Use **Requires Verification** when a behaviour depends
   on a running instance, a browser, an external service or a configuration not
   wired in code.
3. **Do not regenerate everything.** Update only the affected chapter.
4. **Do not fabricate UI.** Screenshots are placeholders until captured from a
   real instance.
5. **Record changes.** Every documentation change gets a
   [CHANGELOG](CHANGELOG.md) entry.

## 2. When to update what

| Code change | Documentation to update |
|---|---|
| New or changed model field | `19-technical-reference.md`, affected feature in `08-feature-documentation.md` |
| New status or transition | `19-technical-reference.md`, `09-step-by-step-workflows.md`, `11-approval-workflow.md`, `08-feature-documentation.md` |
| New or changed HTTP route | `19-technical-reference.md` |
| New wizard or action | `08-feature-documentation.md`, `13-import-export-guide.md` if relevant, `07-menu-and-navigation.md` |
| New menu item | `07-menu-and-navigation.md` |
| New group or ACL change | `05-user-roles-and-permissions.md`, `19-technical-reference.md` |
| New record rule | `05-user-roles-and-permissions.md`, `19-technical-reference.md` |
| New setting | `04-initial-configuration.md`, `19-technical-reference.md`, `08-feature-documentation.md` (F24) |
| Setting becomes active or inactive | `04-initial-configuration.md` status table, `19-technical-reference.md` |
| New cron or sequence | `15-administrator-guide.md`, `19-technical-reference.md` |
| New report type | `12-reports-and-analytics.md`, `19-technical-reference.md` |
| New mail template | `14-notifications-and-activities.md` |
| Template becomes auto-sent | `14-notifications-and-activities.md`, `01-introduction.md`, `08-feature-documentation.md` |
| New webhook event dispatched | `14-notifications-and-activities.md`, `08-feature-documentation.md` (F18), `19-technical-reference.md` |
| New dependency or library | `02-system-requirements.md`, `19-technical-reference.md` |
| Security fix | `05-user-roles-and-permissions.md`, `15-administrator-guide.md`, `16-troubleshooting.md` |
| Performance change | `06-dashboard-guide.md`, `12-reports-and-analytics.md`, `18-best-practices.md` |
| Bug fix that changes a caveat | `COVERAGE_MATRIX.md`, the chapter that described the caveat |

## 3. Workflow for a documentation change

1. Identify the changed files and their direct dependencies only.
2. Read the affected chapter and the code it documents.
3. Edit only the affected sections.
4. Re-check cross-references (anchors and file links).
5. Update the coverage matrix if a feature status changed.
6. Add a CHANGELOG entry with date, version and summary.
7. Verify Markdown links and code blocks render.

## 4. Anchor and link rules

- Internal links use relative file names: `[Workflows](09-step-by-step-workflows.md)`.
- Section links use GitHub anchors: `#42-settings-reference`.
- Anchors are lower-case, spaces become hyphens, punctuation is removed.
- When renaming a heading, search the folder for links to its old anchor:

```bash
grep -rn "#old-anchor" docs/
```

- Keep the numbered file names stable. They are referenced from `README.md` and
  across chapters.

## 5. Screenshot maintenance

1. Never add a screenshot that was not captured from a real instance.
2. When capturing, follow the [Screenshot Checklist](screenshots/README.md).
3. Replace the whole placeholder block with a Markdown image.
4. Keep the caption as the alt text.
5. Re-check that no secret, token or personal data is visible.
6. Update the screenshot coverage numbers in
   [COVERAGE_MATRIX](COVERAGE_MATRIX.md).

## 6. Keeping the honesty rules

The documentation makes several claims that must stay true:

| Claim | Where | What to re-check |
|---|---|---|
| Five settings are partially implemented | 04, 19 | `grep` for each `qa_dashboard.*` parameter usage |
| Only `run.completed` is dispatched | 08, 14 | `grep "_dispatch_event("` |
| Mail templates are not auto-sent | 01, 08, 14 | `grep "send_mail\|template_id"` |
| Five models lack membership rules | 05 | Read `security/qa_security.xml` |
| Bulk bypasses approvals | 05, 13 | Read `wizard/bulk_operation.py` |
| Flaky card opens failed results | 06, 17 | Read `static/src/dashboard/dashboard.js` |
| Bug buttons are not group-restricted | 05 | Read `views/qa_bug_views.xml` and `models/qa_bug.py` |
| No native kanban/graph/pivot/calendar | 01, 07 | `grep -rn "<kanban\|<graph\|<pivot\|<calendar" views/` |

Re-run these checks whenever the corresponding area changes. If a claim becomes
false, update the chapter and the matrix.

## 7. Verification before publishing

Run the module test suite and record the exact result:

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

Then check:

- [ ] All internal links resolve.
- [ ] All anchors exist.
- [ ] No placeholder claims a feature works when it does not.
- [ ] Code blocks are fenced and labelled.
- [ ] Mermaid diagrams render (no syntax errors).
- [ ] The coverage matrix numbers still add up.
- [ ] The CHANGELOG has an entry for the change.

## 8. Style guide

| Element | Convention |
|---|---|
| Menu path | `QA Dashboard > Test Management > Test Cases` |
| Button | **Bold**, exact UI label |
| Field | **Bold** on first mention, `code` for technical names |
| Technical name | `code font` |
| Error message | *Italic* |
| Status | Capitalised as in the UI (In Review) or `code` when technical |
| File path | `code font` |
| Chapter reference | Relative link with the number |
| Uncertainty | **Requires Verification** |

### Heading levels

- `#` chapter title only.
- `##` major section (`## 4.2 Settings reference`).
- `###` subsection (`### 4.2.1 Test Case Review`).
- Do not skip levels.

## 9. Ownership

| Area | Suggested owner |
|---|---|
| 01–04 | Product / QA lead |
| 05–07 | QA administrator |
| 08–11 | QA lead and engineering |
| 12–14 | QA lead and administrator |
| 15–16 | Odoo administrator |
| 17–18 | QA lead |
| 19–20 | Engineering |
| Screenshots | Whoever has access to a running instance |

## 10. Related documents

- [README](README.md)
- [Coverage Matrix](COVERAGE_MATRIX.md)
- [Changelog](CHANGELOG.md)
- [Screenshot Checklist](screenshots/README.md)
- `../docs/AI_CONTEXT.md`
