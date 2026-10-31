"""SSRF protections for the automation worker.

Odoo validates URLs when they are saved, but a redirect or a malicious page can
still point the browser at an internal service.  Every browser request is
therefore checked against this module before it leaves the worker.
"""
from __future__ import annotations

import asyncio
import ipaddress
import logging
import socket
from urllib.parse import urlparse

_LOGGER = logging.getLogger(__name__)

BLOCKED_HOSTNAMES = {
    "localhost",
    "localhost.localdomain",
    "metadata.google.internal",
    "metadata",
}

BLOCKED_NETWORKS = [
    ipaddress.ip_network("0.0.0.0/8"),
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("100.64.0.0/10"),
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("169.254.0.0/16"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.0.0.0/24"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("198.18.0.0/15"),
    ipaddress.ip_network("224.0.0.0/4"),
    ipaddress.ip_network("240.0.0.0/4"),
    ipaddress.ip_network("::1/128"),
    ipaddress.ip_network("fc00::/7"),
    ipaddress.ip_network("fe80::/10"),
    ipaddress.ip_network("ff00::/8"),
]


class UnsafeUrlError(ValueError):
    pass


def _is_blocked_ip(value: str) -> bool:
    try:
        address = ipaddress.ip_address(value)
    except ValueError:
        return True
    if address.is_private or address.is_loopback or address.is_link_local:
        return True
    if address.is_multicast or address.is_reserved or address.is_unspecified:
        return True
    return any(address in network for network in BLOCKED_NETWORKS)


def assert_safe_url(url: str, allow_private: bool = False) -> None:
    """Raise :class:`UnsafeUrlError` when *url* is not a safe public HTTP URL."""
    parsed = urlparse(url or "")
    if parsed.scheme not in ("http", "https"):
        raise UnsafeUrlError(f"Unsupported URL scheme: {parsed.scheme or 'none'}")
    host = (parsed.hostname or "").strip().lower()
    if not host:
        raise UnsafeUrlError("URL has no hostname.")
    if allow_private:
        return
    if host in BLOCKED_HOSTNAMES or host.endswith(".localhost") or host.endswith(".internal"):
        raise UnsafeUrlError(f"Blocked hostname: {host}")
    try:
        infos = socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80),
                                   proto=socket.IPPROTO_TCP)
    except socket.gaierror as exc:
        raise UnsafeUrlError(f"Unable to resolve host {host}: {exc}") from exc
    for info in infos:
        address = info[4][0]
        if _is_blocked_ip(address):
            raise UnsafeUrlError(f"Blocked address {address} for host {host}")


async def assert_safe_url_async(url: str, allow_private: bool = False) -> None:
    loop = asyncio.get_running_loop()
    await loop.run_in_executor(None, assert_safe_url, url, allow_private)


def make_route_handler(allow_private: bool = False):
    """Return a Playwright route handler that aborts unsafe requests."""
    cache: dict[str, bool] = {}

    async def handler(route):
        url = route.request.url
        if url.startswith(("data:", "about:", "blob:")):
            await route.continue_()
            return
        host = (urlparse(url).hostname or "").lower()
        allowed = cache.get(host)
        if allowed is None:
            try:
                await assert_safe_url_async(url, allow_private)
                allowed = True
            except UnsafeUrlError as exc:
                _LOGGER.warning("Blocked browser request to %s: %s", url, exc)
                allowed = False
            cache[host] = allowed
        if allowed:
            await route.continue_()
        else:
            await route.abort("blockedbyclient")

    return handler
