# Deployment Guide

This guide describes a production deployment of QA Dashboard and its
Playwright worker. It covers the bundled Docker Compose stack, a manual
(non-Docker) deployment, hardening, backups and operations.

---

## 1. Deployment options

| Option | Best for | Worker |
| --- | --- | --- |
| Docker Compose (bundled) | Evaluation, small teams, single host | Container, built from `qa_automation_worker/` |
| Existing Odoo server + worker container | Managed Odoo, separate automation host | Container on an isolated host |
| Fully manual | Air-gapped or custom infrastructure | Python venv with Playwright |

Odoo must never run Playwright in-process. The worker is always a separate
process or container.

---

## 2. Docker Compose stack

The repository root contains `docker-compose.yml` and `docker/odoo.conf`.

### Services

| Service | Image | Purpose |
| --- | --- | --- |
| `db` | `postgres:16-alpine` | Database |
| `odoo` | `odoo:19.0` | Application, mounts this addon read-only |
| `worker` | built from `qa_automation_worker/Dockerfile` | Playwright execution |

### First start

```bash
cp .env.example .env
# Leave QA_WORKER_TOKEN empty for now.
docker compose up -d db odoo
docker compose logs -f odoo
```

Wait for the module installation to finish, then open `http://localhost:8069`.

Create the worker:

1. Open **QA Dashboard → Automation → Automation Workers**.
2. Create a worker (code `playwright-1`).
3. Click **Generate Token** and copy the value. It is displayed only once.
4. Put it in `.env`:

   ```dotenv
   QA_WORKER_TOKEN=<generated-token>
   ```

5. Start the worker:

   ```bash
   docker compose up -d worker
   docker compose logs -f worker
   ```

The worker registers, switches to **Online**, and begins polling.

### Volumes

| Volume | Mount | Contents |
| --- | --- | --- |
| `qa-db-data` | `/var/lib/postgresql/data` | Database |
| `qa-odoo-data` | `/var/lib/odoo` | Filestore, sessions |
| `qa-worker-artifacts` | `/tmp/qa-worker-artifacts` | Local artifact staging |

Artifacts are uploaded to Odoo and also staged locally. The staging volume can
be pruned safely; the authoritative copies are attachments in Odoo.

### Database name

`docker/odoo.conf` and the Compose command use the database `qa`. Change both if
you need a different name:

```yaml
command: ["odoo", "--config=/etc/odoo/odoo.conf", "-d", "qa", "-i", "qa_dashboard", "--with-demo"]
```

Remove `--with-demo` for production.

---

## 3. Manual Odoo deployment

1. Install Odoo 19 and PostgreSQL.
2. Copy `qa_dashboard` into an addons path.
3. Install:

   ```bash
   odoo-bin -c /etc/odoo/odoo.conf -d production -i qa_dashboard --stop-after-init
   ```

4. Configure a reverse proxy with TLS (see below).
5. Run Odoo as a system service with a non-root user.

Recommended Odoo settings:

```ini
[options]
proxy_mode = True
list_db = False
db_host = 127.0.0.1
db_port = 5432
db_user = odoo
db_password = <secret>
addons_path = /opt/odoo/addons,/opt/odoo/custom-addons
data_dir = /var/lib/odoo
log_level = info
workers = 4
limit_time_cpu = 600
limit_time_real = 1200
```

`limit_time_real` should exceed the longest expected report generation or
import, but automation runs do not occupy Odoo workers.

---

## 4. Worker deployment

### Container (recommended)

```bash
cd qa_automation_worker
docker build -t qa-worker:1.0 .
docker run -d --name qa-worker \
  --restart unless-stopped \
  --env-file .env \
  -v qa-worker-artifacts:/tmp/qa-worker-artifacts \
  qa-worker:1.0
```

The image:

- Uses Python 3.12 slim.
- Installs Playwright and Chromium with system dependencies.
- Runs as an unprivileged `worker` user.
- Exposes a Docker health check against `/qa/health`.

### Manual process

```bash
python3.12 -m venv /opt/qa-worker/venv
/opt/qa-worker/venv/bin/pip install -r qa_automation_worker/requirements.txt
/opt/qa-worker/venv/bin/playwright install --with-deps chromium
cd qa_automation_worker
set -a; . ./.env; set +a
/opt/qa-worker/venv/bin/python -m worker
```

Run it under systemd or a process supervisor. Do not run it as root.

### Worker environment

| Variable | Required | Default | Description |
| --- | --- | --- | --- |
| `QA_ODOO_URL` | yes | — | Odoo base URL reachable from the worker |
| `QA_WORKER_TOKEN` | yes | — | Token generated in Odoo |
| `QA_WORKER_CODE` | no | `worker-1` | Worker identifier |
| `QA_WORKER_NAME` | no | `Playwright Worker` | Display name |
| `QA_WORKER_FRAMEWORKS` | no | `playwright` | Comma-separated frameworks |
| `QA_WORKER_MAX_CONCURRENCY` | no | `1` | Parallel jobs |
| `QA_WORKER_POLL_INTERVAL` | no | `5` | Seconds between polls |
| `QA_WORKER_HEARTBEAT_INTERVAL` | no | `20` | Seconds between heartbeats |
| `QA_WORKER_REQUEST_TIMEOUT` | no | `30` | HTTP timeout to Odoo |
| `QA_WORKER_JOB_TIMEOUT` | no | `1800` | Hard job timeout |
| `QA_WORKER_MAX_RETRIES` | no | `2` | Case retries |
| `QA_WORKER_HEADLESS` | no | `true` | Headless browser |
| `QA_WORKER_BROWSER` | no | `chromium` | `chromium`, `firefox` or `webkit` |
| `QA_WORKER_VERIFY_SSL` | no | `true` | Verify TLS to targets |
| `QA_WORKER_ALLOW_PRIVATE_HOSTS` | no | `false` | Disable SSRF blocking (lab only) |
| `QA_WORKER_ARTIFACTS_DIR` | no | `/tmp/qa-worker-artifacts` | Staging directory |

