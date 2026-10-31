# -*- coding: utf-8 -*-
import hashlib
import hmac
import json
import logging
import secrets
import uuid
from datetime import timedelta

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError

_logger = logging.getLogger(__name__)

RESULT_STATUSES = ('not_run', 'passed', 'failed', 'blocked', 'skipped', 'flaky')
EXECUTED_STATUSES = ('passed', 'failed', 'blocked', 'skipped', 'flaky')


class QaTestRun(models.Model):
    _name = 'qa.test.run'
    _description = 'Test Run'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'qa.audit.mixin']
    _order = 'create_date desc'
    _check_company_auto = True

    name = fields.Char(required=True, tracking=True, default='New Test Run')
    reference = fields.Char(readonly=True, copy=False, index=True)
    project_id = fields.Many2one('qa.project', required=True, ondelete='cascade', index=True,
                                 tracking=True)
    company_id = fields.Many2one(related='project_id.company_id', store=True, index=True)
    website_id = fields.Many2one('qa.website', ondelete='set null', index=True)
    environment_id = fields.Many2one('qa.environment', ondelete='set null', index=True)
    suite_ids = fields.Many2many('qa.test.suite', 'qa_run_suite_rel', 'run_id', 'suite_id',
                                 string='Test Suites')
    case_ids = fields.Many2many('qa.test.case', 'qa_run_case_rel', 'run_id', 'case_id',
                                string='Selected Test Cases')
    run_type = fields.Selection([
        ('manual', 'Manual'),
        ('automated', 'Automated'),
        ('scheduled', 'Scheduled'),
        ('cicd', 'CI/CD Triggered'),
    ], default='manual', required=True, tracking=True)
    framework = fields.Selection([
        ('manual', 'Manual'),
        ('playwright', 'Playwright'),
        ('cypress', 'Cypress'),
        ('selenium', 'Selenium'),
        ('postman', 'Postman / Newman'),
        ('k6', 'k6'),
    ], default='manual', required=True)
    status = fields.Selection([
        ('draft', 'Draft'),
        ('queued', 'Queued'),
        ('running', 'Running'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('cancelled', 'Cancelled'),
    ], default='draft', required=True, tracking=True, index=True)
    priority = fields.Selection([
        ('0', 'Low'), ('1', 'Medium'), ('2', 'High'), ('3', 'Critical'),
    ], default='1', required=True)
    retries = fields.Integer(default=0)
    parallelism = fields.Integer(default=1)
    timeout = fields.Integer(default=300, string='Timeout (s)')
    worker_id = fields.Many2one('qa.execution.worker', ondelete='set null', index=True)
    triggered_by_id = fields.Many2one('res.users', default=lambda self: self.env.user,
                                      string='Triggered By')
    started_at = fields.Datetime(readonly=True)
    finished_at = fields.Datetime(readonly=True)
    duration = fields.Float(readonly=True, help='Duration in seconds.')
    branch = fields.Char()
    commit_sha = fields.Char()
    build_number = fields.Char()
    idempotency_key = fields.Char(copy=False, index=True,
                                  help='Prevents duplicate automated execution requests.')
    notes = fields.Html()
    summary = fields.Text(readonly=True)
    result_ids = fields.One2many('qa.test.result', 'run_id', string='Results', copy=False)
    log_ids = fields.One2many('qa.execution.log', 'run_id', string='Logs', copy=False)
    artifact_ids = fields.One2many('qa.test.artifact', 'run_id', string='Artifacts', copy=False)
    review_ids = fields.One2many('qa.review', 'run_id', string='Reviews', copy=False)
    total_count = fields.Integer(compute='_compute_counts', store=True)
    passed_count = fields.Integer(compute='_compute_counts', store=True)
    failed_count = fields.Integer(compute='_compute_counts', store=True)
    blocked_count = fields.Integer(compute='_compute_counts', store=True)
    skipped_count = fields.Integer(compute='_compute_counts', store=True)
    flaky_count = fields.Integer(compute='_compute_counts', store=True)
    not_run_count = fields.Integer(compute='_compute_counts', store=True)
    pass_rate = fields.Float(compute='_compute_counts', store=True, string='Pass Rate (%)')
    progress = fields.Float(compute='_compute_counts', store=True)
    review_state = fields.Selection([
        ('none', 'Not Submitted'), ('pending', 'Pending Review'),
        ('approved', 'Approved'), ('changes_requested', 'Changes Requested'),
        ('escalated', 'Escalated'), ('overridden', 'Overridden'),
    ], compute='_compute_review_state', store=True)

    _run_idempotency_uniq = models.Constraint(
        'unique (company_id, idempotency_key)',
        'An execution with this idempotency key already exists.',
    )

    @api.depends('result_ids.status')
    def _compute_counts(self):
        for run in self:
            results = run.result_ids
            run.total_count = len(results)
            run.passed_count = len(results.filtered(lambda r: r.status == 'passed'))
            run.failed_count = len(results.filtered(lambda r: r.status == 'failed'))
            run.blocked_count = len(results.filtered(lambda r: r.status == 'blocked'))
            run.skipped_count = len(results.filtered(lambda r: r.status == 'skipped'))
            run.flaky_count = len(results.filtered(lambda r: r.status == 'flaky'))
            run.not_run_count = len(results.filtered(lambda r: r.status == 'not_run'))
            executed = len(results.filtered(lambda r: r.status in EXECUTED_STATUSES))
            denominator = run.passed_count + run.failed_count + run.flaky_count
            run.pass_rate = round(run.passed_count * 100.0 / denominator, 2) if denominator else 0.0
            run.progress = round(executed * 100.0 / len(results), 2) if results else 0.0

    @api.depends('review_ids.state')
    def _compute_review_state(self):
        for run in self:
            reviews = run.review_ids.sorted('create_date', reverse=True)
            run.review_state = reviews[0].state if reviews else 'none'

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('reference'):
                vals['reference'] = self.env['ir.sequence'].next_by_code('qa.test.run') or 'RUN'
            if not vals.get('name') or vals.get('name') == 'New Test Run':
                vals['name'] = vals['reference']
        return super().create(vals_list)

    @api.constrains('parallelism', 'timeout', 'retries')
    def _check_limits(self):
        for run in self:
            if run.parallelism < 1 or run.parallelism > 16:
                raise ValidationError('Parallelism must be between 1 and 16.')
            if run.timeout < 10 or run.timeout > 86400:
                raise ValidationError('Timeout must be between 10 seconds and 24 hours.')
            if run.retries < 0 or run.retries > 10:
                raise ValidationError('Retries must be between 0 and 10.')

    def _selected_cases(self):
        self.ensure_one()
        return (self.case_ids | self.suite_ids.mapped('case_ids')).filtered('active')

    def _prepare_results(self):
        Result = self.env['qa.test.result']
        for run in self:
            cases = run._selected_cases()
            existing = run.result_ids.mapped('case_id')
            sequence = len(run.result_ids)
            for case in cases.filtered(lambda c: c not in existing):
                if not case.current_version_id:
                    case._sync_current_version()
                sequence += 1
                result = Result.create({
                    'run_id': run.id,
                    'case_id': case.id,
                    'case_version_id': case.current_version_id.id,
                    'sequence': sequence,
                    'status': 'not_run',
                    'company_id': run.company_id.id,
                })
                for step in case.step_ids.sorted('sequence'):
                    self.env['qa.step.execution'].create({
                        'result_id': result.id,
                        'step_id': step.id,
                        'sequence': step.sequence,
                        'action': step.action,
                        'expected_result': step.expected_result,
                        'status': 'not_run',
                    })
        return True

    def action_prepare_results(self):
        self._prepare_results()
        return True

    def action_start(self):
        for run in self:
            if run.status not in ('draft', 'queued'):
                raise UserError('Only draft or queued runs can be started.')
            if run.run_type in ('automated', 'cicd') and run.framework != 'manual':
                raise UserError('Automated runs must be executed by an automation worker.')
            run._prepare_results()
            if not run.result_ids:
                raise UserError('Select at least one test case or suite before starting.')
            run.write({
                'status': 'running',
                'started_at': fields.Datetime.now(),
                'triggered_by_id': run.triggered_by_id.id or self.env.user.id,
            })
            run._log('info', 'Manual execution started.', source='odoo')
            run.message_post(body='Manual test execution started.')
        return True

    def action_queue(self):
        for run in self:
            if run.run_type == 'manual':
                raise UserError('Manual runs are started directly; switch the run type to automated.')
            if run.framework == 'manual':
                raise UserError('Select an automation framework before queueing.')
            run._prepare_results()
            if not run.result_ids:
                raise UserError('Select at least one test case or suite before queueing.')
            self.env.cr.execute('SELECT id FROM qa_test_run WHERE id = %s FOR UPDATE', [run.id])
            run.invalidate_recordset(['status'])
            if run.status in ('queued', 'running'):
                raise UserError('This run is already queued or running.')
            run.write({'status': 'queued', 'triggered_by_id': run.triggered_by_id.id or self.env.user.id})
            run._log('info', 'Execution queued for automation worker.', source='odoo')
            run.message_post(body='Execution queued for an automation worker.')
        return True

    def action_cancel(self):
        for run in self:
            if run.status in ('completed', 'failed', 'cancelled'):
                raise UserError('Finished runs cannot be cancelled.')
            run.write({'status': 'cancelled', 'finished_at': fields.Datetime.now()})
            run._log('warning', 'Execution cancelled by user.', source='odoo')
            run.message_post(body='Execution cancelled.')
        return True

    def action_complete(self):
        for run in self:
            if run.status not in ('running', 'queued'):
                raise UserError('Only running or queued runs can be completed.')
            unfinished = run.result_ids.filtered(lambda r: r.status == 'not_run')
            if unfinished:
                raise UserError('All test results must be executed before completing the run.')
            finished = fields.Datetime.now()
            duration = (finished - run.started_at).total_seconds() if run.started_at else 0.0
            final_status = 'failed' if run.failed_count else 'completed'
            summary = (
                f'{run.reference}: {run.total_count} results, {run.passed_count} passed, '
                f'{run.failed_count} failed, {run.blocked_count} blocked, '
                f'{run.skipped_count} skipped, {run.flaky_count} flaky. '
                f'Pass rate {run.pass_rate:.2f}%.'
            )
            run.write({
                'status': final_status,
                'finished_at': finished,
                'duration': round(duration, 2),
                'summary': summary,
            })
            run._log('info', summary, source='odoo')
            run.message_post(body=summary)
            run._dispatch_event('run.completed', {
                'run_id': run.id,
                'reference': run.reference,
                'status': final_status,
                'pass_rate': run.pass_rate,
                'failed': run.failed_count,
                'project': run.project_id.name,
            })
        return True

    def action_rerun_failed(self):
        self.ensure_one()
        failed_cases = self.result_ids.filtered(lambda r: r.status in ('failed', 'blocked')).mapped('case_id')
        if not failed_cases:
            raise UserError('There are no failed or blocked results to rerun.')
        new_run = self.copy({
            'name': f'{self.name} - Rerun',
            'reference': False,
            'status': 'draft',
            'case_ids': [(6, 0, failed_cases.ids)],
            'suite_ids': [(5, 0, 0)],
            'result_ids': [(5, 0, 0)],
            'started_at': False,
            'finished_at': False,
            'duration': 0.0,
            'summary': False,
            'idempotency_key': False,
            'triggered_by_id': self.env.user.id,
            'worker_id': False,
        })
        return {
            'type': 'ir.actions.act_window',
            'name': 'Rerun Failed Tests',
            'res_model': 'qa.test.run',
            'res_id': new_run.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def action_submit_review(self):
        self.ensure_one()
        if self.status not in ('completed', 'failed'):
            raise UserError('Only finished runs can be submitted for review.')
        if self.review_ids.filtered(lambda r: r.state == 'pending'):
            raise UserError('This run already has a pending review.')
        reviewer = self.project_id.qa_lead_id or self.env.user
        if reviewer == self.triggered_by_id and self.env['ir.config_parameter'].sudo().get_param(
                'qa_dashboard.require_independent_review', 'True') == 'True':
            reviewer = self.env['res.users'].search([
                ('group_ids', 'in', self.env.ref('qa_dashboard.group_qa_lead').id),
                ('id', '!=', self.triggered_by_id.id),
            ], limit=1)
        if not reviewer:
            raise UserError('No independent reviewer is available. Configure a QA Lead.')
        review = self.env['qa.review'].create({
            'run_id': self.id,
            'project_id': self.project_id.id,
            'reviewer_id': reviewer.id,
            'requested_by_id': self.env.user.id,
            'original_pass_rate': self.pass_rate,
            'state': 'pending',
        })
        self.message_post(body=f'Execution submitted for review to {reviewer.name}.')
        return {
            'type': 'ir.actions.act_window',
            'name': 'QA Review',
            'res_model': 'qa.review',
            'res_id': review.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def action_open_results(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': f'Results - {self.reference}',
            'res_model': 'qa.test.result',
            'view_mode': 'list,form',
            'domain': [('run_id', '=', self.id)],
            'context': {'default_run_id': self.id},
        }

    def action_open_reviews(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Reviews',
            'res_model': 'qa.review',
            'view_mode': 'list,form',
            'domain': [('run_id', '=', self.id)],
        }

    def _log(self, level, message, source='odoo', result=None, metadata=None):
        self.ensure_one()
        return self.env['qa.execution.log'].create({
            'run_id': self.id,
            'result_id': result.id if result else False,
            'level': level,
            'message': message,
            'source': source,
            'metadata_json': json.dumps(metadata) if metadata else False,
        })

    def _dispatch_event(self, event, payload):
        try:
            self.env['qa.webhook'].sudo()._dispatch_event(event, payload)
        except Exception:
            _logger.exception('Unable to dispatch QA webhook event %s', event)


class QaTestResult(models.Model):
    _name = 'qa.test.result'
    _description = 'Test Result'
    _inherit = ['mail.thread', 'qa.audit.mixin']
    _order = 'run_id, sequence, id'
    _check_company_auto = True

    run_id = fields.Many2one('qa.test.run', required=True, ondelete='cascade', index=True)
    project_id = fields.Many2one(related='run_id.project_id', store=True, index=True)
    company_id = fields.Many2one(related='run_id.company_id', store=True, index=True)
    case_id = fields.Many2one('qa.test.case', required=True, ondelete='restrict', index=True)
    case_version_id = fields.Many2one('qa.test.case.version', ondelete='restrict', index=True,
                                      string='Test Case Version')
    sequence = fields.Integer(default=10)
    status = fields.Selection([
        ('not_run', 'Not Run'), ('passed', 'Passed'), ('failed', 'Failed'),
        ('blocked', 'Blocked'), ('skipped', 'Skipped'), ('flaky', 'Flaky'),
    ], default='not_run', required=True, tracking=True, index=True)
    actual_result = fields.Text()
    comments = fields.Text()
    duration = fields.Float(help='Duration in seconds.')
    started_at = fields.Datetime()
    finished_at = fields.Datetime()
    executed_by_id = fields.Many2one('res.users')
    retry_count = fields.Integer(default=0)
    is_override = fields.Boolean(default=False)
    original_status = fields.Selection([
        ('not_run', 'Not Run'), ('passed', 'Passed'), ('failed', 'Failed'),
        ('blocked', 'Blocked'), ('skipped', 'Skipped'), ('flaky', 'Flaky'),
    ], readonly=True)
    override_reason = fields.Text(readonly=True)
    override_by_id = fields.Many2one('res.users', readonly=True)
    override_date = fields.Datetime(readonly=True)
    result_uid = fields.Char(default=lambda self: str(uuid.uuid4()), required=True, copy=False,
                             index=True)
    step_execution_ids = fields.One2many('qa.step.execution', 'result_id', string='Step Executions')
    log_ids = fields.One2many('qa.execution.log', 'result_id', string='Logs')
    artifact_ids = fields.One2many('qa.test.artifact', 'result_id', string='Artifacts')
    bug_ids = fields.One2many('qa.bug', 'test_result_id', string='Bugs')
    review_comment_ids = fields.One2many('qa.review.comment', 'result_id', string='Review Comments')
    execution_type = fields.Selection(related='run_id.run_type', store=True)

    _result_uid_uniq = models.Constraint(
        'unique (result_uid)', 'Result identifier must be unique.',
    )

    def _set_status(self, status):
        self.ensure_one()
        if self.status in ('passed', 'failed', 'blocked', 'skipped', 'flaky') and \
                self.run_id.status not in ('running', 'queued'):
            raise UserError('This execution is no longer running.')
        self.write({
            'status': status,
            'executed_by_id': self.env.user.id,
            'finished_at': fields.Datetime.now(),
        })
        if self.run_id.status == 'queued':
            self.run_id.action_start()
        return True

    def action_pass(self):
        for result in self:
            result._set_status('passed')
        return True

    def action_fail(self):
        for result in self:
            result._set_status('failed')
        return True

    def action_block(self):
        for result in self:
            result._set_status('blocked')
        return True

    def action_skip(self):
        for result in self:
            result._set_status('skipped')
        return True

    def action_flaky(self):
        for result in self:
            result._set_status('flaky')
        return True

    def action_override(self):
        if not (self.env.user.has_group('qa_dashboard.group_qa_lead')
                or self.env.user.has_group('qa_dashboard.group_qa_admin')):
            raise AccessError('Only QA Leads and QA Administrators can override results.')
        for result in self:
            if not result.override_reason:
                raise UserError('An override justification is required. Fill the override reason first.')
            original = result.original_status or result.status
            result.write({
                'is_override': True,
                'original_status': original,
                'override_by_id': self.env.user.id,
                'override_date': fields.Datetime.now(),
            })
            self.env['qa.audit.log'].sudo().create({
                'user_id': self.env.user.id,
                'model_name': result._name,
                'res_id': result.id,
                'res_name': result.case_id.name,
                'operation': 'override',
                'old_values': json.dumps({'status': original}),
                'new_values': json.dumps({'status': result.status,
                                          'reason': result.override_reason}),
                'context_note': result.override_reason,
                'company_id': result.company_id.id,
            })
            result.message_post(body=f'Result overridden from {original} to {result.status}. '
                                     f'Reason: {result.override_reason}')
        return True

    def action_create_bug(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Report Bug',
            'res_model': 'qa.bug',
            'view_mode': 'form',
            'target': 'current',
            'context': {
                'default_project_id': self.project_id.id,
                'default_website_id': self.run_id.website_id.id or False,
                'default_environment_id': self.run_id.environment_id.id or False,
                'default_module_id': self.case_id.module_id.id or False,
                'default_test_case_id': self.case_id.id,
                'default_test_run_id': self.run_id.id,
                'default_test_result_id': self.id,
                'default_reporter_id': self.env.user.id,
                'default_reproduction_steps': '\n'.join(
                    f'{step.sequence}. {step.action} -> {step.expected_result}'
                    for step in self.step_execution_ids.sorted('sequence')),
                'default_expected_result': self.case_id.expected_result or '',
                'default_actual_result': self.actual_result or '',
            },
        }

    def action_rerun(self):
        self.ensure_one()
        return self.run_id.action_rerun_failed()


class QaStepExecution(models.Model):
    _name = 'qa.step.execution'
    _description = 'Step Execution'
    _order = 'result_id, sequence, id'

    result_id = fields.Many2one('qa.test.result', required=True, ondelete='cascade', index=True)
    step_id = fields.Many2one('qa.test.step', ondelete='set null', index=True)
    sequence = fields.Integer(default=10)
    action = fields.Text()
    expected_result = fields.Text()
    status = fields.Selection([
        ('not_run', 'Not Run'), ('passed', 'Passed'), ('failed', 'Failed'),
        ('blocked', 'Blocked'), ('skipped', 'Skipped'),
    ], default='not_run', required=True)
    actual_result = fields.Text()
    duration = fields.Float(help='Duration in seconds.')
    screenshot_id = fields.Many2one('ir.attachment', string='Screenshot')
    error_message = fields.Text()
    log = fields.Text()
    company_id = fields.Many2one(related='result_id.company_id', store=True, index=True)


class QaExecutionLog(models.Model):
    _name = 'qa.execution.log'
    _description = 'Execution Log'
    _order = 'create_date desc, id desc'

    run_id = fields.Many2one('qa.test.run', required=True, ondelete='cascade', index=True)
    result_id = fields.Many2one('qa.test.result', ondelete='cascade', index=True)
    level = fields.Selection([
        ('debug', 'Debug'), ('info', 'Info'), ('warning', 'Warning'), ('error', 'Error'),
    ], default='info', required=True, index=True)
    message = fields.Text(required=True)
    source = fields.Char(default='odoo')
    metadata_json = fields.Text()
    company_id = fields.Many2one(related='run_id.company_id', store=True, index=True)


class QaExecutionWorker(models.Model):
    _name = 'qa.execution.worker'
    _description = 'Automation Worker'
    _inherit = ['mail.thread']
    _order = 'name'

    name = fields.Char(required=True)
    code = fields.Char(required=True)
    token_hash = fields.Char(readonly=True, copy=False, groups='qa_dashboard.group_qa_admin')
    state = fields.Selection([
        ('offline', 'Offline'), ('online', 'Online'), ('busy', 'Busy'), ('disabled', 'Disabled'),
    ], default='offline', required=True, tracking=True)
    last_seen = fields.Datetime(readonly=True)
    hostname = fields.Char(readonly=True)
    frameworks = fields.Char(default='playwright', help='Comma separated supported frameworks.')
    max_concurrency = fields.Integer(default=2)
    active_jobs = fields.Integer(readonly=True)
    worker_version = fields.Char()
    company_id = fields.Many2one('res.company', required=True, index=True,
                                 default=lambda self: self.env.company)
    active = fields.Boolean(default=True)
    run_ids = fields.One2many('qa.test.run', 'worker_id', string='Runs')

    _worker_code_uniq = models.Constraint(
        'unique (company_id, code)', 'Worker code must be unique per company.',
    )

    @api.model_create_multi
    def create(self, vals_list):
        workers = super().create(vals_list)
        for worker in workers:
            if not worker.token_hash:
                worker._issue_token()
        return workers

    def _issue_token(self):
        self.ensure_one()
        token = secrets.token_urlsafe(40)
        self.with_context(qa_no_audit=True).write({
            'token_hash': hashlib.sha256(token.encode()).hexdigest(),
        })
        return token

    def action_generate_token(self):
        self.ensure_one()
        if not self.env.user.has_group('qa_dashboard.group_qa_admin'):
            raise AccessError('Only QA Administrators can issue worker tokens.')
        token = self._issue_token()
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Worker token generated',
                'message': f'Copy this token now; it will not be shown again: {token}',
                'sticky': True,
                'type': 'warning',
            },
        }

    @api.model
    def authenticate(self, token):
        if not token:
            return self.browse()
        token_hash = hashlib.sha256(token.encode()).hexdigest()
        worker = self.sudo().search([('token_hash', '=', token_hash), ('active', '=', True)], limit=1)
        if worker and hmac.compare_digest(worker.token_hash or '', token_hash):
            return worker
        return self.browse()

    def action_heartbeat(self):
        self.ensure_one()
        self.sudo().write({'last_seen': fields.Datetime.now(), 'state': 'online'})
        return True

    @api.model
    def _cron_mark_offline(self):
        threshold = fields.Datetime.now() - timedelta(minutes=5)
        stale = self.search([('state', 'in', ('online', 'busy')), ('last_seen', '<', threshold)])
        stale.write({'state': 'offline', 'active_jobs': 0})
        return True


class QaTestArtifact(models.Model):
    _name = 'qa.test.artifact'
    _description = 'Test Artifact'
    _order = 'create_date desc'

    name = fields.Char(required=True)
    run_id = fields.Many2one('qa.test.run', ondelete='cascade', index=True)
    result_id = fields.Many2one('qa.test.result', ondelete='cascade', index=True)
    company_id = fields.Many2one(related='run_id.company_id', store=True, index=True)
    artifact_type = fields.Selection([
        ('screenshot', 'Screenshot'), ('video', 'Video'), ('trace', 'Playwright Trace'),
        ('log', 'Log'), ('report', 'Report'), ('other', 'Other'),
    ], default='other', required=True)
    file = fields.Binary(attachment=True)
    file_name = fields.Char()
    file_size = fields.Integer(readonly=True)
    mime_type = fields.Char()
    checksum = fields.Char(readonly=True)
    retention_until = fields.Date()
    description = fields.Text()

    @api.constrains('file_size')
    def _check_size(self):
        for artifact in self:
            if artifact.file_size and artifact.file_size > 100 * 1024 * 1024:
                raise ValidationError('Artifacts larger than 100 MB are not allowed.')

    @api.model
    def _cron_clean_expired(self):
        """Delete artifacts whose retention date has passed."""
        today = fields.Date.context_today(self)
        expired = self.sudo().search([('retention_until', '!=', False),
                                      ('retention_until', '<', today)])
        count = len(expired)
        if count:
            expired.unlink()
        return count
