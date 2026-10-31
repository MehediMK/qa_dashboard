# API Documentation

QA Dashboard exposes four groups of endpoints:

1. **Worker API** — token-authenticated JSON over HTTP for the automation
   worker.
2. **Dashboard API** — authenticated JSON-RPC for the OWL frontend.
3. **Webhook API** — signature-authenticated inbound events from external
   systems.
4. **Utility API** — health, version and attachment download.

Base URL examples assume `https://qa.example.com`.

---

## 1. Common conventions

### Content types

- Worker and webhook endpoints accept `application/json` and return JSON.
- Dashboard endpoints use Odoo JSON-RPC (`type='jsonrpc'`).
- Utility endpoints return JSON or a binary stream.

### Error format

Worker and webhook endpoints return:

```json
{
  "ok": false,
  "error": "Human readable message"
}
```

| HTTP status | Meaning |
| --- | --- |
| 200 | Success |
| 400 | Invalid payload or state |
| 401 | Missing/invalid worker token |
| 403 | Invalid webhook signature |
| 404 | Unknown record |
| 413 | Payload too large |
| 500 | Internal processing failure |

Internal tracebacks are logged server-side and never returned to the caller.

### Limits

| Limit | Value |
| --- | --- |
| Worker payload | 12 MB |
| Webhook payload | 2 MB |
| Artifact | 100 MB |
| Log entries per request | 500 |
| Log message length | 4,000 characters |
| Webhook clock skew | 300 seconds |

---

## 2. Worker API

All worker endpoints:

- Use `POST`.
- Are `auth='none'` and `csrf=False`, with `readonly=False` so writes are
  committed.
- Authenticate with the `X-QA-Worker-Token` header. A `token` field in the JSON
  body is also accepted.
- Run in a superuser environment after token verification. Authorisation is
  therefore entirely token-based; the token must be treated as a secret.

The token is generated once from the worker record and stored as a SHA-256 hash.

### 2.1 Register

```
POST /qa/api/worker/register
```

Request:

```json
{
  "code": "playwright-1",
  "name": "Playwright Worker 1",
  "hostname": "worker-host",
  "version": "1.0.0",
  "frameworks": "playwright",
  "max_concurrency": 1
}
```

Response:

```json
{
  "ok": true,
  "worker_id": 3,
  "worker_name": "Playwright Worker 1",
  "poll_interval": 5
}
```

Effects:

- Updates hostname, version, frameworks and concurrency.
- Sets `state=online` and `last_seen`.
- Returns the server-configured poll interval.

Errors: `401` for an invalid or disabled worker.

### 2.2 Heartbeat

```
POST /qa/api/worker/heartbeat
```

Request: `{}`

Response: `{"ok": true}`

Effects: updates `last_seen`; sets `state=busy` when the worker has active jobs,
otherwise `online`.

### 2.3 Poll for a job

```
POST /qa/api/worker/poll
```

Request:

```json
{ "frameworks": ["playwright"] }
```

Response with a job:

```json
{
  "ok": true,
  "job": {
    "job_id": 42,
    "reference": "RUN/2026/0042",
    "framework": "playwright",
    "run_type": "automated",
    "timeout": 300,
    "retries": 1,
    "parallelism": 1,
    "base_url": "https://staging.example.com",
    "environment": "Staging",
    "environment_headers": {"X-Tenant": "demo"},
    "verify_ssl": true,
    "project": "Aurora Commerce",
    "company_id": 1,
    "cases": [
      {
        "result_uid": "1f4c...",
        "case_id": 17,
        "case_code": "TC-017",
        "name": "Checkout with card",
        "test_type": "functional",
        "preconditions": "User is logged in",
        "expected_result": "Order is confirmed",
        "steps": [
          {
            "sequence": 10,
            "action": "Open checkout",
            "input_data": "",
            "expected_result": "Checkout page is visible",
            "selector": "https://staging.example.com/checkout",
            "automation_action": "goto",
            "timeout": 30
          }
        ]
      }
    ],
    "callback": {
      "result_path": "/qa/api/worker/result",
      "artifact_path": "/qa/api/worker/artifact"
    }
  }
}
```

Response with no work:

```json
{ "ok": true, "job": null }
```

Job claiming:

- Only runs with `status=queued`, a non-manual `run_type` and a non-manual
  framework are eligible.
- Scoped to the worker's company.
- Filtered by the worker's supported frameworks.
- Claimed with `SELECT ... FOR UPDATE SKIP LOCKED`, so two workers cannot take
  the same job.
- Sets the run to `running`, assigns the worker and records `started_at`.

### 2.4 Submit results

```
POST /qa/api/worker/result
```

Request:

