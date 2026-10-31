# -*- coding: utf-8 -*-
import json
import logging

import requests

from odoo import api, fields, models
from odoo.exceptions import ValidationError

from ..services.url_guard import UnsafeUrlError, validate_public_url

_logger = logging.getLogger(__name__)


class QaProject(models.Model):
    _name = 'qa.project'
    _description = 'QA Project'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'qa.audit.mixin']
    _order = 'sequence, name'
    _check_company_auto = True

    name = fields.Char(required=True, tracking=True, index=True)
    code = fields.Char(required=True, tracking=True, index=True,
                       help='Short unique reference, e.g. ECOM')
    sequence = fields.Integer(default=10)
    description = fields.Html()
    owner_id = fields.Many2one('res.users', string='Project Owner', tracking=True,
                               default=lambda self: self.env.user)
    qa_lead_id = fields.Many2one('res.users', string='QA Lead', tracking=True)
    team_ids = fields.Many2many('qa.team', 'qa_project_team_rel', 'project_id', 'team_id',
                                string='QA Teams')
    membership_ids = fields.One2many('qa.project.member', 'project_id', string='Memberships')
    member_user_ids = fields.Many2many(
        'res.users', 'qa_project_member_user_rel', 'project_id', 'user_id',
        string='QA Members', compute='_compute_member_user_ids', store=True, compute_sudo=True,
    )
    website_ids = fields.One2many('qa.website', 'project_id', string='Websites')
    environment_ids = fields.One2many('qa.environment', 'project_id', string='Environments')
    module_ids = fields.One2many('qa.module', 'project_id', string='Functional Modules')
    suite_ids = fields.One2many('qa.test.suite', 'project_id', string='Test Suites')
    test_case_ids = fields.One2many('qa.test.case', 'project_id', string='Test Cases')
    test_run_ids = fields.One2many('qa.test.run', 'project_id', string='Test Runs')
    bug_ids = fields.One2many('qa.bug', 'project_id', string='Bugs')
    requirement_ids = fields.One2many('qa.requirement', 'project_id', string='Requirements')
    status = fields.Selection([
        ('planning', 'Planning'),
        ('active', 'Active'),
        ('on_hold', 'On Hold'),
        ('completed', 'Completed'),
        ('archived', 'Archived'),
    ], default='active', required=True, tracking=True)
    health = fields.Selection([
        ('green', 'Healthy'),
        ('amber', 'At Risk'),
        ('red', 'Critical'),
    ], default='green', tracking=True)
    start_date = fields.Date()
    end_date = fields.Date()
    active = fields.Boolean(default=True)
    color = fields.Integer()
    company_id = fields.Many2one('res.company', required=True, index=True,
                                 default=lambda self: self.env.company)
    currency_id = fields.Many2one(related='company_id.currency_id')
    attachment_ids = fields.Many2many('ir.attachment', 'qa_project_attachment_rel',
                                      'project_id', 'attachment_id', string='Attachments')
    website_count = fields.Integer(compute='_compute_counts')
    module_count = fields.Integer(compute='_compute_counts')
    suite_count = fields.Integer(compute='_compute_counts')
    case_count = fields.Integer(compute='_compute_counts')
    open_bug_count = fields.Integer(compute='_compute_counts')
    run_count = fields.Integer(compute='_compute_counts')
    last_run_date = fields.Datetime(compute='_compute_metrics')
    pass_rate = fields.Float(compute='_compute_metrics', string='Pass Rate (%)')

    _code_company_uniq = models.Constraint(
        'unique (company_id, code)', 'Project reference must be unique per company.',
    )

    @api.depends('membership_ids.user_id', 'qa_lead_id', 'owner_id')
    def _compute_member_user_ids(self):
        for project in self:
            users = project.membership_ids.mapped('user_id')
            if project.qa_lead_id:
                users |= project.qa_lead_id
            if project.owner_id:
                users |= project.owner_id
            project.member_user_ids = users

    def _compute_counts(self):
        for project in self:
            project.website_count = len(project.website_ids)
            project.module_count = len(project.module_ids)
            project.suite_count = len(project.suite_ids)
            project.case_count = len(project.test_case_ids)
            project.open_bug_count = self.env['qa.bug'].search_count([
                ('project_id', '=', project.id),
                ('status', 'not in', ('closed', 'verified', 'duplicate', 'wont_fix')),
            ]) if project.id else 0
            project.run_count = len(project.test_run_ids)

    def _compute_metrics(self):
        for project in self:
            runs = self.env['qa.test.run'].search([
                ('project_id', '=', project.id),
                ('status', 'in', ('completed', 'failed')),
            ], order='finished_at desc', limit=1)
            project.last_run_date = runs.finished_at if runs else False
            results = self.env['qa.test.result'].search([
                ('project_id', '=', project.id),
                ('run_id.status', 'in', ('completed', 'failed')),
            ])
            executed = len(results.filtered(lambda r: r.status != 'not_run'))
            passed = len(results.filtered(lambda r: r.status == 'passed'))
            project.pass_rate = round((passed / executed) * 100, 2) if executed else 0.0

    @api.constrains('start_date', 'end_date')
    def _check_dates(self):
        for project in self:
            if project.start_date and project.end_date and project.end_date < project.start_date:
                raise ValidationError('Project end date cannot be before the start date.')

    def action_open_websites(self):
        self.ensure_one()
        return self._qa_action('qa.website', 'Websites', [('project_id', '=', self.id)])

    def action_open_modules(self):
        self.ensure_one()
        return self._qa_action('qa.module', 'Functional Modules', [('project_id', '=', self.id)])

    def action_open_suites(self):
        self.ensure_one()
        return self._qa_action('qa.test.suite', 'Test Suites', [('project_id', '=', self.id)])

    def action_open_cases(self):
        self.ensure_one()
        return self._qa_action('qa.test.case', 'Test Cases', [('project_id', '=', self.id)])

    def action_open_runs(self):
        self.ensure_one()
        return self._qa_action('qa.test.run', 'Test Runs', [('project_id', '=', self.id)])

    def action_open_bugs(self):
        self.ensure_one()
        return self._qa_action('qa.bug', 'Bugs', [('project_id', '=', self.id)])

    def _qa_action(self, model, name, domain):
        return {
            'type': 'ir.actions.act_window',
            'name': name,
            'res_model': model,
            'view_mode': 'list,form',
            'domain': domain,
            'context': {'default_project_id': self.id},
        }

    def action_health_check(self):
        for website in self.website_ids:
            website.action_health_check()
        return True


