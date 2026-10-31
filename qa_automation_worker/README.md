# QA Automation Worker

A standalone Playwright worker for QA Dashboard. It runs browser tests outside
Odoo, so a hung browser or a slow page never occupies an Odoo HTTP worker.

---

## 1. Responsibilities

- Register with Odoo and keep a heartbeat.
- Poll for queued automation jobs.
- Claim one job at a time (the server uses `FOR UPDATE SKIP LOCKED`).
- Execute test case steps in a real browser.
- Stream logs, results and artifacts back to Odoo.
- Enforce SSRF protection on every request and redirect.
- Shut down gracefully on `SIGINT` / `SIGTERM`.

It does **not** import Odoo and does not need the Odoo source tree.

---

## 2. Requirements

- Python 3.12 (the Docker image uses `python:3.12-slim`).
- Playwright with Chromium.
- Network access to the Odoo instance and to the applications under test.
- A worker token generated in Odoo.

Install locally:

```bash
python3.12 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
playwright install --with-deps chromium
```

> The Odoo virtualenv must not install Playwright. Keep this environment
> separate.

---

## 3. Configuration

Copy `.env.example` to `.env` and fill in the values.

| Variable | Required | Default | Description |
| --- | --- | --- | --- |
| `QA_ODOO_URL` | yes | — | Odoo base URL, e.g. `http://odoo:8069` |
| `QA_WORKER_TOKEN` | yes | — | Token generated in Odoo (shown once) |
| `QA_WORKER_CODE` | no | `worker-1` | Worker code, must match the Odoo record |
| `QA_WORKER_NAME` | no | `Playwright Worker` | Display name |
| `QA_WORKER_FRAMEWORKS` | no | `playwright` | Comma-separated supported frameworks |
| `QA_WORKER_MAX_CONCURRENCY` | no | `1` | Declared concurrency |
| `QA_WORKER_POLL_INTERVAL` | no | `5` | Seconds between polls |
| `QA_WORKER_HEARTBEAT_INTERVAL` | no | `20` | Seconds between heartbeats |
| `QA_WORKER_REQUEST_TIMEOUT` | no | `30` | HTTP timeout to Odoo |
| `QA_WORKER_JOB_TIMEOUT` | no | `1800` | Hard job timeout in seconds |
| `QA_WORKER_MAX_RETRIES` | no | `2` | Case retries when the job does not specify |
| `QA_WORKER_HEADLESS` | no | `true` | Headless browser |
| `QA_WORKER_BROWSER` | no | `chromium` | `chromium`, `firefox` or `webkit` |
| `QA_WORKER_VERIFY_SSL` | no | `true` | Verify TLS on targets |
| `QA_WORKER_ALLOW_PRIVATE_HOSTS` | no | `false` | **Lab only.** Disables SSRF blocking |
| `QA_WORKER_ARTIFACTS_DIR` | no | `/tmp/qa-worker-artifacts` | Local staging directory |

The worker exits with a configuration error if `QA_ODOO_URL` or
`QA_WORKER_TOKEN` is missing.

---

## 4. Generate a token

1. In Odoo: **QA Dashboard → Automation → Automation Workers**.
2. Create a worker (code `playwright-1`).
3. Click **Generate Token**.
4. Copy the token immediately. It is displayed once and stored only as a hash.
5. Put it in `.env` as `QA_WORKER_TOKEN`.

If you lose it, generate a new one. The old token stops working.

---

## 5. Run

### Docker (recommended)

```bash
docker build -t qa-worker .
docker run -d --name qa-worker \
  --restart unless-stopped \
  --env-file .env \
  -v qa-worker-artifacts:/tmp/qa-worker-artifacts \
  qa-worker
```

The image:

- Installs Playwright and Chromium with system dependencies.
- Runs as the unprivileged `worker` user.
- Has a health check that calls `${QA_ODOO_URL}/qa/health`.

### Python

```bash
set -a; . ./.env; set +a
python -m worker
```

### Logging

```bash
python -m worker --log=DEBUG
```

Default level is `INFO`. Playwright's own logger is set to `WARNING`.

---

## 6. Protocol

The worker uses these endpoints. See
[../API_DOCUMENTATION.md](../API_DOCUMENTATION.md) for payloads.

| Step | Endpoint |
| --- | --- |
| Register | `POST /qa/api/worker/register` |
| Heartbeat | `POST /qa/api/worker/heartbeat` |
| Poll | `POST /qa/api/worker/poll` |
| Results | `POST /qa/api/worker/result` |
| Artifact | `POST /qa/api/worker/artifact` |
| Log | `POST /qa/api/worker/log` |

