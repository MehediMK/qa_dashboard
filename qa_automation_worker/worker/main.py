"""Entry point for the standalone Playwright automation worker."""
from __future__ import annotations

import asyncio
import logging
import signal
import sys

from .client import OdooClient, WorkerAuthError, WorkerError
from .config import Config
from .runner import PlaywrightRunner

_LOGGER = logging.getLogger("qa_worker")


def configure_logging() -> None:
    level = (sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].startswith("--log=") else "")
    level = level.split("=", 1)[1].upper() if level else "INFO"
    logging.basicConfig(
        level=getattr(logging, level, logging.INFO),
        format="%(asctime)s %(levelname)-7s %(name)s: %(message)s",
    )
    logging.getLogger("playwright").setLevel(logging.WARNING)


async def heartbeat_loop(client: OdooClient, config: Config, stop: asyncio.Event) -> None:
    while not stop.is_set():
        try:
            await client.heartbeat()
        except WorkerAuthError:
            _LOGGER.error("Heartbeat rejected: worker token is invalid or disabled.")
            stop.set()
            return
        except Exception as exc:  # noqa: BLE001 - keep the worker alive
            _LOGGER.warning("Heartbeat failed: %s", exc)
        try:
            await asyncio.wait_for(stop.wait(), timeout=config.heartbeat_interval)
        except asyncio.TimeoutError:
            continue


async def run() -> int:
    configure_logging()
    try:
        config = Config.from_env()
    except ValueError as exc:
        _LOGGER.error("Configuration error: %s", exc)
        return 2

    client = OdooClient(config.odoo_url, config.token, timeout=config.request_timeout)
    runner = PlaywrightRunner(config, client)
    stop = asyncio.Event()

    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, stop.set)
        except NotImplementedError:
            pass

    try:
        await runner.start()
    except Exception as exc:  # noqa: BLE001
        _LOGGER.error("Could not start browser: %s", exc)
        return 3

    registered = False
    while not stop.is_set() and not registered:
        try:
            info = await client.register(config.as_register_payload())
            _LOGGER.info("Registered worker %s (%s)", info.get("worker_name"), info.get("worker_id"))
            registered = True
        except WorkerAuthError as exc:
            _LOGGER.error("Registration rejected: %s", exc)
            await runner.stop()
            return 4
        except Exception as exc:  # noqa: BLE001
            _LOGGER.warning("Registration failed, retrying in 10s: %s", exc)
            try:
                await asyncio.wait_for(stop.wait(), timeout=10)
            except asyncio.TimeoutError:
                pass

    heartbeat_task = asyncio.create_task(heartbeat_loop(client, config, stop))
    _LOGGER.info("Worker ready; polling %s every %.1fs", config.odoo_url, config.poll_interval)

    backoff = config.poll_interval
    try:
        while not stop.is_set():
            try:
                job = await client.poll(list(config.frameworks))
                backoff = config.poll_interval
                if job:
                    await runner.run_job(job)
                    continue
            except WorkerAuthError as exc:
                _LOGGER.error("Polling rejected: %s", exc)
                break
            except WorkerError as exc:
                _LOGGER.warning("Polling error: %s", exc)
                backoff = min(backoff * 2, 60)
            except Exception as exc:  # noqa: BLE001
                _LOGGER.exception("Unexpected worker error: %s", exc)
                backoff = min(backoff * 2, 60)
            try:
                await asyncio.wait_for(stop.wait(), timeout=backoff)
            except asyncio.TimeoutError:
                pass
    finally:
        stop.set()
        heartbeat_task.cancel()
        try:
            await heartbeat_task
        except (asyncio.CancelledError, Exception):
            pass
        await runner.stop()
        _LOGGER.info("Worker stopped.")
    return 0


def main() -> None:
    try:
        raise SystemExit(asyncio.run(run()))
    except KeyboardInterrupt:
        raise SystemExit(130)


if __name__ == "__main__":
    main()