class QaWebsite(models.Model):
    _name = 'qa.website'
    _description = 'QA Website / Application'
    _inherit = ['mail.thread', 'qa.audit.mixin']
    _order = 'name'
    _check_company_auto = True

    name = fields.Char(required=True, tracking=True)
    code = fields.Char()
    project_id = fields.Many2one('qa.project', required=True, ondelete='cascade',
                                 index=True, tracking=True)
    company_id = fields.Many2one(related='project_id.company_id', store=True, index=True)
    base_url = fields.Char(required=True, help='Public base URL used for health checks and automation.')
    description = fields.Text()
    website_type = fields.Selection([
        ('web_app', 'Web Application'),
        ('mobile_web', 'Mobile Web'),
        ('api', 'API'),
        ('admin_portal', 'Admin Portal'),
        ('ecommerce', 'E-commerce'),
        ('other', 'Other'),
    ], default='web_app', required=True)
    active = fields.Boolean(default=True)
    health_status = fields.Selection([
        ('unknown', 'Unknown'),
        ('healthy', 'Healthy'),
        ('degraded', 'Degraded'),
        ('down', 'Down'),
    ], default='unknown', tracking=True)
    last_health_check = fields.Datetime(readonly=True)
    response_code = fields.Integer(readonly=True)
    response_duration = fields.Float(string='Response (ms)', readonly=True)
    health_error = fields.Text(readonly=True)
    environment_ids = fields.One2many('qa.environment', 'website_id', string='Environments')
    test_case_ids = fields.One2many('qa.test.case', 'website_id', string='Test Cases')
    bug_ids = fields.One2many('qa.bug', 'website_id', string='Bugs')

    def action_health_check(self):
        for website in self:
            if not website.base_url:
                continue
            started = fields.Datetime.now()
            try:
                validate_public_url(website.base_url)
                response = requests.get(
                    website.base_url,
                    timeout=10,
                    allow_redirects=False,
                    headers={'User-Agent': 'Odoo-QA-HealthCheck/1.0'},
                )
                duration = (fields.Datetime.now() - started).total_seconds() * 1000
                website.write({
                    'last_health_check': started,
                    'response_code': response.status_code,
                    'response_duration': round(duration, 2),
                    'health_status': 'healthy' if response.status_code < 400 else 'degraded',
                    'health_error': False if response.status_code < 400 else f'HTTP {response.status_code}',
                })
            except (UnsafeUrlError, requests.RequestException, ValueError) as exc:
                website.write({
                    'last_health_check': started,
                    'health_status': 'down',
                    'health_error': str(exc)[:1000],
                    'response_code': 0,
                })
        return True

    def action_open_cases(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Test Cases',
            'res_model': 'qa.test.case',
            'view_mode': 'list,form',
            'domain': [('website_id', '=', self.id)],
            'context': {'default_website_id': self.id, 'default_project_id': self.project_id.id},
        }


