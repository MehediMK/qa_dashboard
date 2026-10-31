# -*- coding: utf-8 -*-
import base64
import hashlib
import hmac
import json
import logging
import time

import requests

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError

from ..services.url_guard import UnsafeUrlError, validate_public_url

_logger = logging.getLogger(__name__)


class QaIntegration(models.Model):
    _name = 'qa.integration'
    _description = 'QA Integration'
    _inherit = ['mail.thread', 'qa.audit.mixin']
    _order = 'type, name'

    name = fields.Char(required=True)
    type = fields.Selection([
        ('jira', 'Jira'),
        ('slack', 'Slack'),
        ('github', 'GitHub'),
        ('gitlab', 'GitLab'),
        ('webhook', 'Generic Webhook'),
        ('ai', 'AI Provider'),
    ], required=True, default='jira', tracking=True)
    active = fields.Boolean(default=True)
    company_id = fields.Many2one('res.company', required=True, index=True,
                                 default=lambda self: self.env.company)
    base_url = fields.Char(help='Jira base URL, API endpoint or repository API URL.')
    username = fields.Char()
    api_token = fields.Char(groups='qa_dashboard.group_qa_admin',
                            help='Stored server-side and never returned to non-admin users.')
    project_key = fields.Char(help='Jira project key or repository path.')
    channel = fields.Char(help='Slack channel or notification channel label.')
    webhook_url = fields.Char()
    secret = fields.Char(groups='qa_dashboard.group_qa_admin')
    jira_issue_type = fields.Char(default='Bug')
    sync_enabled = fields.Boolean(default=True)
    last_sync = fields.Datetime(readonly=True)
    last_status = fields.Selection([
        ('unknown', 'Unknown'), ('ok', 'OK'), ('error', 'Error'),
    ], default='unknown', readonly=True)
    last_error = fields.Text(readonly=True)
    log_ids = fields.One2many('qa.integration.log', 'integration_id', string='Logs')

    @api.constrains('base_url', 'webhook_url')
    def _check_urls(self):
        for integration in self:
            for url in (integration.base_url, integration.webhook_url):
                if url:
                    try:
                        validate_public_url(url)
                    except UnsafeUrlError as exc:
                        raise ValidationError(str(exc)) from exc

    def _headers(self):
        headers = {'Content-Type': 'application/json', 'Accept': 'application/json'}
        if self.api_token and self.type in ('github', 'gitlab'):
            headers['Authorization'] = f'Bearer {self.api_token}'
        return headers

    def _log(self, operation, request_data=None, response_code=None, response_body=None,
             success=True, error=None, duration=None):
        self.ensure_one()
        return self.env['qa.integration.log'].create({
            'integration_id': self.id,
            'operation': operation,
            'request_data': json.dumps(request_data, default=str)[:20000] if request_data else False,
            'response_code': response_code or 0,
            'response_body': (response_body or '')[:20000],
            'success': success,
            'error': error,
            'duration': duration or 0.0,
            'company_id': self.company_id.id,
        })

    def action_test_connection(self):
        for integration in self:
            started = time.time()
            try:
                if integration.type == 'jira':
                    validate_public_url(integration.base_url)
                    response = requests.get(
                        integration.base_url.rstrip('/') + '/rest/api/2/myself',
                        auth=(integration.username or '', integration.api_token or ''),
                        timeout=15, headers=integration._headers(),
                    )
                    success = response.status_code < 400
                    integration._finish_test(success, response, started)
                elif integration.type == 'slack':
                    validate_public_url(integration.webhook_url)
                    response = requests.post(
                        integration.webhook_url,
                        json={'text': 'QA Dashboard connection test'},
                        timeout=15,
                    )
                    integration._finish_test(response.status_code < 400, response, started)
                elif integration.type in ('github', 'gitlab'):
                    validate_public_url(integration.base_url)
                    response = requests.get(integration.base_url, headers=integration._headers(),
                                            timeout=15)
                    integration._finish_test(response.status_code < 400, response, started)
                elif integration.type == 'webhook':
                    validate_public_url(integration.webhook_url)
                    response = requests.post(integration.webhook_url,
                                             json={'event': 'qa.test', 'source': 'odoo'},
                                             timeout=15)
                    integration._finish_test(response.status_code < 400, response, started)
                else:
                    integration.write({'last_status': 'ok', 'last_error': False,
                                       'last_sync': fields.Datetime.now()})
            except (UnsafeUrlError, requests.RequestException, ValueError) as exc:
                integration.write({'last_status': 'error', 'last_error': str(exc)[:2000],
                                   'last_sync': fields.Datetime.now()})
                integration._log('test_connection', success=False, error=str(exc),
                                 duration=time.time() - started)
        return True

    def _finish_test(self, success, response, started):
        self.ensure_one()
        self.write({
            'last_status': 'ok' if success else 'error',
            'last_error': False if success else (response.text or '')[:2000],
            'last_sync': fields.Datetime.now(),
        })
        self._log('test_connection', response_code=response.status_code,
                  response_body=response.text, success=success,
                  error=None if success else response.text,
                  duration=time.time() - started)

    def create_jira_issue(self, bug):
        self.ensure_one()
        if self.type != 'jira':
            raise UserError('This integration is not a Jira integration.')
        if not self.base_url or not self.project_key:
            raise UserError('Jira base URL and project key are required.')
        if bug.jira_id:
            raise UserError('This bug already has a Jira issue.')
        validate_public_url(self.base_url)
        payload = {
            'fields': {
                'project': {'key': self.project_key},
                'summary': f'[{bug.reference}] {bug.name}',
                'description': (
                    f'Project: {bug.project_id.name}\n'
                    f'Module: {bug.module_id.name or "-"}\n'
                    f'Severity: {bug.severity}\n'
                    f'Reproduction:\n{bug.reproduction_steps or "-"}\n\n'
                    f'Expected:\n{bug.expected_result or "-"}\n\n'
                    f'Actual:\n{bug.actual_result or "-"}\n'
                ),
                'issuetype': {'name': self.jira_issue_type or 'Bug'},
            }
        }
        started = time.time()
        try:
            response = requests.post(
                self.base_url.rstrip('/') + '/rest/api/2/issue',
                auth=(self.username or '', self.api_token or ''),
                json=payload, timeout=20, headers=self._headers(),
            )
            self._log('create_issue', payload, response.status_code, response.text,
                      response.status_code < 400, None if response.status_code < 400 else response.text,
                      time.time() - started)
            if response.status_code >= 400:
                raise UserError(f'Jira rejected the issue: {response.text[:500]}')
            data = response.json()
            bug.write({
                'jira_id': data.get('key'),
                'jira_url': f'{self.base_url.rstrip("/")}/browse/{data.get("key")}',
            })
            self.write({'last_status': 'ok', 'last_sync': fields.Datetime.now()})
            bug.message_post(body=f'Jira issue {data.get("key")} created.')
            return data
        except requests.RequestException as exc:
            self._log('create_issue', payload, success=False, error=str(exc),
                      duration=time.time() - started)
            raise UserError(f'Unable to reach Jira: {exc}') from exc

    def sync_jira_issue(self, bug):
        self.ensure_one()
        if not bug.jira_id:
            raise UserError('The bug has no linked Jira issue.')
        started = time.time()
        try:
            response = requests.get(
                self.base_url.rstrip('/') + f'/rest/api/2/issue/{bug.jira_id}',
                auth=(self.username or '', self.api_token or ''),
                timeout=15, headers=self._headers(),
            )
            self._log('sync_issue', {'jira_id': bug.jira_id}, response.status_code, response.text,
                      response.status_code < 400, None if response.status_code < 400 else response.text,
                      time.time() - started)
            if response.status_code >= 400:
                raise UserError(f'Unable to fetch Jira issue: {response.text[:500]}')
            data = response.json()
            fields_data = data.get('fields', {})
            status_name = (fields_data.get('status') or {}).get('name')
            mapping = {
                'done': 'closed', 'closed': 'closed', 'resolved': 'verified',
                'in progress': 'in_progress', 'in review': 'in_progress',
                'to do': 'confirmed', 'open': 'confirmed', 'reopened': 'reopened',
            }
            new_status = mapping.get((status_name or '').lower())
            if new_status:
                bug.write({'status': new_status})
            bug.message_post(body=f'Jira synchronization: status {status_name}.')
            self.write({'last_status': 'ok', 'last_sync': fields.Datetime.now()})
        except requests.RequestException as exc:
            self._log('sync_issue', success=False, error=str(exc), duration=time.time() - started)
            raise UserError(f'Unable to reach Jira: {exc}') from exc

    def send_slack_message(self, text, blocks=None):
        self.ensure_one()
        if self.type != 'slack':
            raise UserError('This integration is not a Slack integration.')
        if not self.webhook_url:
            raise UserError('Slack webhook URL is required.')
        validate_public_url(self.webhook_url)
        payload = {'text': text}
        if blocks:
            payload['blocks'] = blocks
        started = time.time()
        try:
            response = requests.post(self.webhook_url, json=payload, timeout=15)
            self._log('send_message', payload, response.status_code, response.text,
                      response.status_code < 400, None if response.status_code < 400 else response.text,
                      time.time() - started)
            if response.status_code >= 400:
                raise UserError(f'Slack rejected the message: {response.text[:500]}')
            self.write({'last_status': 'ok', 'last_sync': fields.Datetime.now()})
            return True
        except requests.RequestException as exc:
            self._log('send_message', payload, success=False, error=str(exc),
                      duration=time.time() - started)
            raise UserError(f'Unable to reach Slack: {exc}') from exc


