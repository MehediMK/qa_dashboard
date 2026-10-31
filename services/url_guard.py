# -*- coding: utf-8 -*-
"""URL validation helpers used by health checks, integrations and the worker.

The goal is to stop server-side request forgery (SSRF) against private networks,
loopback, link-local addresses and cloud metadata endpoints.
"""
import ipaddress
import socket
from urllib.parse import urlparse

BLOCKED_HOSTNAMES = {
    'localhost', 'localhost.localdomain', 'metadata.google.internal',
    'metadata', 'instance-data', '169.254.169.254',
}
BLOCKED_NETWORKS = [
    ipaddress.ip_network('0.0.0.0/8'),
    ipaddress.ip_network('10.0.0.0/8'),
    ipaddress.ip_network('100.64.0.0/10'),
    ipaddress.ip_network('127.0.0.0/8'),
    ipaddress.ip_network('169.254.0.0/16'),
    ipaddress.ip_network('172.16.0.0/12'),
    ipaddress.ip_network('192.0.0.0/24'),
    ipaddress.ip_network('192.0.2.0/24'),
    ipaddress.ip_network('192.168.0.0/16'),
    ipaddress.ip_network('198.18.0.0/15'),
    ipaddress.ip_network('198.51.100.0/24'),
    ipaddress.ip_network('203.0.113.0/24'),
    ipaddress.ip_network('224.0.0.0/4'),
    ipaddress.ip_network('240.0.0.0/4'),
    ipaddress.ip_network('::1/128'),
    ipaddress.ip_network('fc00::/7'),
    ipaddress.ip_network('fe80::/10'),
    ipaddress.ip_network('ff00::/8'),
    ipaddress.ip_network('::/128'),
]


class UnsafeUrlError(ValueError):
    """Raised when a URL is not safe to call from the server."""


def _is_blocked_ip(ip):
    try:
        address = ipaddress.ip_address(ip)
    except ValueError:
        return True
    if address.is_private or address.is_loopback or address.is_link_local:
        return True
    if address.is_multicast or address.is_reserved or address.is_unspecified:
        return True
    return any(address in network for network in BLOCKED_NETWORKS)


def validate_public_url(url, allow_private=False):
    """Validate an HTTP(S) URL and resolve its host to public IP addresses.

    Returns the normalised URL. Raises :class:`UnsafeUrlError` otherwise.
    """
    if not url or not isinstance(url, str):
        raise UnsafeUrlError('A URL is required.')
    url = url.strip()
    parsed = urlparse(url)
    if parsed.scheme not in ('http', 'https'):
        raise UnsafeUrlError('Only http and https URLs are allowed.')
    if parsed.username or parsed.password:
        raise UnsafeUrlError('Credentials in URLs are not allowed.')
    hostname = parsed.hostname
    if not hostname:
        raise UnsafeUrlError('The URL does not contain a hostname.')
    if hostname.lower().rstrip('.') in BLOCKED_HOSTNAMES:
        raise UnsafeUrlError('This hostname is not allowed.')
    if allow_private:
        return url
    try:
        infos = socket.getaddrinfo(hostname, parsed.port or (443 if parsed.scheme == 'https' else 80),
                                   proto=socket.IPPROTO_TCP)
    except socket.gaierror as exc:
        raise UnsafeUrlError('Unable to resolve the hostname.') from exc
    if not infos:
        raise UnsafeUrlError('The hostname did not resolve to an address.')
    for info in infos:
        ip = info[4][0]
        if _is_blocked_ip(ip):
            raise UnsafeUrlError('The URL resolves to a private or reserved network address.')
    return url