class QaEnvironment(models.Model):
    _name = 'qa.environment'
    _description = 'QA Environment'
    _inherit = ['mail.thread', 'qa.audit.mixin']
    _order = 'project_id, sequence, name'
    _check_company_auto = True

    name = fields.Char(required=True)
    code = fields.Char()
    project_id = fields.Many2one('qa.project', required=True, ondelete='cascade', index=True)
    website_id = fields.Many2one('qa.website', ondelete='cascade', index=True)
    company_id = fields.Many2one(related='project_id.company_id', store=True, index=True)
    env_type = fields.Selection([
        ('development', 'Development'),
        ('staging', 'Staging'),
        ('uat', 'UAT'),
        ('production', 'Production'),
        ('custom', 'Custom'),
    ], default='staging', required=True, tracking=True)
    base_url = fields.Char(required=True)
    sequence = fields.Integer(default=10)
    description = fields.Text()
    active = fields.Boolean(default=True)
    is_default = fields.Boolean()
    verify_ssl = fields.Boolean(default=True)
    execution_timeout = fields.Integer(default=300, help='Seconds')
    parallelism = fields.Integer(default=1)
    retries = fields.Integer(default=0)
    headers_json = fields.Text(default='{}', help='Extra HTTP headers as JSON. Secrets are not logged.')
    variables_json = fields.Text(default='{}', help='Environment variables as JSON.')
    last_check = fields.Datetime(readonly=True)
    status = fields.Selection([
        ('unknown', 'Unknown'),
        ('up', 'Available'),
        ('down', 'Unavailable'),
    ], default='unknown', readonly=True)

    @api.constrains('website_id', 'project_id')
    def _check_website_project(self):
        for env in self:
            if env.website_id and env.website_id.project_id != env.project_id:
                raise ValidationError('The selected website does not belong to this project.')

    def action_test_connection(self):
        for env in self:
            try:
                validate_public_url(env.base_url)
                response = requests.get(env.base_url, timeout=10, allow_redirects=False,
                                        headers={'User-Agent': 'Odoo-QA-EnvCheck/1.0'})
                env.write({
                    'last_check': fields.Datetime.now(),
                    'status': 'up' if response.status_code < 500 else 'down',
                })
            except Exception as exc:
                env.write({'last_check': fields.Datetime.now(), 'status': 'down'})
                _logger.info('Environment check failed for %s: %s', env.name, exc)
        return True

    def _execution_headers(self):
        self.ensure_one()
        try:
            return json.loads(self.headers_json or '{}')
        except (TypeError, ValueError):
            return {}