All requests send `X-QA-Worker-Token`. The client retries transient failures
with exponential backoff and treats `401`/`403` as fatal auth errors.

### Lifecycle

```
start browser
  → register (retry until accepted)
  → start heartbeat task
  → loop:
      poll
      if job: execute → submit results → complete
      else: sleep with backoff
  → on signal: stop polling, close browser
```

---

## 7. Execution semantics

- One browser context per case; contexts are closed after each case.
- Viewport 1440×900.
- Default step timeout 30 s unless the step overrides it.
- `verify_ssl` from the environment/run controls certificate checking.
- Environment headers are applied to the context.
- Tracing starts for every case and is uploaded on failure.
- A failed case captures a full-page screenshot and the page HTML.
- Retries follow the run's `retries` value, falling back to the worker default.
- A job with no cases completes immediately.
- An unsafe base URL blocks the whole job; every case is reported `blocked`.

### Step actions

| `automation_action` | Behaviour |
| --- | --- |
| `goto` | Navigate to the selector or input value, resolved against the base URL |
| `click` | Click the selector |
| `fill` | Fill the selector with `input_data` |
| `select` | Select `input_data` in the selector |
| `check` | Check the selector |
| `assert_visible` | Wait for the selector to be visible |
| `assert_text` | Wait for the selector and assert the text |
| `wait` | Wait for a selector, or sleep up to 60 s |
| `custom` | Click the selector when present; otherwise record the step |

Steps without a selector/action fail explicitly or are recorded; the worker
never fabricates a pass.

---

## 8. SSRF protection

`worker/security.py` checks:

- Scheme is `http` or `https`.
- Hostname is not `localhost` or a metadata hostname.
- Resolved addresses are public: loopback, private, link-local, CGNAT,
  multicast and reserved ranges are rejected.
- Every browser request and redirect passes through the same guard via
  `context.route("**/*", ...)`.

`QA_WORKER_ALLOW_PRIVATE_HOSTS=true` disables the address checks. Use it only in
a controlled lab where the application under test runs on a private network.
Never enable it on a worker that can reach production infrastructure.

---

## 9. Artifacts

Artifacts are staged under:

```
$QA_WORKER_ARTIFACTS_DIR/<job_id>/<result_uid>/
├── failure.png
├── page.html
└── trace.zip
```

They are uploaded to Odoo with a SHA-256 checksum and stored as
`qa.test.artifact` records. The local staging copy can be deleted at any time;
Odoo holds the authoritative copy.

Traces are the largest files. If storage is tight, reduce artifact retention in
Odoo and prune the staging directory.

---

## 10. Troubleshooting

| Symptom | Cause / fix |
| --- | --- |
| `QA_ODOO_URL is required` | Set the variable; include scheme and host |
| `QA_WORKER_TOKEN is required` | Generate a token and set it |
| Registration rejected (401) | Token invalid, replaced, or worker disabled |
| Browser launch fails | Missing Chromium or system libs; rebuild the image |
| Browser crashes in Docker | Add `--shm-size=1g` or `--ipc=host` |
| All cases blocked | Base URL resolves to a private IP; check SSRF settings |
| Results never complete | Worker lost connection mid-job; check logs and run status |
| `UnsafeUrlError` on a legitimate host | The host resolves to a private address; do not disable protection unless the lab requires it |
| High memory | Reduce concurrency; each context costs 100–300 MB |

### Health

```bash
docker inspect --format '{{.State.Health.Status}}' qa-worker
docker logs -f qa-worker
```

---

## 11. Development

```bash
# Syntax check
python -m compileall -q worker

# Run with debug logging against a local Odoo
QA_ODOO_URL=http://127.0.0.1:8069 \
QA_WORKER_TOKEN=... \
QA_WORKER_ALLOW_PRIVATE_HOSTS=true \
python -m worker --log=DEBUG
```

The worker is intentionally independent of the Odoo test suite. Odoo tests
cover the protocol and job coordination; the worker image covers browser
execution.

---

## 12. Security notes

- Treat the token as a password; deliver it through a secret manager.
- Run as an unprivileged user.
- Keep private-host access disabled in production.
- Restrict outbound network access to the applications under test.
- Rotate tokens on staff changes or suspicion of compromise.
- Do not mount the Odoo source tree into the worker container.