### Scaling workers

- Run multiple worker containers with distinct `QA_WORKER_CODE` values and
  tokens.
- Jobs are claimed with `FOR UPDATE SKIP LOCKED`, so workers do not collide.
- Increase `QA_WORKER_MAX_CONCURRENCY` only when the host has enough CPU and
  memory; each Chromium context costs roughly 100–300 MB.

---

## 5. Reverse proxy and TLS

Odoo must be reachable by users and by the worker. Terminate TLS at a proxy.

Example nginx snippet:

```nginx
server {
    listen 443 ssl http2;
    server_name qa.example.com;

    ssl_certificate     /etc/letsencrypt/live/qa.example.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/qa.example.com/privkey.pem;

    client_max_body_size 20m;

    location / {
        proxy_pass http://127.0.0.1:8069;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 900s;
    }
}
```

Set `proxy_mode = True` in Odoo. Keep `/qa/api/worker/*` reachable only from the
worker network where possible; the token is the primary control, but network
restriction adds defence in depth.

---

## 6. Hardening checklist

- [ ] Remove `--with-demo` from the production command.
- [ ] Set `list_db = False` and a strong database password.
- [ ] Serve Odoo over HTTPS; never send worker tokens over plain HTTP outside a
      trusted network.
- [ ] Keep `QA_WORKER_ALLOW_PRIVATE_HOSTS=false` in production.
- [ ] Run the worker as an unprivileged user with a read-only root filesystem
      where possible.
- [ ] Restrict inbound webhook endpoints to known provider IP ranges if your
      proxy supports it.
- [ ] Grant QA roles least-privilege; do not give QA Administrator broadly.
- [ ] Rotate worker tokens periodically (regenerate in the UI and redeploy).
- [ ] Configure artifact retention to match your evidence policy.
- [ ] Back up the database and filestore on a schedule.
- [ ] Monitor the Odoo log, worker log and disk usage.

---

## 7. Backups and restore

### Database

```bash
pg_dump -Fc -U odoo production > production_$(date +%F).dump
```

### Filestore

```bash
tar czf filestore_$(date +%F).tar.gz -C /var/lib/odoo filestore
```

With Compose:

```bash
docker compose exec db pg_dump -Fc -U odoo qa > qa_$(date +%F).dump
docker run --rm -v qa-odoo-data:/data -v "$PWD":/backup alpine \
  tar czf /backup/odoo_data_$(date +%F).tar.gz -C /data .
```

Restore:

```bash
createdb -U odoo production_restored
pg_restore -U odoo -d production_restored production_2026-10-31.dump
tar xzf filestore_2026-10-31.tar.gz -C /var/lib/odoo
```

Stop Odoo before restoring the filestore.

---

## 8. Operations

### Health checks

| Endpoint | Auth | Purpose |
| --- | --- | --- |
| `/qa/health` | none | Liveness, module name and version |
| `/qa/api/version` | none | Module and Odoo version |

The worker container health check calls `/qa/health`.

### Logs

- Odoo: standard Odoo log.
- Worker: stdout/stderr; `docker compose logs worker`.
- Integration attempts: **Integrations → Logs** and webhook delivery logs.
- Execution: run logs and per-step execution records.

### Cron

Three cron jobs run automatically. If you disable Odoo cron, schedule them
externally or enable them again. Stale workers are marked offline after the
configured liveness window, which prevents jobs from being offered to dead
workers.

### Artifact retention

The daily cron deletes artifacts past `retention_until`. Set the default in
**Settings → Artifact retention**. Exported reports and audit logs are not
affected.

### Upgrades

```bash
# Odoo
odoo-bin -c /etc/odoo/odoo.conf -d production -u qa_dashboard --stop-after-init

# Worker
docker compose build worker
docker compose up -d worker
```

Back up first. The module upgrade preserves business data and version history.

---

## 9. Capacity planning

| Workload | Guidance |
| --- | --- |
| Up to 50 users | 4 Odoo workers, 4 GB RAM, 2 vCPU |
| 50–250 users | 8 Odoo workers, 8–16 GB RAM, 4 vCPU |
| Automation | 1 worker container per 2–4 concurrent browser contexts |
| Storage | Plan for screenshots/traces; a failing UI case can produce several MB |

Traces are the largest artifacts. Lower retention or disable trace capture in
the worker if storage is constrained (the runner uploads traces on failure).

---

## 10. Troubleshooting

| Symptom | Check |
| --- | --- |
| Worker stays offline | Token validity, worker not disabled, network to `/qa/api/worker/register` |
| Jobs never claimed | Run queued, framework matches worker, worker online, job not owned by another worker |
| Browser launch fails in container | Image built with `playwright install --with-deps chromium`; shared memory size (`--shm-size=1g` if needed) |
| SSRF block on a legitimate target | Target resolves to a private IP; only enable private hosts in a controlled lab |
| Webhook rejected | Signature computed over the raw body with the stored secret; check the header name |
| PDF export fails | `wkhtmltopdf` installed; fonts available |
| Dashboard stale | Refresh interval, browser cache, `/qa/api/dashboard` response |
