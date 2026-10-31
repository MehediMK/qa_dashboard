# Security

This document describes the security model of QA Dashboard: roles, record
rules, multi-company isolation, worker and webhook authentication, SSRF
protection, secret handling, audit trails and known limitations.

---

## 1. Principles

1. **Least privilege.** Six role groups map to real responsibilities.
2. **Defence in depth.** ACLs, record rules and business-method checks are all
   used; no single layer is trusted alone.
3. **Company isolation.** Every business record carries a company and is filtered
   by the user's allowed companies.
4. **Project isolation.** Viewers and engineers only see projects they belong to.
5. **Secrets are server-side.** Tokens, API keys and webhook secrets are
   restricted and never returned in list views.
6. **External input is hostile.** Worker payloads, webhook bodies and URLs are
   validated, size-limited and authenticated.
7. **Actions are attributable.** Reviews, overrides, integrations and sensitive
   changes produce audit records.

---

## 2. Roles

Defined in `security/qa_security.xml` using `res.groups.privilege`.

| XML ID | Name | Implies |
| --- | --- | --- |
| `group_qa_viewer` | Product Manager / Viewer | — |
| `group_qa_engineer` | QA Engineer | Viewer |
| `group_qa_lead` | QA Team Lead | Engineer |
| `group_qa_automation` | Automation Engineer | Engineer |
| `group_qa_developer` | Developer | Viewer |
| `group_qa_admin` | QA Administrator | Lead + Automation |

### Capability summary

| Capability | Viewer | Engineer | Lead | Automation | Developer | Admin |
| --- | --- | --- | --- | --- | --- | --- |
| Read member projects | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Create/edit cases and steps | — | ✓ | ✓ | ✓ | — | ✓ |
| Execute runs | — | ✓ | ✓ | ✓ | — | ✓ |
| Approve cases | — | — | ✓ | — | — | ✓ |
| Review runs / override results | — | — | ✓ | — | — | ✓ |
| Manage automation workers | — | — | read | read | — | ✓ |
| Generate scripts | — | ✓ | ✓ | ✓ | — | ✓ |
| Manage integrations | — | — | read | — | — | ✓ |
| Configure settings / AI | — | — | — | — | — | ✓ |
| Read audit logs | — | — | ✓ | — | — | ✓ |

The post-install hook grants `group_qa_admin` to `base.user_admin` if it is not
already assigned. It never removes roles.

---

## 3. Access control lists

`security/ir.model.access.csv` grants model-level permissions per group. The
pattern is explicit per model and group:

- **Admin**: full CRUD on configuration and business models.
- **Lead**: full CRUD on business models, read-only on workers and integrations.
- **Engineer**: create/write on cases, runs, results, reviews, bugs and scripts;
  no unlink on most business records.
- **Developer**: read on most models; create/write on bugs and bug comments; no
  unlink.
- **Viewer**: read-only.
- **Audit log**: read-only for lead and admin, no write/create/unlink.
- **Secrets**: model fields additionally restricted with
  `groups='qa_dashboard.group_qa_admin'`.

Wizards have their own ACL rows for engineer and lead.

---

## 4. Record rules

Record rules are in `security/qa_security.xml`.

### 4.1 Company rules (global)

Global rules apply to all users, including those without a QA group:

```xml
<field name="domain_force">[('company_id', 'in', company_ids)]</field>
<field name="global" eval="True"/>
```

Applied to: project, website, environment, module, suite, case, run, result,
bug, review, requirement, report, integration, webhook, worker.

The audit log also has a company rule.

### 4.2 Project membership rules

For users in `group_qa_viewer` (and therefore every role that implies it):

```python
['|', '|',
 ('project_id.member_user_ids', 'in', [user.id]),
 ('project_id.qa_lead_id', '=', user.id),
 ('project_id.owner_id', '=', user.id)]
```

For direct project records:

```python
['|', '|',
 ('member_user_ids', 'in', [user.id]),
 ('qa_lead_id', '=', user.id),
 ('owner_id', '=', user.id)]
```

Related records traverse the relation, for example:

- Case version: `case_id.project_id.member_user_ids`
- Step: `case_id.project_id.member_user_ids`
- Result: `project_id.member_user_ids`
- Step execution: `result_id.project_id.member_user_ids`
- Log and artifact: `run_id.project_id.member_user_ids`
- Review: `project_id.member_user_ids`

Reports without a project are visible to viewers; project reports follow the
membership rule.

### 4.3 Lead and admin override

For each membership rule there is a companion rule:

