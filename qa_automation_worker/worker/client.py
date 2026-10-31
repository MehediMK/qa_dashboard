"""HTTP client used by the worker to talk to the Odoo QA endpoints."""
from __future__ import annotations

import asyncio
import logging
import time
from typing import Any

import requests

_LOGGER = logging.getLogger(__name__)


class WorkerError(RuntimeError):
    """Raised when the Odoo endpoint returns an unexpected response."""


class WorkerAuthError(WorkerError):
    """Raised when the worker token is rejected."""


class OdooClient:
    def __init__(self, base_url: str, token: str, timeout: float = 30.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({
            "X-QA-Worker-Token": token,
            "Accept": "application/json",
            "User-Agent": "qa-dashboard-worker/1.0",
        })

    # ------------------------------------------------------------------
    # Low-level transport
    # ------------------------------------------------------------------
    def _post(self, path: str, payload: dict[str, Any], *, retries: int = 3) -> dict[str, Any]:
        url = f"{self.base_url}{path}"
        last_error: Exception | None = None
        for attempt in range(1, retries + 1):
            try:
                response = self.session.post(url, json=payload, timeout=self.timeout)
            except requests.RequestException as exc:
                last_error = exc
                _LOGGER.warning("POST %s failed (attempt %s/%s): %s", path, attempt, retries, exc)
                time.sleep(min(2 ** attempt, 10))
                continue

            if response.status_code in (401, 403):
                raise WorkerAuthError(
                    f"Worker token rejected by {path}: {response.text[:300]}"
                )
            if response.status_code >= 500:
                last_error = WorkerError(f"HTTP {response.status_code}: {response.text[:300]}")
                _LOGGER.warning("POST %s returned %s (attempt %s/%s)",
                                path, response.status_code, attempt, retries)
                time.sleep(min(2 ** attempt, 10))
                continue
            try:
                data = response.json()
            except ValueError as exc:
                raise WorkerError(f"Invalid JSON from {path}: {response.text[:300]}") from exc
            if response.status_code >= 400 or not data.get("ok", False):
                raise WorkerError(
                    f"Request to {path} failed ({response.status_code}): "
                    f"{data.get('error') or response.text[:300]}"
                )
            return data
        raise WorkerError(f"Unable to reach {path}: {last_error}")

    # ------------------------------------------------------------------
    # Protocol
    # ------------------------------------------------------------------
    async def _post_async(self, path: str, payload: dict[str, Any],
                          *, retries: int = 3) -> dict[str, Any]:
        return await asyncio.to_thread(self._post, path, payload, retries=retries)

    async def register(self, payload: dict[str, Any]) -> dict[str, Any]:
        return await self._post_async("/qa/api/worker/register", payload)

    async def heartbeat(self) -> dict[str, Any]:
        return await self._post_async("/qa/api/worker/heartbeat", {})

    async def poll(self, frameworks: list[str]) -> dict[str, Any] | None:
        data = await self._post_async("/qa/api/worker/poll", {"frameworks": frameworks})
        return data.get("job")

    async def submit_results(self, job_id: int, results: list[dict[str, Any]],
                             *, complete: bool = False) -> dict[str, Any]:
        return await self._post_async("/qa/api/worker/result", {
            "job_id": job_id,
            "results": results,
            "complete": complete,
        })

    async def upload_artifact(self, job_id: int, result_uid: str, name: str, file_name: str,
                              content_b64: str, checksum: str, mime_type: str,
                              artifact_type: str = "other") -> dict[str, Any]:
        return await self._post_async("/qa/api/worker/artifact", {
            "job_id": job_id,
            "result_uid": result_uid,
            "name": name,
            "file_name": file_name,
            "content": content_b64,
            "checksum": checksum,
            "mime_type": mime_type,
            "artifact_type": artifact_type,
        })

    async def log(self, job_id: int, entries: list[dict[str, Any]]) -> dict[str, Any]:
        return await self._post_async("/qa/api/worker/log", {"job_id": job_id, "logs": entries})
