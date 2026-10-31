"""Playwright execution engine for the standalone worker."""
from __future__ import annotations

import asyncio
import base64
import hashlib
import logging
import mimetypes
import os
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin

from playwright.async_api import async_playwright

from .client import OdooClient, WorkerError
from .config import Config
from .security import UnsafeUrlError, assert_safe_url, make_route_handler

_LOGGER = logging.getLogger(__name__)


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


class PlaywrightRunner:
    def __init__(self, config: Config, client: OdooClient) -> None:
        self.config = config
        self.client = client
        self._browser = None
        self._playwright = None

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------
    async def start(self) -> None:
        self._playwright = await async_playwright().start()
        launcher = getattr(self._playwright, self.config.browser, None)
        if launcher is None:
            raise WorkerError(f"Unsupported browser: {self.config.browser}")
        self._browser = await launcher.launch(
            headless=self.config.headless,
            args=["--no-sandbox", "--disable-dev-shm-usage"],
        )
        _LOGGER.info("Browser %s started (headless=%s)",
                     self.config.browser, self.config.headless)

    async def stop(self) -> None:
        if self._browser is not None:
            await self._browser.close()
            self._browser = None
        if self._playwright is not None:
            await self._playwright.stop()
            self._playwright = None

    # ------------------------------------------------------------------
    # Job execution
    # ------------------------------------------------------------------
    async def run_job(self, job: dict) -> None:
        job_id = int(job["job_id"])
        _LOGGER.info("Starting job %s (%s, %s cases)",
                     job.get("reference"), job_id, len(job.get("cases") or []))
        await self._log(job_id, "info", f"Worker started job {job.get('reference') or job_id}.")
        try:
            base_url = job.get("base_url") or ""
            if base_url:
                assert_safe_url(base_url, self.config.allow_private_hosts)
        except UnsafeUrlError as exc:
            await self._log(job_id, "error", f"Unsafe base URL rejected: {exc}")
            await self._submit_blocked(job, f"Unsafe base URL: {exc}")
            return

        cases = job.get("cases") or []
        if not cases:
            await self.client.submit_results(job_id, [], complete=True)
            return

        for index, case in enumerate(cases):
            result = await self._run_case_with_retries(job, case)
            try:
                await self.client.submit_results(job_id, [result], complete=False)
            except WorkerError as exc:
                _LOGGER.warning("Could not submit result for %s: %s",
                                case.get("case_code"), exc)
            progress = int(((index + 1) / len(cases)) * 100)
            await self._log(job_id, "info", f"Progress {progress}% — {case.get('case_code')} "
                                       f"{result['status']}.")

        await self.client.submit_results(job_id, [], complete=True)
        await self._log(job_id, "info", f"Worker finished job {job.get('reference') or job_id}.")

    async def _run_case_with_retries(self, job: dict, case: dict) -> dict:
        attempts = max(0, int(job.get("retries") or self.config.max_retries))
        result = None
        for attempt in range(attempts + 1):
            result = await self._run_case(job, case)
            result["retry_count"] = attempt
            if result["status"] == "passed":
                break
            if attempt < attempts:
                await self._log(int(job["job_id"]), "warning",
                                f"Retrying {case.get('case_code')} "
                                f"({attempt + 1}/{attempts}).")
                await asyncio.sleep(1)
        return result

    async def _run_case(self, job: dict, case: dict) -> dict:
        result_uid = case.get("result_uid")
        started_at = utc_now()
        started = time.monotonic()
        steps_payload: list[dict] = []
        status = "passed"
        actual_result = ""
        page = None
        context = None
        trace_path = None
        case_dir = self.config.artifacts_dir / str(job["job_id"]) / str(result_uid)
        case_dir.mkdir(parents=True, exist_ok=True)

        try:
            context = await self._browser.new_context(
                ignore_https_errors=not job.get("verify_ssl", self.config.verify_ssl),
                viewport={"width": 1440, "height": 900},
                user_agent="Odoo-QA-Playwright/1.0",
            )
            await context.route("**/*", make_route_handler(self.config.allow_private_hosts))
            headers = job.get("environment_headers") or {}
            if headers:
                await context.set_extra_http_headers({str(k): str(v) for k, v in headers.items()})
            try:
                await context.tracing.start(screenshots=True, snapshots=True, sources=False)
            except Exception:
                pass

            page = await context.new_page()
            page.set_default_timeout(30_000)
            base_url = job.get("base_url") or ""

            for step in case.get("steps") or []:
                step_started = time.monotonic()
                step_payload = {
                    "sequence": step.get("sequence"),
                    "status": "passed",
                    "actual_result": "",
                    "duration": 0.0,
                    "error_message": "",
                    "log": "",
                }
                if status != "passed":
                    step_payload["status"] = "skipped"
                    steps_payload.append(step_payload)
                    continue
                try:
                    message = await self._execute_step(page, step, base_url)
                    step_payload["actual_result"] = message or "Step completed."
                except asyncio.TimeoutError:
                    status = "failed"
                    step_payload["status"] = "failed"
                    step_payload["error_message"] = (
                        f"Step timed out after {step.get('timeout') or 30}s."
                    )
                except Exception as exc:  # noqa: BLE001 - report any browser failure
                    status = "failed"
                    step_payload["status"] = "failed"
                    step_payload["error_message"] = str(exc)[:2000]
                    step_payload["log"] = traceback.format_exc()[-4000:]
                finally:
                    step_payload["duration"] = round(time.monotonic() - step_started, 3)
                    steps_payload.append(step_payload)

            if not steps_payload:
                status = "skipped"
                actual_result = "No executable steps were provided."

            if status == "failed":
                actual_result = next(
                    (step["error_message"] for step in steps_payload
                     if step["status"] == "failed"),
                    "One or more steps failed.",
                )
                await self._capture_failure_artifacts(job, result_uid, page, context, case_dir)
            elif status == "passed":
                actual_result = "All steps passed."

            try:
                trace_path = case_dir / "trace.zip"
                if status == "failed":
                    await context.tracing.stop(path=str(trace_path))
                else:
                    await context.tracing.stop()
            except Exception:
                trace_path = None

        except UnsafeUrlError as exc:
            status = "blocked"
            actual_result = f"Blocked by SSRF protection: {exc}"
        except Exception as exc:  # noqa: BLE001
            status = "blocked"
            actual_result = f"Worker error: {exc}"
            _LOGGER.exception("Case %s failed to execute", case.get("case_code"))
        finally:
            if context is not None:
                try:
                    await context.close()
                except Exception:
                    pass

        if trace_path and trace_path.exists():
            await self._upload_file(job, result_uid, trace_path, "trace",
                                    "Playwright trace", "application/zip")

        return {
            "result_uid": result_uid,
            "status": status,
            "actual_result": actual_result[:4000],
            "duration": round(time.monotonic() - started, 3),
            "started_at": started_at,
            "finished_at": utc_now(),
            "retry_count": 0,
            "steps": steps_payload,
        }

    # ------------------------------------------------------------------
    # Step actions
    # ------------------------------------------------------------------
    async def _execute_step(self, page, step: dict, base_url: str) -> str:
        action = (step.get("automation_action") or "custom").lower()
        selector = (step.get("selector") or "").strip()
        input_data = step.get("input_data") or ""
        timeout = max(1, int(step.get("timeout") or 30)) * 1000

        if action == "goto":
            target = selector or input_data or "/"
            if not target.startswith(("http://", "https://")):
                target = urljoin(base_url.rstrip("/") + "/", target.lstrip("/"))
            assert_safe_url(target, self.config.allow_private_hosts)
            response = await page.goto(target, wait_until="domcontentloaded", timeout=timeout)
            if response is not None and response.status >= 400:
                raise RuntimeError(f"Navigation returned HTTP {response.status} for {target}.")
            return f"Navigated to {target} (HTTP {response.status if response else 'n/a'})."

        if not selector:
            raise RuntimeError(f"Step action '{action}' requires a selector.")

        if action == "click":
            await page.click(selector, timeout=timeout)
            return f"Clicked {selector}."
        if action == "fill":
            await page.fill(selector, input_data, timeout=timeout)
            return f"Filled {selector}."
        if action == "select":
            await page.select_option(selector, input_data, timeout=timeout)
            return f"Selected {input_data!r} in {selector}."
        if action == "check":
            await page.check(selector, timeout=timeout)
            return f"Checked {selector}."
        if action == "assert_visible":
            await page.wait_for_selector(selector, state="visible", timeout=timeout)
            return f"{selector} is visible."
        if action == "assert_text":
            await page.wait_for_selector(selector, state="visible", timeout=timeout)
            text = await page.inner_text(selector)
            expected = input_data or step.get("expected_result") or ""
            if expected and expected not in text:
                raise AssertionError(f"Expected {expected!r} in {text!r}.")
            return f"Text assertion passed for {selector}."
        if action == "wait":
            if selector:
                await page.wait_for_selector(selector, state="visible", timeout=timeout)
                return f"{selector} became visible."
            await page.wait_for_timeout(min(timeout, 60_000))
            return "Wait completed."
        if action == "custom":
            # Custom steps are recorded for humans; when a selector is present we
            # perform a conservative click so the script still makes progress.
            if selector:
                await page.click(selector, timeout=timeout)
                return f"Custom step clicked {selector}."
            return "Custom step recorded (no browser action)."

        raise RuntimeError(f"Unsupported automation action: {action}")

    # ------------------------------------------------------------------
    # Artifacts and logs
    # ------------------------------------------------------------------
    async def _capture_failure_artifacts(self, job: dict, result_uid: str, page, context,
                                         case_dir: Path) -> None:
        if page is None:
            return
        try:
            screenshot = await page.screenshot(full_page=True, type="png")
            path = case_dir / "failure.png"
            path.write_bytes(screenshot)
            await self._upload_bytes(job, result_uid, path.name, screenshot,
                                     "screenshot", "Failure screenshot", "image/png")
        except Exception:
            _LOGGER.debug("Screenshot capture failed", exc_info=True)

        try:
            html = await page.content()
            path = case_dir / "page.html"
            path.write_text(html, encoding="utf-8")
            await self._upload_bytes(job, result_uid, path.name, html.encode("utf-8"),
                                     "log", "Failure page HTML", "text/html")
        except Exception:
            _LOGGER.debug("HTML capture failed", exc_info=True)

    async def _upload_file(self, job: dict, result_uid: str, path: Path, artifact_type: str,
                           name: str, mime_type: str | None = None) -> None:
        try:
            await self._upload_bytes(job, result_uid, path.name, path.read_bytes(),
                                     artifact_type, name,
                                     mime_type or mimetypes.guess_type(path.name)[0]
                                     or "application/octet-stream")
        except Exception:
            _LOGGER.warning("Could not upload artifact %s", path, exc_info=True)

    async def _upload_bytes(self, job: dict, result_uid: str, file_name: str, content: bytes,
                            artifact_type: str, name: str, mime_type: str) -> None:
        checksum = hashlib.sha256(content).hexdigest()
        await self.client.upload_artifact(
            int(job["job_id"]),
            result_uid,
            name,
            file_name,
            base64.b64encode(content).decode("ascii"),
            checksum,
            mime_type,
            artifact_type,
        )

    async def _submit_blocked(self, job: dict, message: str) -> None:
        results = [{
            "result_uid": case.get("result_uid"),
            "status": "blocked",
            "actual_result": message,
            "duration": 0.0,
            "started_at": utc_now(),
            "finished_at": utc_now(),
            "retry_count": 0,
            "steps": [],
        } for case in job.get("cases") or []]
        if results:
            await self.client.submit_results(int(job["job_id"]), results, complete=False)
        await self.client.submit_results(int(job["job_id"]), [], complete=True)

    async def _log(self, job_id: int, level: str, message: str) -> None:
        _LOGGER.log(getattr(logging, level.upper(), logging.INFO), message)
        try:
            await self.client.log(job_id, [{
                "level": level,
                "message": message,
                "metadata": {"worker": self.config.code},
            }])
        except Exception:
            # Logging is best-effort and must never break execution.
            _LOGGER.debug("Could not send worker log to Odoo", exc_info=True)