```xml
<field name="domain_force">[(1, '=', 1)]</field>
<field name="groups" eval="[(4, ref('group_qa_lead')), (4, ref('group_qa_admin'))]"/>
```

Odoo combines rules of the same model with OR across groups, so leads and admins
see all records in their allowed companies.

### 4.4 Audit log

Read access is limited to lead and admin, plus the company rule. There is no
write access through the UI.

---

## 5. Business-method checks

ACLs cannot express workflow rules, so methods enforce them:

| Check | Where |
| --- | --- |
| Only lead/admin can approve a case | `qa.test.case.action_approve` |
| Only lead/admin can decide a review | `qa.review.action_approve` / `action_request_changes` |
| Reviewer cannot be the executor when independent review is required | review creation/decision |
| Override requires a reason and lead/admin role | `qa.test.result.action_override_result` |
| Bug status transitions are validated | `qa.bug` transition map |
| Duplicate requires a target bug | `qa.bug.action_mark_duplicate` |
| Relations must belong to the same project | `qa.bug` constraints |
| Run cannot complete with unexecuted results | `qa.test.run.action_complete` |
| Manual runs cannot be queued | `qa.test.run.action_queue` |
| Automated runs must be queued, not started directly | `qa.test.run.action_start` |
| Worker must own the job | execution service and worker API |

---

## 6. Multi-company

- `company_id` is required or related/stored on every business model.
- `_check_company_auto = True` on models with company-dependent relations.
- Global company rules filter reads and writes.
- The dashboard uses `env.companies.ids`.
- Reports and exports use the record's company and the user's allowed companies.
- The worker API is scoped to the worker's company when claiming jobs.
- Webhook handling checks that referenced records belong to the webhook's
  company.

A user with access to multiple companies sees the union of allowed companies in
the company switcher; records remain isolated per company.

---

## 7. Worker authentication

### Token generation

- A token is generated from the worker record.
- The clear token is shown once.
- Only a SHA-256 hash is stored (`token_hash`).
- Regenerating replaces the hash and invalidates the old token.

### Verification

- The token is read from `X-QA-Worker-Token` or the JSON body.
- `authenticate()` hashes the candidate and compares in constant time.
- Disabled workers are rejected.
- Missing or invalid tokens return `401`.

### Authorisation

Worker endpoints run with `request.env(user=SUPERUSER_ID, su=True)` after
verification. This is deliberate: the caller is a service, not a user. All
authorisation therefore depends on the token and on explicit ownership checks:

- `process_result_callback` requires `run.worker_id == worker`.
- `store_artifact` requires the same.
- `worker_log` requires the same.
- `claim_job` only selects runs in the worker's company and with a matching
  framework.

### Token handling guidance

- Treat the token as a password.
- Deliver it through a secret manager or environment variable, not source
  control.
- Rotate it on suspicion of compromise.
- Restrict network access to `/qa/api/worker/*` where possible.

---

## 8. Inbound webhook authentication

- HMAC-SHA256 over the **raw** body with the stored secret.
- Constant-time comparison (`hmac.compare_digest`).
- Accepted headers: `X-QA-Signature`, `X-Hub-Signature-256` (optional
  `sha256=` prefix), `X-Gitlab-Token`, or `?signature=`.
- Missing or wrong signature: `403`.
- Payload limited to 2 MB.
- JSON must be an object.
- The webhook must be active and have the correct direction.
- Processing runs as superuser only after verification.
- Failures are logged without exposing internals.
- Referenced records must belong to the webhook's company.

Jira and Git callbacks use dedicated routes with the same verification pattern.

---

## 9. SSRF protection

Two independent guards exist.

### 9.1 Odoo-side (`services/url_guard.py`)

Used when saving website, environment, integration and webhook URLs, and before
outbound deliveries:

- Only `http` and `https`.
- Reject `localhost` and known metadata hostnames.
- Resolve the host and reject loopback, private, link-local, CGNAT, multicast
  and reserved ranges.
- Optionally allow private hosts for controlled lab setups.

This prevents an administrator from accidentally pointing the system at an
internal service and prevents stored URLs from becoming an SSRF vector.

### 9.2 Worker-side (`worker/security.py`)

Every browser request and redirect is checked before it leaves the worker:

- Same scheme and address rules.
- Hostname blocklist for metadata services.
- DNS resolution before navigation.
- Configurable `QA_WORKER_ALLOW_PRIVATE_HOSTS` for labs, off by default.

The worker guard is necessary because a public URL can redirect to an internal
address after Odoo has validated the initial URL.

