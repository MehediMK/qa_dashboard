"""Configuration for the standalone QA automation worker."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


def _bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except (TypeError, ValueError):
        return default


def _float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, str(default)))
    except (TypeError, ValueError):
        return default


@dataclass
class Config:
    odoo_url: str
    token: str
    code: str = "worker-1"
    name: str = "Playwright Worker"
    frameworks: tuple[str, ...] = ("playwright",)
    poll_interval: float = 5.0
    heartbeat_interval: float = 20.0
    request_timeout: float = 30.0
    max_concurrency: int = 1
    artifacts_dir: Path = field(default_factory=lambda: Path("/tmp/qa-worker-artifacts"))
    allow_private_hosts: bool = False
    headless: bool = True
    browser: str = "chromium"
    verify_ssl: bool = True
    max_retries: int = 2
    job_timeout: int = 1800

    @classmethod
    def from_env(cls) -> "Config":
        odoo_url = (os.getenv("QA_ODOO_URL") or "").strip().rstrip("/")
        token = (os.getenv("QA_WORKER_TOKEN") or "").strip()
        if not odoo_url:
            raise ValueError("QA_ODOO_URL is required (for example http://odoo:8069).")
        if not token:
            raise ValueError("QA_WORKER_TOKEN is required; generate one in QA Dashboard > Workers.")
        frameworks = tuple(
            item.strip().lower()
            for item in (os.getenv("QA_WORKER_FRAMEWORKS") or "playwright").split(",")
            if item.strip()
        )
        config = cls(
            odoo_url=odoo_url,
            token=token,
            code=(os.getenv("QA_WORKER_CODE") or "worker-1").strip(),
            name=(os.getenv("QA_WORKER_NAME") or "Playwright Worker").strip(),
            frameworks=frameworks or ("playwright",),
            poll_interval=max(1.0, _float("QA_WORKER_POLL_INTERVAL", 5.0)),
            heartbeat_interval=max(5.0, _float("QA_WORKER_HEARTBEAT_INTERVAL", 20.0)),
            request_timeout=max(5.0, _float("QA_WORKER_REQUEST_TIMEOUT", 30.0)),
            max_concurrency=max(1, _int("QA_WORKER_MAX_CONCURRENCY", 1)),
            artifacts_dir=Path(os.getenv("QA_WORKER_ARTIFACTS_DIR", "/tmp/qa-worker-artifacts")),
            allow_private_hosts=_bool("QA_WORKER_ALLOW_PRIVATE_HOSTS", False),
            headless=_bool("QA_WORKER_HEADLESS", True),
            browser=(os.getenv("QA_WORKER_BROWSER") or "chromium").strip().lower(),
            verify_ssl=_bool("QA_WORKER_VERIFY_SSL", True),
            max_retries=max(0, _int("QA_WORKER_MAX_RETRIES", 2)),
            job_timeout=max(60, _int("QA_WORKER_JOB_TIMEOUT", 1800)),
        )
        config.artifacts_dir.mkdir(parents=True, exist_ok=True)
        return config

    def as_register_payload(self) -> dict:
        return {
            "code": self.code,
            "name": self.name,
            "hostname": os.uname().nodename if hasattr(os, "uname") else self.code,
            "version": "1.0.0",
            "frameworks": ",".join(self.frameworks),
            "max_concurrency": self.max_concurrency,
        }