class QaModule(models.Model):
    _name = 'qa.module'
    _description = 'Functional Module'
    _inherit = ['mail.thread', 'qa.audit.mixin']
    _order = 'project_id, sequence, name'
    _check_company_auto = True

    name = fields.Char(required=True)
    code = fields.Char()
    project_id = fields.Many2one('qa.project', required=True, ondelete='cascade', index=True)
    company_id = fields.Many2one(related='project_id.company_id', store=True, index=True)
    parent_id = fields.Many2one('qa.module', string='Parent Module', ondelete='restrict')
    description = fields.Text()
    owner_id = fields.Many2one('res.users', string='Owner')
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    suite_ids = fields.One2many('qa.test.suite', 'module_id', string='Suites')
    test_case_ids = fields.One2many('qa.test.case', 'module_id', string='Test Cases')
    requirement_ids = fields.One2many('qa.requirement', 'module_id', string='Requirements')
    case_count = fields.Integer(compute='_compute_counts')
    coverage = fields.Float(compute='_compute_counts', string='Coverage (%)')

    def _compute_counts(self):
        for module in self:
            module.case_count = len(module.test_case_ids)
            total_reqs = len(module.requirement_ids)
            covered = len(module.requirement_ids.filtered(lambda r: r.coverage_state == 'covered'))
            module.coverage = round(covered * 100.0 / total_reqs, 2) if total_reqs else 0.0

    @api.constrains('parent_id')
    def _check_parent(self):
        for module in self:
            if module.parent_id == module:
                raise ValidationError('A module cannot be its own parent.')
            if module.parent_id and module.parent_id.project_id != module.project_id:
                raise ValidationError('Parent module must belong to the same project.')


class QaTeam(models.Model):
    _name = 'qa.team'
    _description = 'QA Team'
    _inherit = ['mail.thread', 'qa.audit.mixin']
    _order = 'name'

    name = fields.Char(required=True)
    code = fields.Char()
    description = fields.Text()
    lead_id = fields.Many2one('res.users', string='Team Lead')
    member_ids = fields.Many2many('res.users', 'qa_team_member_rel', 'team_id', 'user_id',
                                  string='Members')
    project_ids = fields.Many2many('qa.project', 'qa_project_team_rel', 'team_id', 'project_id',
                                   string='Projects')
    active = fields.Boolean(default=True)
    company_id = fields.Many2one('res.company', required=True, index=True,
                                 default=lambda self: self.env.company)
    member_count = fields.Integer(compute='_compute_member_count')

    def _compute_member_count(self):
        for team in self:
            team.member_count = len(team.member_ids)


class QaProjectMember(models.Model):
    _name = 'qa.project.member'
    _description = 'QA Project Member'
    _order = 'project_id, role, user_id'
    _check_company_auto = True

    project_id = fields.Many2one('qa.project', required=True, ondelete='cascade', index=True)
    user_id = fields.Many2one('res.users', required=True, ondelete='cascade', index=True)
    role = fields.Selection([
        ('lead', 'QA Lead'),
        ('engineer', 'QA Engineer'),
        ('automation', 'Automation Engineer'),
        ('developer', 'Developer'),
        ('viewer', 'Product Manager / Viewer'),
    ], default='engineer', required=True)
    allocation = fields.Float(default=100.0, string='Allocation (%)')
    active = fields.Boolean(default=True)
    company_id = fields.Many2one(related='project_id.company_id', store=True, index=True)

    _project_user_uniq = models.Constraint(
        'unique (project_id, user_id)', 'A user can only be added once to a project.',
    )

    @api.constrains('allocation')
    def _check_allocation(self):
        for member in self:
            if member.allocation < 0 or member.allocation > 100:
                raise ValidationError('Allocation must be between 0 and 100.')