class QaIntegrationLog(models.Model):
    _name = 'qa.integration.log'
    _description = 'Integration Log'
    _order = 'create_date desc'

    integration_id = fields.Many2one('qa.integration', required=True, ondelete='cascade', index=True)
    operation = fields.Char(required=True)
    request_data = fields.Text()
    response_code = fields.Integer()
    response_body = fields.Text()
    success = fields.Boolean()
    error = fields.Text()
    duration = fields.Float()
    company_id = fields.Many2one(related='integration_id.company_id', store=True, index=True)


class QaWebhook(models.Model):
    _name = 'qa.webhook'
    _description = 'QA Webhook'
    _inherit = ['mail.thread', 'qa.audit.mixin']
    _order = 'name'

    name = fields.Char(required=True)
    direction = fields.Selection([
        ('incoming', 'Incoming'), ('outgoing', 'Outgoing'),
    ], default='outgoing', required=True)
    event_types = fields.Char(default='run.completed,bug.created,review.decided',
                              help='Comma separated events, or * for all.')
    target_url = fields.Char()
    secret = fields.Char(groups='qa_dashboard.group_qa_admin')
    active = fields.Boolean(default=True)
    company_id = fields.Many2one('res.company', required=True, index=True,
                                 default=lambda self: self.env.company)
    retry_count = fields.Integer(default=3)
    last_delivery = fields.Datetime(readonly=True)
    state = fields.Selection([
        ('active', 'Active'), ('error', 'Error'), ('disabled', 'Disabled'),
    ], default='active')
    log_ids = fields.One2many('qa.webhook.log', 'webhook_id', string='Delivery Logs')
    delivery_count = fields.Integer(compute='_compute_delivery_count')

    def _compute_delivery_count(self):
        for webhook in self:
            webhook.delivery_count = len(webhook.log_ids)

    @api.constrains('target_url')
    def _check_target(self):
        for webhook in self:
            if webhook.target_url:
                try:
                    validate_public_url(webhook.target_url)
                except UnsafeUrlError as exc:
                    raise ValidationError(str(exc)) from exc

    def _sign(self, body):
        self.ensure_one()
        if not self.secret:
            return ''
        return hmac.new(self.secret.encode(), body, hashlib.sha256).hexdigest()

    @api.model
    def _dispatch_event(self, event, payload):
        webhooks = self.sudo().search([
            ('active', '=', True), ('direction', '=', 'outgoing'), ('state', '=', 'active'),
        ])
        for webhook in webhooks:
            events = [e.strip() for e in (webhook.event_types or '').split(',') if e.strip()]
            if '*' not in events and event not in events:
                continue
            webhook._deliver(event, payload)
        return True

    def _deliver(self, event, payload):
        self.ensure_one()
        if not self.target_url:
            return False
        body = json.dumps({'event': event, 'payload': payload}, default=str).encode()
        headers = {'Content-Type': 'application/json', 'X-QA-Event': event}
        signature = self._sign(body)
        if signature:
            headers['X-QA-Signature'] = signature
        started = time.time()
        attempt = 0
        last_error = None
        response = None
        while attempt <= max(0, self.retry_count):
            attempt += 1
            try:
                validate_public_url(self.target_url)
                response = requests.post(self.target_url, data=body, headers=headers, timeout=15)
                if response.status_code < 400:
                    self._log_delivery(event, body, response.status_code, response.text, True,
                                       None, time.time() - started)
                    self.write({'last_delivery': fields.Datetime.now(), 'state': 'active'})
                    return True
                last_error = f'HTTP {response.status_code}: {response.text[:500]}'
            except (requests.RequestException, UnsafeUrlError, ValueError) as exc:
                last_error = str(exc)
            time.sleep(min(2 ** attempt, 10))
        self._log_delivery(event, body, response.status_code if response else 0,
                           response.text if response else '', False, last_error,
                           time.time() - started)
        self.write({'state': 'error', 'last_delivery': fields.Datetime.now()})
        return False

    def _log_delivery(self, event, body, code, response_body, success, error, duration):
        return self.env['qa.webhook.log'].sudo().create({
            'webhook_id': self.id,
            'direction': 'outgoing',
            'event': event,
            'payload': body.decode() if isinstance(body, bytes) else body,
            'response_code': code or 0,
            'response_body': (response_body or '')[:20000],
            'success': success,
            'error': error,
            'duration': duration,
            'company_id': self.company_id.id,
        })

    def action_test_delivery(self):
        self.ensure_one()
        self._deliver('webhook.test', {'message': 'QA Dashboard test delivery'})
        return True


