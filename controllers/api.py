# -*- coding: utf-8 -*-
import json
import logging

from odoo import SUPERUSER_ID, fields, http
from odoo.exceptions import AccessError, UserError
from odoo.http import request

from ..services.dashboard_service import get_dashboard_data
from ..services.execution_service import (
    claim_job,
    process_result_callback,
    store_artifact,
)

_logger = logging.getLogger(__name__)
MAX_WORKER_PAYLOAD = 12 * 1024 * 1024


class QaApiController(http.Controller):

    # ------------------------------------------------------------------
    # Worker API
    # ------------------------------------------------------------------
    def _worker_payload(self):
        raw = request.httprequest.get_data(cache=False, as_text=False) or b'{}'
        if len(raw) > MAX_WORKER_PAYLOAD:
            raise UserError('Request payload is too large.')
        try:
            return json.loads(raw.decode('utf-8'))
        except (ValueError, UnicodeDecodeError) as exc:
            raise UserError('Invalid JSON payload.') from exc

    def _authenticate_worker(self, payload):
        token = request.httprequest.headers.get('X-QA-Worker-Token') or payload.get('token')
        worker = request.env(user=SUPERUSER_ID, su=True)['qa.execution.worker'].authenticate(token)
        if not worker:
            raise AccessError('Invalid worker token.')
        if worker.state == 'disabled':
            raise AccessError('This worker is disabled.')
        return worker

    def _worker_response(self, data, status=200):
        return request.make_json_response(data, status=status)

    def _worker_error(self, exc, status=400):
        return request.make_json_response({'ok': False, 'error': str(exc)}, status=status)

    @http.route('/qa/api/worker/register', type='http', auth='none', methods=['POST'],
                csrf=False, readonly=False)
    def worker_register(self, **kwargs):
        try:
            payload = self._worker_payload()
            worker = self._authenticate_worker(payload)
            worker.write({
                'hostname': payload.get('hostname') or worker.hostname,
                'worker_version': payload.get('version') or worker.worker_version,
                'frameworks': payload.get('frameworks') or worker.frameworks,
                'max_concurrency': int(payload.get('max_concurrency') or worker.max_concurrency),
                'state': 'online',
                'last_seen': fields.Datetime.now(),
            })
            worker.action_heartbeat()
            return self._worker_response({
                'ok': True,
                'worker_id': worker.id,
                'worker_name': worker.name,
                'poll_interval': int(request.env['ir.config_parameter'].sudo().get_param(
                    'qa_dashboard.worker_poll_interval', 5)),
            })
        except (AccessError, UserError, ValueError) as exc:
            return self._worker_error(exc, 401 if isinstance(exc, AccessError) else 400)

    @http.route('/qa/api/worker/heartbeat', type='http', auth='none', methods=['POST'],
                csrf=False, readonly=False)
    def worker_heartbeat(self, **kwargs):
        try:
            payload = self._worker_payload()
            worker = self._authenticate_worker(payload)
            worker.write({
                'last_seen': fields.Datetime.now(),
                'state': 'online' if not worker.active_jobs else 'busy',
            })
            return self._worker_response({'ok': True})
        except (AccessError, UserError) as exc:
            return self._worker_error(exc, 401 if isinstance(exc, AccessError) else 400)

    @http.route('/qa/api/worker/poll', type='http', auth='none', methods=['POST'],
                csrf=False, readonly=False)
    def worker_poll(self, **kwargs):
        try:
            payload = self._worker_payload()
            worker = self._authenticate_worker(payload)
            frameworks = payload.get('frameworks') or [
                item.strip() for item in (worker.frameworks or 'playwright').split(',') if item.strip()
            ]
            env = request.env(user=SUPERUSER_ID, su=True)
            worker.write({'last_seen': fields.Datetime.now()})
            job = claim_job(env, worker, frameworks)
            return self._worker_response({'ok': True, 'job': job})
        except (AccessError, UserError) as exc:
            return self._worker_error(exc, 401 if isinstance(exc, AccessError) else 400)

    @http.route('/qa/api/worker/result', type='http', auth='none', methods=['POST'],
                csrf=False, readonly=False)
    def worker_result(self, **kwargs):
        try:
            payload = self._worker_payload()
            worker = self._authenticate_worker(payload)
            env = request.env(user=SUPERUSER_ID, su=True)
            result = process_result_callback(env, worker, payload)
            return self._worker_response({'ok': True, **result})
        except (AccessError, UserError) as exc:
            return self._worker_error(exc, 401 if isinstance(exc, AccessError) else 400)

    @http.route('/qa/api/worker/artifact', type='http', auth='none', methods=['POST'],
                csrf=False, readonly=False)
    def worker_artifact(self, **kwargs):
        try:
            payload = self._worker_payload()
            worker = self._authenticate_worker(payload)
            env = request.env(user=SUPERUSER_ID, su=True)
            result = store_artifact(env, worker, payload)
            return self._worker_response({'ok': True, **result})
        except (AccessError, UserError) as exc:
            return self._worker_error(exc, 401 if isinstance(exc, AccessError) else 400)

    @http.route('/qa/api/worker/log', type='http', auth='none', methods=['POST'],
                csrf=False, readonly=False)
    def worker_log(self, **kwargs):
        try:
            payload = self._worker_payload()
            worker = self._authenticate_worker(payload)
            env = request.env(user=SUPERUSER_ID, su=True)
            run = env['qa.test.run'].browse(int(payload.get('job_id') or 0))
            if not run.exists():
                raise UserError('Unknown execution job.')
            if run.worker_id and run.worker_id != worker:
                raise UserError('This job is owned by another worker.')
            logs = payload.get('logs') or []
            for entry in logs[:500]:
                run._log(
                    entry.get('level') if entry.get('level') in ('debug', 'info', 'warning', 'error') else 'info',
                    str(entry.get('message') or '')[:4000],
                    source='worker',
                    metadata=entry.get('metadata'),
                )
            worker.write({'last_seen': fields.Datetime.now()})
            return self._worker_response({'ok': True, 'accepted': min(len(logs), 500)})
        except (AccessError, UserError, ValueError) as exc:
            return self._worker_error(exc, 401 if isinstance(exc, AccessError) else 400)

    # ------------------------------------------------------------------
    # Dashboard API
    # ------------------------------------------------------------------
    @http.route('/qa/api/dashboard', type='jsonrpc', auth='user', methods=['POST'])
    def dashboard(self, **kwargs):
        filters = kwargs.get('filters') or {}
        return get_dashboard_data(request.env, filters or {})

    @http.route('/qa/api/run/<int:run_id>', type='jsonrpc', auth='user', methods=['POST'])
    def run_status(self, run_id, **kwargs):
        run = request.env['qa.test.run'].browse(run_id)
        if not run.exists():
            raise UserError('Run not found.')
        run.check_access('read')
        return {
            'id': run.id,
            'reference': run.reference,
            'status': run.status,
            'progress': run.progress,
            'pass_rate': run.pass_rate,
            'total_count': run.total_count,
            'passed_count': run.passed_count,
            'failed_count': run.failed_count,
            'blocked_count': run.blocked_count,
            'skipped_count': run.skipped_count,
            'flaky_count': run.flaky_count,
            'not_run_count': run.not_run_count,
        }
