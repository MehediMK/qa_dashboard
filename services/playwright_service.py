# -*- coding: utf-8 -*-
"""Optional push client for a Playwright worker service.

The default production mode is pull-based: workers poll Odoo with their token.
This client is used when an operator configures a worker dispatch URL for
low-latency job notification. It never executes browser code inside Odoo.
"""
import json
import logging

import requests

from odoo.exceptions import UserError

from .url_guard import UnsafeUrlError, validate_public_url

_logger = logging.getLogger(__name__)


class PlaywrightWorkerClient:
    def __init__(self, base_url, token, timeout=15):
        self.base_url = (base_url or '').rstrip('/')
        self.token = token
        self.timeout = timeout

    def _request(self, method, path, payload=None):
        validate_public_url(self.base_url)
        headers = {'Content-Type': 'application/json'}
        if self.token:
            headers['Authorization'] = f'Bearer {self.token}'
        try:
            response = requests.request(
                method, self.base_url + path, headers=headers,
                json=payload, timeout=self.timeout,
            )
        except requests.RequestException as exc:
            raise UserError(f'Worker is unreachable: {exc}') from exc
        if response.status_code >= 400:
            raise UserError(f'Worker returned HTTP {response.status_code}: {response.text[:500]}')
        try:
            return response.json()
        except ValueError:
            return {'raw': response.text}

    def health(self):
        return self._request('GET', '/health')

    def submit(self, job_payload):
        return self._request('POST', '/jobs', job_payload)

    def cancel(self, job_id):
        return self._request('POST', f'/jobs/{job_id}/cancel', {})


def notify_worker(env, run):
    """Best-effort push notification. Pull workers do not need this."""
    url = env['ir.config_parameter'].sudo().get_param('qa_dashboard.worker_dispatch_url')
    token = env['ir.config_parameter'].sudo().get_param('qa_dashboard.worker_dispatch_token')
    if not url:
        return False
    try:
        from .execution_service import build_job_payload
        PlaywrightWorkerClient(url, token).submit(build_job_payload(env, run))
        return True
    except (UserError, UnsafeUrlError):
        _logger.warning('Unable to notify Playwright worker', exc_info=True)
        return False