class QaWebhookLog(models.Model):
    _name = 'qa.webhook.log'
    _description = 'Webhook Delivery Log'
    _order = 'create_date desc'

    webhook_id = fields.Many2one('qa.webhook', ondelete='cascade', index=True)
    direction = fields.Selection([('incoming', 'Incoming'), ('outgoing', 'Outgoing')])
    event = fields.Char(index=True)
    payload = fields.Text()
    response_code = fields.Integer()
    response_body = fields.Text()
    success = fields.Boolean(index=True)
    error = fields.Text()
    duration = fields.Float()
    company_id = fields.Many2one('res.company', index=True,
                                 default=lambda self: self.env.company)


class QaAiConfig(models.Model):
    _name = 'qa.ai.config'
    _description = 'AI Provider Configuration'
    _inherit = ['qa.audit.mixin']

    name = fields.Char(required=True)
    provider = fields.Selection([
        ('openai', 'OpenAI'), ('anthropic', 'Anthropic'), ('ollama', 'Ollama'),
        ('custom', 'Custom OpenAI-compatible'),
    ], default='openai', required=True)
    endpoint = fields.Char(default='https://api.openai.com/v1/chat/completions')
    api_key = fields.Char(groups='qa_dashboard.group_qa_admin')
    model = fields.Char(default='gpt-4o-mini')
    active = fields.Boolean(default=True)
    allow_confidential = fields.Boolean(
        default=False,
        help='Allow confidential test data to be sent to this external provider.',
    )
    company_id = fields.Many2one('res.company', required=True, index=True,
                                 default=lambda self: self.env.company)
    last_status = fields.Selection([('unknown', 'Unknown'), ('ok', 'OK'), ('error', 'Error')],
                                   default='unknown')
    last_error = fields.Text()

    def action_test_connection(self):
        self.ensure_one()
        if not self.api_key:
            raise UserError('An API key is required.')
        try:
            validate_public_url(self.endpoint)
            response = requests.post(
                self.endpoint,
                headers={'Authorization': f'Bearer {self.api_key}',
                         'Content-Type': 'application/json'},
                json={'model': self.model, 'messages': [{'role': 'user', 'content': 'ping'}],
                      'max_tokens': 5},
                timeout=20,
            )
            if response.status_code >= 400:
                raise UserError(f'AI provider rejected the request: {response.text[:500]}')
            self.write({'last_status': 'ok', 'last_error': False})
        except requests.RequestException as exc:
            self.write({'last_status': 'error', 'last_error': str(exc)})
            raise UserError(f'Unable to reach the AI provider: {exc}') from exc
        return True