### 9.3 Outbound integrations

Jira, Slack, GitHub, GitLab and generic webhooks validate their target URL before
each delivery and on save. Retries do not bypass validation.

---

## 10. Secret handling

| Secret | Storage | Visibility |
| --- | --- | --- |
| Worker token | SHA-256 hash | Never displayed after generation |
| Integration API token | Char field | QA Administrator group |
| Integration secret | Char field | QA Administrator group |
| Webhook secret | Char field | QA Administrator group |
| AI API key | Char field | QA Administrator group |

Additional controls:

- Secret fields are not included in list views for non-admin users.
- Audit logging masks sensitive values.
- Sensitive test data (`qa.test.data.is_sensitive`) is masked in lists and audit
  logs.
- Error responses never include tokens or secrets.
- Integration logs truncate request/response bodies to bounded lengths.

---

## 11. Audit trail

`qa.audit.log` records:

- Acting user.
- Model and record ID/name.
- Operation (create, write, unlink, action, override, ...).
- Old and new values as JSON.
- Context note.
- Optional IP address.
- Company.

The audit mixin is inherited by projects, websites, environments, modules,
teams, suites, cases, test data, runs, results, reviews, bugs, requirements,
integrations, webhooks and AI configs.

Review decisions additionally write `qa.review.history`, including from/to
state, user and note. Result overrides preserve the original status and store
the reason, actor and timestamp.

---

## 12. Input validation

| Input | Validation |
| --- | --- |
| Worker JSON | Size limit, JSON parse, object shape |
| Worker results | Status allow-list, ownership, run state |
| Worker artifacts | Base64, 100 MB limit, SHA-256 checksum |
| Worker logs | 500 entries, 4,000 chars per message |
| Webhook JSON | 2 MB limit, object shape |
| URLs | Scheme, hostname, resolved IP |
| Import files | Format, required columns, row validation, preview |
| Dates and filters | Safe parsing; invalid values ignored |
| Selection fields | Allow-list enforced by the ORM |

SQL is parameterised; the only raw queries use bound parameters
(`claim_job`, `last_result`).

---

## 13. Transport and deployment

- Serve Odoo over HTTPS. Worker tokens and webhook secrets must not cross plain
  HTTP outside a trusted network.
- Set `proxy_mode = True` behind a reverse proxy.
- Set `list_db = False` in production.
- Keep `QA_WORKER_ALLOW_PRIVATE_HOSTS=false`.
- Run the worker as an unprivileged user.
- Restrict `/qa/api/worker/*` and `/qa/webhook/*` at the proxy where possible.
- Rotate worker tokens periodically.

See [DEPLOYMENT.md](DEPLOYMENT.md) for the full checklist.

---

## 14. Threat model

| Threat | Control |
| --- | --- |
| Unauthorised worker submits results | Token hash + constant-time compare + job ownership |
| Stolen worker token | Rotation, disable worker, network restriction |
| Forged inbound webhook | HMAC-SHA256 over raw body + constant-time compare |
| Replay of webhook | Company/record checks; event handling is idempotent where it matters |
| SSRF via saved URL | Save-time validation and per-request worker guard |
| Redirect to metadata service | Worker guard checks every navigation/redirect |
| Cross-company data leak | Global company rules on every model |
| Cross-project data leak | Membership record rules + method checks |
| Privilege escalation via approval | Role check in `action_approve` and review decisions |
| Silent result tampering | Override requires reason, original status kept, audit log |
| Secret leakage in UI/logs | Field groups, masking, bounded logs, no secrets in errors |
| Malicious import file | Size/format limits, row validation, preview before import |
| Denial of service via large payload | Payload and artifact size limits |
| SQL injection | ORM + parameterised raw queries |

### Out of scope

- Compromise of the Odoo server or database host.
- Malicious Odoo administrators (they can already read all data).
- Network-level attacks mitigated by TLS and infrastructure.
- The security of third-party applications under test.

---

## 15. Security checklist for administrators

- [ ] Grant the minimum QA role needed.
- [ ] Review project memberships regularly.
- [ ] Keep QA Administrator limited to a small group.
- [ ] Rotate worker tokens on staff changes.
- [ ] Disable unused workers and webhooks.
- [ ] Use HTTPS everywhere.
- [ ] Keep `QA_WORKER_ALLOW_PRIVATE_HOSTS=false`.
- [ ] Review audit logs for overrides and approvals.
- [ ] Back up before upgrades.
- [ ] Monitor failed authentication attempts in the Odoo log.
