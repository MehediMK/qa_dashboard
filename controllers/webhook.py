# -*- coding: utf-8 -*-
"""Inbound webhook endpoints.

Inbound traffic is authenticated with an HMAC signature (or a shared secret
for providers that do not sign payloads).  All handling is performed with the
superuser environment because the caller is an external system, never an Odoo
user; authorisation therefore relies exclusively on the verified secret.
"""
import hashlib
import hmac
import json
import logging
import time

from odoo import SUPERUSER_ID, fields, http
from odoo.http import request

_logger = logging.getLogger(__name__)

MAX_PAYLOAD = 2 * 1024 * 1024
MAX_CLOCK_SKEW = 300  # seconds


class QaWebhookController(http.Controller):

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _raw_body(self):
        raw = request.httprequest.get_data(cache=False, as_text=False) or b''
        if len(raw) > MAX_PAYLOAD:
            raise ValueError('Payload too large.')
        return raw

    @staticmethod
    def _json(raw):
        if not raw:
            return {}
        try:
            data = json.loads(raw.decode('utf-8'))
        except (ValueError, UnicodeDecodeError) as exc:
            raise ValueError('Invalid JSON payload.') from exc
        if not isinstance(data, dict):
            raise ValueError('Payload must be a JSON object.')
        return data

    @staticmethod
    def _signature_matches(secret, raw, provided):
        if not secret or not provided:
            return False
        expected = hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest()
        provided = provided.strip()
        if provided.startswith('sha256='):
            provided = provided[7:]
        return hmac.compare_digest(expected, provided)

    def _reject(self, message, status=403):
        return request.make_json_response({'ok': False, 'error': message}, status=status)

    def _accept(self, data=None, status=200):
        payload = {'ok': True}
        if data:
            payload.update(data)
        return request.make_json_response(payload, status=status)

    # ------------------------------------------------------------------
    # Generic inbound webhook
    # ------------------------------------------------------------------
    @http.route('/qa/webhook/<int:webhook_id>', type='http', auth='none',
                methods=['POST'], csrf=False, save_session=False, readonly=False)
    def inbound(self, webhook_id, **kwargs):
        try:
            raw = self._raw_body()
        except ValueError as exc:
            return self._reject(str(exc), 413)

        env = request.env(user=SUPERUSER_ID, su=True)
        webhook = env['qa.webhook'].browse(webhook_id)
        if not webhook.exists() or not webhook.active or webhook.direction != 'incoming':
            return self._reject('Unknown webhook.', 404)

        signature = (
            request.httprequest.headers.get('X-QA-Signature')
            or request.httprequest.headers.get('X-Hub-Signature-256')
            or request.httprequest.headers.get('X-Gitlab-Token')
            or request.httprequest.args.get('signature')
        )
        if not self._signature_matches(webhook.secret, raw, signature):
            _logger.warning('Rejected unsigned inbound webhook %s from %s',
                            webhook_id, request.httprequest.remote_addr)
            return self._reject('Invalid signature.')

        try:
            payload = self._json(raw)
        except ValueError as exc:
            return self._reject(str(exc), 400)

        event = (
            request.httprequest.headers.get('X-QA-Event')
            or payload.get('event')
            or 'webhook.received'
        )
        try:
            result = self._handle_event(env, webhook, event, payload)
        except Exception as exc:  # never leak internals to the caller
            _logger.exception('Inbound webhook %s failed', webhook_id)
            env['qa.webhook.log'].sudo().create({
                'webhook_id': webhook.id,
                'direction': 'incoming',
                'event': event,
                'payload': raw.decode('utf-8', errors='replace')[:20000],
                'success': False,
                'error': str(exc)[:4000],
                'company_id': webhook.company_id.id,
            })
            return self._reject('Webhook processing failed.', 500)

        env['qa.webhook.log'].sudo().create({
            'webhook_id': webhook.id,
            'direction': 'incoming',
            'event': event,
            'payload': raw.decode('utf-8', errors='replace')[:20000],
            'response_code': 200,
            'success': True,
            'company_id': webhook.company_id.id,
        })
        webhook.sudo().write({'last_delivery': fields.Datetime.now(), 'state': 'active'})
        return self._accept(result)

    def _handle_event(self, env, webhook, event, payload):
        data = payload.get('payload') if isinstance(payload.get('payload'), dict) else payload
        if event in ('ping', 'webhook.test'):
            return {'message': 'pong'}
        if event in ('run.trigger', 'run.requested'):
            return self._trigger_run(env, webhook, data)
        if event in ('bug.updated', 'bug.sync', 'issue.updated'):
            return self._sync_bug(env, webhook, data)
        if event in ('review.decision', 'review.updated'):
            return {'message': 'Review events are recorded only.'}
        return {'message': f'Event {event} recorded.'}

    def _trigger_run(self, env, webhook, data):
        run = env['qa.test.run'].browse(int(data.get('run_id') or 0))
        if not run.exists() or run.company_id != webhook.company_id:
            raise ValueError('Unknown run.')
        if run.status not in ('draft', 'queued'):
            return {'message': 'Run is not in a triggerable state.', 'run_id': run.id}
        run.sudo().action_queue()
        return {'run_id': run.id, 'status': run.status}

    def _sync_bug(self, env, webhook, data):
        reference = data.get('reference') or data.get('bug_reference')
        bug = env['qa.bug'].browse(0)
        if reference:
            bug = env['qa.bug'].search([
                ('reference', '=', reference), ('company_id', '=', webhook.company_id.id),
            ], limit=1)
        if not bug and data.get('bug_id'):
            candidate = env['qa.bug'].browse(int(data['bug_id']))
            if candidate.exists() and candidate.company_id == webhook.company_id:
                bug = candidate
        if not bug:
            return {'message': 'No matching bug.'}
        new_status = data.get('status')
        allowed = dict(env['qa.bug']._fields['status'].selection)
        if new_status in allowed and bug.status != new_status:
            bug.sudo().write({'status': new_status})
            bug.sudo().message_post(body=f'Status synchronised from webhook: {new_status}.')
        return {'bug_id': bug.id, 'reference': bug.reference, 'status': bug.status}

    # ------------------------------------------------------------------
    # Jira / Git provider callbacks
    # ------------------------------------------------------------------
    @http.route('/qa/webhook/jira/<int:integration_id>', type='http', auth='none',
                methods=['POST'], csrf=False, save_session=False, readonly=False)
    def jira_callback(self, integration_id, **kwargs):
        try:
            raw = self._raw_body()
            payload = self._json(raw)
        except ValueError as exc:
            return self._reject(str(exc), 400)

        env = request.env(user=SUPERUSER_ID, su=True)
        integration = env['qa.integration'].browse(integration_id)
        if (not integration.exists() or integration.type != 'jira'
                or not integration.active):
            return self._reject('Unknown integration.', 404)

        provided = (
            request.httprequest.headers.get('X-QA-Signature')
            or request.httprequest.args.get('token')
            or payload.get('token')
        )
        if not self._signature_matches(integration.secret, raw, provided):
            return self._reject('Invalid signature.')

        issue = payload.get('issue') or {}
        key = issue.get('key') or payload.get('issue_key')
        status_name = ((issue.get('fields') or {}).get('status') or {}).get('name') \
            or payload.get('status')
        if not key:
            return self._accept({'message': 'No issue key in payload.'})

        bug = env['qa.bug'].search([('jira_id', '=', key)], limit=1)
        if not bug:
            return self._accept({'message': f'No bug linked to {key}.'})
        if status_name:
            bug.sudo().message_post(
                body=f'Jira status update received: {status_name}.')
            bug.sudo().write({'jira_url': issue.get('self') or bug.jira_url})
        env['qa.webhook.log'].sudo().create({
            'webhook_id': False,
            'direction': 'incoming',
            'event': 'jira.issue_updated',
            'payload': raw.decode('utf-8', errors='replace')[:20000],
            'response_code': 200,
            'success': True,
            'company_id': bug.company_id.id,
        })
        return self._accept({'bug_id': bug.id, 'reference': bug.reference})

    @http.route('/qa/webhook/git/<string:provider>/<int:integration_id>', type='http',
                auth='none', methods=['POST'], csrf=False, save_session=False, readonly=False)
    def git_callback(self, provider, integration_id, **kwargs):
        try:
            raw = self._raw_body()
            payload = self._json(raw)
        except ValueError as exc:
            return self._reject(str(exc), 400)

        env = request.env(user=SUPERUSER_ID, su=True)
        integration = env['qa.integration'].browse(integration_id)
        if (not integration.exists() or integration.type != provider
                or not integration.active):
            return self._reject('Unknown integration.', 404)

        provided = (
            request.httprequest.headers.get('X-Hub-Signature-256')
            or request.httprequest.headers.get('X-Gitlab-Token')
            or request.httprequest.args.get('token')
        )
        if not self._signature_matches(integration.secret, raw, provided):
            return self._reject('Invalid signature.')

        event = request.httprequest.headers.get('X-GitHub-Event') or \
            payload.get('object_kind') or 'push'
        env['qa.webhook.log'].sudo().create({
            'webhook_id': False,
            'direction': 'incoming',
            'event': f'{provider}.{event}',
            'payload': raw.decode('utf-8', errors='replace')[:20000],
            'response_code': 200,
            'success': True,
            'company_id': integration.company_id.id,
        })
        return self._accept({'message': f'{provider} event {event} recorded.'})