```json
{
  "job_id": 42,
  "complete": false,
  "results": [
    {
      "result_uid": "1f4c...",
      "status": "failed",
      "actual_result": "Payment timed out",
      "duration": 18.4,
      "started_at": "2026-10-31 09:00:00",
      "finished_at": "2026-10-31 09:00:18",
      "retry_count": 1,
      "steps": [
        {
          "sequence": 10,
          "status": "passed",
          "actual_result": "Checkout page shown",
          "duration": 1.2,
          "error_message": "",
          "log": ""
        }
      ]
    }
  ]
}
```

Allowed result statuses: `passed`, `failed`, `blocked`, `skipped`, `flaky`.
Allowed step statuses: `passed`, `failed`, `blocked`, `skipped`, `not_run`.

Response:

```json
{ "ok": true, "applied": 1, "skipped": 0 }
```

Behaviour:

- Results are matched by `result_uid` within the run; unknown UIDs are skipped.
- Invalid statuses are skipped.
- Steps are matched by `sequence`.
- `complete: true` completes the run only when no result remains `not_run`.
- Submission is idempotent: resubmitting the same result updates it.
- The worker must own the job, otherwise `400`.

### 2.5 Upload an artifact

```
POST /qa/api/worker/artifact
```

Request:

```json
{
  "job_id": 42,
  "result_uid": "1f4c...",
  "name": "Failure screenshot",
  "file_name": "failure.png",
  "content": "<base64>",
  "checksum": "<sha256 hex>",
  "mime_type": "image/png",
  "artifact_type": "screenshot"
}
```

`artifact_type`: `screenshot`, `trace`, `video`, `log`, `report`, `other`.

Response:

```json
{ "ok": true, "artifact_id": 91, "checksum": "<sha256>", "size": 182733 }
```

Behaviour:

- Content must be valid base64.
- Maximum decoded size is 100 MB.
- The server recomputes SHA-256 and rejects a mismatch.
- The artifact is linked to the run and, when provided, the result.

### 2.6 Upload logs

```
POST /qa/api/worker/log
```

Request:

```json
{
  "job_id": 42,
  "logs": [
    {"level": "info", "message": "Starting case TC-017"},
    {"level": "error", "message": "Selector not found", "metadata": {"step": 10}}
  ]
}
```

Response:

```json
{ "ok": true, "accepted": 2 }
```

Behaviour:

- At most 500 entries per request; each message is truncated to 4,000
  characters.
- Unknown levels become `info`.
- The run must exist and be owned by the worker.

---

## 3. Dashboard API

### 3.1 Dashboard data

```
POST /qa/api/dashboard
Content-Type: application/json
```

Authentication: Odoo session (`auth='user'`). The user must hold a QA group and
have access to the requested records.

Request body (Odoo JSON-RPC):

```json
{
  "jsonrpc": "2.0",
  "method": "call",
  "params": {
    "filters": {
      "project_id": 1,
      "website_id": 2,
      "environment_id": 3,
      "module_id": 4,
      "suite_id": 5,
      "engineer_id": 6,
      "test_type": "functional",
      "run_status": "completed",
      "date_from": "2026-01-01",
      "date_to": "2026-10-31"
    }
  }
}
```

All filters are optional. Invalid values are ignored or converted safely.

Response (`result`):

```json
{
  "kpis": {
    "projects": 2,
    "active_projects": 1,
    "websites": 2,
    "test_cases": 5,
    "automated_cases": 2,
    "manual_cases": 3,
    "executions": 1,
    "pass_rate": 66.67,
    "failure_rate": 33.33,
    "blocked": 0,
    "flaky": 0,
    "open_bugs": 2,
    "critical_bugs": 1,
    "pending_reviews": 0,
    "active_regressions": 1,
    "avg_duration": 0.0,
    "review_turnaround_hours": 0.0
  },
  "trend": [],
  "project_comparison": [],
  "module_coverage": [],
  "bug_severity": {},
  "flaky_cases": [],
  "team_workload": [],
  "recent_runs": [],
  "filters": {}
}
```

The exact section shapes:

| Section | Shape |
| --- | --- |
| `trend` | `[{date, total, passed, failed, ...}]` |
| `project_comparison` | `[{id, name, total, passed, failed, pass_rate}]` |
| `module_coverage` | `[{name, total, automated}]` |
| `bug_severity` | `{severity: count}` |
| `flaky_cases` | `[{id, name, total, failed, pass_rate}]` |
| `team_workload` | `[{name, cases}]` |
| `recent_runs` | Run summary rows |

All figures come from `qa.test.case`, `qa.test.run`, `qa.test.result`,
`qa.bug`, `qa.review` and `qa.project` through `search`, `filtered` and
`_read_group`. The response is scoped to `env.companies`.

### 3.2 Run status

```
POST /qa/api/run/<run_id>
```

Authentication: Odoo session; the caller must be able to read the run.

Response:

```json
{
  "id": 42,
  "reference": "RUN/2026/0042",
  "status": "running",
  "progress": 60.0,
  "pass_rate": 66.67,
  "total_count": 5,
  "passed_count": 3,
  "failed_count": 1,
  "blocked_count": 0,
  "skipped_count": 0,
  "flaky_count": 0,
  "not_run_count": 1
}
```

