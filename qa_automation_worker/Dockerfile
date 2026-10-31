FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    QA_WORKER_ARTIFACTS_DIR=/tmp/qa-worker-artifacts \
    QA_WORKER_HEADLESS=true

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt \
    && playwright install --with-deps chromium \
    && rm -rf /var/lib/apt/lists/*

COPY worker ./worker

RUN useradd --create-home --shell /usr/sbin/nologin worker \
    && mkdir -p /tmp/qa-worker-artifacts \
    && chown -R worker:worker /app /tmp/qa-worker-artifacts

USER worker

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import os, urllib.request; urllib.request.urlopen(os.environ['QA_ODOO_URL'] + '/qa/health', timeout=4)"

CMD ["python", "-m", "worker"]