---

## 4. Webhook API

Inbound webhooks are `auth='none'`, `csrf=False`, `save_session=False` and
`readonly=False`. They run as superuser after signature verification.

### 4.1 Signature

The signature is an HMAC-SHA256 hex digest of the **raw request body**, using
the webhook's stored secret.

```bash
BODY='{"event":"ping"}'
SECRET='...'
SIG=$(printf '%s' "$BODY" | openssl dgst -sha256 -hmac "$SECRET" -hex | sed 's/^.* //')
curl -X POST "https://qa.example.com/qa/webhook/7" \
  -H "Content-Type: application/json" \
  -H "X-QA-Signature: $SIG" \
  -d "$BODY"
```

Accepted header names:

- `X-QA-Signature`
- `X-Hub-Signature-256` (GitHub style, `sha256=` prefix allowed)
- `X-Gitlab-Token` (GitLab style)
- `?signature=` query parameter

Comparison is constant-time. A missing or wrong signature returns `403`.

### 4.2 Generic inbound webhook

```
POST /qa/webhook/<webhook_id>
```

The webhook must be active and have `direction=incoming`.

Supported events:

| Event | Effect |
| --- | --- |
| `ping`, `webhook.test` | Returns `pong` |
| `run.trigger`, `run.requested` | Queues the referenced run if it is draft/queued and in the same company |
| `bug.updated`, `bug.sync`, `issue.updated` | Updates bug status by reference or ID |
| `review.decision`, `review.updated` | Recorded only |
| any other | Recorded |

Example:

```json
{
  "event": "run.trigger",
  "payload": { "run_id": 42 }
}
```

Response:

```json
{ "ok": true, "run_id": 42, "status": "queued" }
```

Every request is recorded in `qa.webhook.log`, including failures.

### 4.3 Jira callback

```
POST /qa/webhook/jira/<integration_id>
```

Verifies the signature with the integration secret, processes the Jira event and
records it in `qa.integration.log`. Used to synchronise issue status back to the
linked bug.

### 4.4 Git provider callback

```
POST /qa/webhook/git/<provider>/<integration_id>
```

`provider` is `github` or `gitlab`. Verifies the signature with the integration
secret, records the event and updates linked metadata where applicable.

---

## 5. Utility API

### 5.1 Health

```
GET /qa/health
```

Response:

```json
{
  "status": "ok",
  "module": "qa_dashboard",
  "version": "19.0.1.0.0"
}
```

No authentication. Suitable for container and load-balancer health checks.

### 5.2 Version

```
GET /qa/api/version
```

Response:

```json
{
  "module": "qa_dashboard",
  "odoo": "19.0.1.3"
}
```

### 5.3 Download attachment

```
GET /qa/download/<attachment_id>
```

Authentication: Odoo session. The caller must be able to read the linked record
when the attachment belongs to one. Returns the file as a download.

---

## 6. Integration service calls

Outbound calls are made by the module, not by the public API.

### 6.1 Jira

- Create an issue for a bug.
- Link the issue key and URL back to the bug.
- Optional status synchronisation from the callback.

### 6.2 Slack

- Post notifications to the configured incoming webhook.
- Channel label is stored for reference.

### 6.3 GitHub / GitLab

- Post commit or pipeline events to the repository API.
- Receive callbacks through the git webhook route.

### 6.4 Generic webhook delivery

Outbound body:

```json
{
  "event": "run.completed",
  "payload": { "...": "..." }
}
```

Headers:

```
Content-Type: application/json
X-QA-Event: run.completed
X-QA-Signature: <hmac-sha256 hex>
```

Retries use exponential backoff up to the webhook's `retry_count`. Every attempt
is logged in `qa.webhook.log`.

---

## 7. Worker protocol example

A complete lifecycle:

```text
1. POST /qa/api/worker/register      → worker online
2. POST /qa/api/worker/poll          → job payload
3. POST /qa/api/worker/log           → "starting"
4. POST /qa/api/worker/result        → partial results
5. POST /qa/api/worker/artifact      → screenshot / trace
6. POST /qa/api/worker/result        → final result, complete=true
7. POST /qa/api/worker/heartbeat     → idle
```

If the worker crashes mid-job, the run remains `running`. An administrator can
cancel or reset it; the worker liveness cron marks the worker offline after the
liveness window.

---

## 8. Security notes

- Worker tokens are hashed at rest and never returned by the API.
- Webhook secrets are restricted to the QA Administrator group.
- Inbound payloads are size-limited and parsed strictly as JSON objects.
- URLs in worker jobs and outbound integrations are validated against private
  and reserved address ranges.
- Error responses never include tracebacks or secrets.

See [SECURITY.md](SECURITY.md) for the full model.
