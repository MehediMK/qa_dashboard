# -*- coding: utf-8 -*-
import json

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError

CONTENT_FIELDS = (
    'name', 'description', 'preconditions', 'expected_result', 'test_data',
)


class QaTestTag(models.Model):
    _name = 'qa.test.tag'
    _description = 'Test Tag'
    _order = 'name'

    name = fields.Char(required=True)
    color = fields.Integer(default=0)
    project_id = fields.Many2one('qa.project', ondelete='cascade', index=True)
    description = fields.Text()
    company_id = fields.Many2one('res.company', required=True, index=True,
                                 default=lambda self: self.env.company)

    _tag_uniq = models.Constraint(
        'unique (company_id, project_id, name)', 'This tag already exists for the project.',
    )


class QaTestSuite(models.Model):
    _name = 'qa.test.suite'
    _description = 'Test Suite'
    _inherit = ['mail.thread', 'qa.audit.mixin']
    _order = 'project_id, priority, name'
    _check_company_auto = True

    name = fields.Char(required=True, tracking=True)
    code = fields.Char(required=True, tracking=True)
    project_id = fields.Many2one('qa.project', required=True, ondelete='cascade', index=True)
    company_id = fields.Many2one(related='project_id.company_id', store=True, index=True)
    module_id = fields.Many2one('qa.module', ondelete='set null', index=True)
    description = fields.Text()
    engineer_id = fields.Many2one('res.users', string='Assigned Engineer')
    priority = fields.Selection([
        ('0', 'Low'), ('1', 'Medium'), ('2', 'High'), ('3', 'Critical'),
    ], default='1', required=True)
    suite_type = fields.Selection([
        ('functional', 'Functional'),
        ('regression', 'Regression'),
        ('smoke', 'Smoke'),
        ('sanity', 'Sanity'),
        ('api', 'API'),
        ('performance', 'Performance'),
        ('security', 'Security'),
        ('accessibility', 'Accessibility'),
        ('mixed', 'Mixed'),
    ], default='functional', required=True)
    active = fields.Boolean(default=True)
    tag_ids = fields.Many2many('qa.test.tag', 'qa_suite_tag_rel', 'suite_id', 'tag_id',
                               string='Tags')
    case_ids = fields.One2many('qa.test.case', 'suite_id', string='Test Cases')
    case_count = fields.Integer(compute='_compute_case_count')
    automated_count = fields.Integer(compute='_compute_case_count')
    requirement_ids = fields.Many2many('qa.requirement', 'qa_requirement_suite_rel',
                                       'suite_id', 'requirement_id', string='Requirements')

    _suite_code_uniq = models.Constraint(
        'unique (company_id, code)', 'Suite reference must be unique per company.',
    )

    @api.constrains('module_id', 'project_id')
    def _check_module_project(self):
        for suite in self:
            if suite.module_id and suite.module_id.project_id != suite.project_id:
                raise ValidationError('The module does not belong to the selected project.')

    def _compute_case_count(self):
        for suite in self:
            suite.case_count = len(suite.case_ids)
            suite.automated_count = len(suite.case_ids.filtered(
                lambda c: c.automation_status in ('automated', 'ready')))

    def action_open_cases(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Test Cases',
            'res_model': 'qa.test.case',
            'view_mode': 'list,form',
            'domain': [('suite_id', '=', self.id)],
            'context': {'default_suite_id': self.id, 'default_project_id': self.project_id.id,
                        'default_module_id': self.module_id.id or False},
        }

    def action_new_run(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'New Test Run',
            'res_model': 'qa.test.run',
            'view_mode': 'form',
            'target': 'current',
            'context': {
                'default_project_id': self.project_id.id,
                'default_suite_ids': [(6, 0, [self.id])],
                'default_run_type': 'manual',
            },
        }


class QaTestCase(models.Model):
    _name = 'qa.test.case'
    _description = 'Test Case'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'qa.audit.mixin']
    _order = 'project_id, priority desc, name'
    _check_company_auto = True

    name = fields.Char(required=True, tracking=True, index=True)
    code = fields.Char(required=True, tracking=True, index=True)
    description = fields.Html()
    project_id = fields.Many2one('qa.project', required=True, ondelete='cascade', index=True,
                                 tracking=True)
    company_id = fields.Many2one(related='project_id.company_id', store=True, index=True)
    module_id = fields.Many2one('qa.module', ondelete='set null', index=True)
    suite_id = fields.Many2one('qa.test.suite', ondelete='set null', index=True)
    website_id = fields.Many2one('qa.website', ondelete='set null', index=True)
    test_type = fields.Selection([
        ('functional', 'Functional'),
        ('ui', 'UI'),
        ('api', 'API'),
        ('integration', 'Integration'),
        ('regression', 'Regression'),
        ('smoke', 'Smoke'),
        ('sanity', 'Sanity'),
        ('security', 'Security'),
        ('performance', 'Performance'),
        ('accessibility', 'Accessibility'),
        ('compatibility', 'Compatibility'),
        ('exploratory', 'Exploratory'),
    ], default='functional', required=True, tracking=True)
    priority = fields.Selection([
        ('0', 'Low'), ('1', 'Medium'), ('2', 'High'), ('3', 'Critical'),
    ], default='1', required=True, tracking=True)
    severity = fields.Selection([
        ('minor', 'Minor'), ('major', 'Major'), ('critical', 'Critical'), ('blocker', 'Blocker'),
    ], default='major', required=True)
    preconditions = fields.Text()
    expected_result = fields.Text()
    test_data = fields.Text()
    engineer_id = fields.Many2one('res.users', string='Assigned Engineer', tracking=True)
    automation_status = fields.Selection([
        ('manual', 'Manual'),
        ('ready', 'Automation Ready'),
        ('automated', 'Automated'),
        ('broken', 'Automation Broken'),
    ], default='manual', required=True, tracking=True)
    automation_framework = fields.Selection([
        ('playwright', 'Playwright'),
        ('cypress', 'Cypress'),
        ('selenium', 'Selenium'),
        ('postman', 'Postman / Newman'),
        ('k6', 'k6'),
        ('none', 'None'),
    ], default='none')
    tag_ids = fields.Many2many('qa.test.tag', 'qa_test_case_tag_rel', 'case_id', 'tag_id',
                               string='Tags')
    version = fields.Integer(default=1, readonly=True, copy=False)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('in_review', 'In Review'),
        ('approved', 'Approved'),
        ('deprecated', 'Deprecated'),
    ], default='draft', required=True, tracking=True, index=True)
    active = fields.Boolean(default=True)
    step_ids = fields.One2many('qa.test.step', 'case_id', string='Test Steps', copy=True)
    data_ids = fields.One2many('qa.test.data', 'case_id', string='Test Data Records', copy=True)
    current_version_id = fields.Many2one('qa.test.case.version', readonly=True, copy=False,
                                         ondelete='set null')
    version_ids = fields.One2many('qa.test.case.version', 'case_id', string='Versions',
                                  readonly=True, copy=False)
    requirement_ids = fields.Many2many('qa.requirement', 'qa_requirement_case_rel',
                                       'case_id', 'requirement_id', string='Requirements')
    result_ids = fields.One2many('qa.test.result', 'case_id', string='Execution Results',
                                 copy=False)
    bug_ids = fields.One2many('qa.bug', 'test_case_id', string='Bugs', copy=False)
    estimated_duration = fields.Float(default=5.0, help='Estimated duration in minutes.')
    last_result = fields.Selection([
        ('not_run', 'Not Run'), ('passed', 'Passed'), ('failed', 'Failed'),
        ('blocked', 'Blocked'), ('skipped', 'Skipped'), ('flaky', 'Flaky'),
    ], compute='_compute_last_result', search='_search_last_result')
    step_count = fields.Integer(compute='_compute_step_count')
    execution_count = fields.Integer(compute='_compute_step_count')
    change_summary = fields.Char(help='Summary stored with the next generated version.')

    _case_code_uniq = models.Constraint(
        'unique (company_id, code)', 'Test case reference must be unique per company.',
    )

    @api.depends('step_ids')
    def _compute_step_count(self):
        for case in self:
            case.step_count = len(case.step_ids)
            case.execution_count = self.env['qa.test.result'].search_count(
                [('case_id', '=', case.id)]) if case.id else 0

    @api.depends('result_ids.status')
    def _compute_last_result(self):
        for case in self:
            result = self.env['qa.test.result'].search(
                [('case_id', '=', case.id)], order='write_date desc', limit=1)
            case.last_result = result.status if result else 'not_run'

    def _search_last_result(self, operator, value):
        if operator not in ('=', '!=', 'in', 'not in'):
            return NotImplemented
        if isinstance(value, str) or not hasattr(value, '__iter__'):
            values = {value}
        else:
            values = set(value)
        # ``last_result`` is the status of the most recent result only. A case
        # without any result behaves like ``not_run``.
        self.env.flush_all()
        self.env.cr.execute("""
            SELECT DISTINCT ON (case_id) case_id, status
              FROM qa_test_result
             WHERE case_id IS NOT NULL
             ORDER BY case_id, write_date DESC, id DESC
        """)
        latest = dict(self.env.cr.fetchall())
        matched = [
            case_id for case_id, status in latest.items()
            if status in values
        ]
        if operator in ('!=', 'not in'):
            matched = [
                case_id for case_id, status in latest.items()
                if status not in values
            ]
            if 'not_run' not in values:
                # Cases without any execution have an implicit ``not_run``
                # status and therefore also match a negative filter.
                matched.extend(self.search([
                    ('id', 'not in', list(latest)),
                ]).ids)
        return [('id', 'in', matched)]

    @api.constrains('suite_id', 'module_id', 'website_id', 'project_id')
    def _check_relations(self):
        for case in self:
            if case.suite_id and case.suite_id.project_id != case.project_id:
                raise ValidationError('The suite does not belong to the selected project.')
            if case.module_id and case.module_id.project_id != case.project_id:
                raise ValidationError('The module does not belong to the selected project.')
            if case.website_id and case.website_id.project_id != case.project_id:
                raise ValidationError('The website does not belong to the selected project.')

    # ------------------------------------------------------------------
    # Versioning
    # ------------------------------------------------------------------
    def _snapshot_payload(self):
        self.ensure_one()
        steps = []
        for step in self.step_ids.sorted('sequence'):
            steps.append({
                'sequence': step.sequence,
                'action': step.action,
                'input_data': step.input_data,
                'expected_result': step.expected_result,
                'description': step.description,
                'selector': step.selector,
                'automation_action': step.automation_action,
                'timeout': step.timeout,
                'attachment_name': step.attachment_id.name if step.attachment_id else False,
            })
        return {
            'name': self.name,
            'description': self.description or '',
            'preconditions': self.preconditions or '',
            'expected_result': self.expected_result or '',
            'test_data': self.test_data or '',
            'steps_json': steps,
            'test_type': self.test_type,
            'priority': self.priority,
            'severity': self.severity,
        }

    def _version_is_locked(self):
        self.ensure_one()
        if not self.current_version_id:
            return False
        return bool(self.env['qa.test.result'].search_count([
            ('case_version_id', '=', self.current_version_id.id),
        ]))

    def _create_version(self, payload, note=None):
        self.ensure_one()
        version_number = max(self.version_ids.mapped('version') or [0]) + 1
        self.version_ids.filtered('is_current').write({'is_current': False})
        version = self.env['qa.test.case.version'].create({
            'case_id': self.id,
            'version': version_number,
            'name': payload.get('name') or self.name,
            'description': payload.get('description'),
            'preconditions': payload.get('preconditions'),
            'expected_result': payload.get('expected_result'),
            'test_data': payload.get('test_data'),
            'steps_json': payload.get('steps_json'),
            'change_summary': note or self.change_summary or 'Version created',
            'created_by_id': self.env.user.id,
            'is_current': True,
            'company_id': self.company_id.id,
        })
        self.with_context(qa_versioning=True, qa_no_audit=True).write({
            'current_version_id': version.id,
            'version': version_number,
            'change_summary': False,
        })
        return version

    def _sync_current_version(self, force_new=False):
        for case in self:
            payload = case._snapshot_payload()
            if not case.current_version_id:
                case._create_version(payload, note='Initial version')
                continue
            if force_new or case._version_is_locked():
                case._create_version(payload, note=case.change_summary or 'Test case content updated')
            else:
                case.current_version_id.with_context(qa_no_audit=True).write({
                    'name': payload['name'],
                    'description': payload['description'],
                    'preconditions': payload['preconditions'],
                    'expected_result': payload['expected_result'],
                    'test_data': payload['test_data'],
                    'steps_json': payload['steps_json'],
                })

    @api.model_create_multi
    def create(self, vals_list):
        cases = super().create(vals_list)
        for case in cases:
            case._sync_current_version()
        return cases

    def write(self, vals):
        if self.env.context.get('qa_versioning'):
            return super().write(vals)
        content_changed = any(field in vals for field in CONTENT_FIELDS)
        was_approved = {case.id: case.state == 'approved' for case in self}
        result = super().write(vals)
        if content_changed:
            for case in self:
                case._sync_current_version(force_new=was_approved.get(case.id, False))
            require_review = self.env['ir.config_parameter'].sudo().get_param(
                'qa_dashboard.require_review_on_change', 'True') == 'True'
            if require_review and any(was_approved.values()):
                self.with_context(qa_versioning=True).write({'state': 'in_review'})
                self.message_post(body='Approved test case content changed. A new version was '
                                       'created and the case was returned to review.')
        return result

    def _on_steps_changed(self):
        require_review = self.env['ir.config_parameter'].sudo().get_param(
            'qa_dashboard.require_review_on_change', 'True') == 'True'
        for case in self:
            case._sync_current_version(force_new=case.state == 'approved')
            if case.state == 'approved' and require_review:
                case.with_context(qa_versioning=True).write({'state': 'in_review'})

    def action_submit_review(self):
        for case in self:
            if case.state not in ('draft', 'in_review'):
                raise UserError('Only draft test cases can be submitted for review.')
            case.state = 'in_review'
            case.message_post(body='Test case submitted for approval.')
        return True

    def action_approve(self):
        if not (self.env.user.has_group('qa_dashboard.group_qa_lead')
                or self.env.user.has_group('qa_dashboard.group_qa_admin')):
            raise UserError('Only QA Leads and QA Administrators can approve test cases.')
        for case in self:
            case._sync_current_version()
            case.with_context(qa_versioning=True).write({'state': 'approved'})
            case.message_post(body='Test case approved.')
        return True

    def action_deprecate(self):
        self.with_context(qa_versioning=True).write({'state': 'deprecated'})
        return True

    def action_duplicate(self):
        self.ensure_one()
        suffix = fields.Datetime.now().strftime('%Y%m%d%H%M%S')
        new_case = self.copy({
            'name': f'{self.name} (Copy)',
            'code': f'{self.code}-COPY-{suffix}',
            'state': 'draft',
            'version': 1,
            'current_version_id': False,
            'change_summary': f'Duplicated from {self.code}',
        })
        new_case.message_post(body=f'Duplicated from {self.code}.')
        return {
            'type': 'ir.actions.act_window',
            'name': 'Test Case',
            'res_model': 'qa.test.case',
            'res_id': new_case.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def action_new_run(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'New Test Run',
            'res_model': 'qa.test.run',
            'view_mode': 'form',
            'context': {
                'default_project_id': self.project_id.id,
                'default_case_ids': [(6, 0, self.ids)],
                'default_run_type': 'manual',
            },
        }

    def action_view_results(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Execution Results',
            'res_model': 'qa.test.result',
            'view_mode': 'list,form',
            'domain': [('case_id', '=', self.id)],
        }


class QaTestStep(models.Model):
    _name = 'qa.test.step'
    _description = 'Test Step'
    _order = 'case_id, sequence, id'

    case_id = fields.Many2one('qa.test.case', required=True, ondelete='cascade', index=True)
    sequence = fields.Integer(default=10, required=True)
    action = fields.Text(required=True, help='Action to perform.')
    input_data = fields.Text(string='Input / Test Data')
    expected_result = fields.Text(required=True)
    description = fields.Text()
    attachment_id = fields.Many2one('ir.attachment', string='Attachment')
    selector = fields.Char(help='Automation selector (CSS / XPath / test id).')
    automation_action = fields.Selection([
        ('goto', 'Navigate'),
        ('click', 'Click'),
        ('fill', 'Fill'),
        ('select', 'Select'),
        ('check', 'Check'),
        ('assert_text', 'Assert Text'),
        ('assert_visible', 'Assert Visible'),
        ('wait', 'Wait'),
        ('custom', 'Custom'),
    ], default='custom')
    timeout = fields.Integer(default=30, help='Seconds')
    company_id = fields.Many2one(related='case_id.company_id', store=True, index=True)

    @api.model_create_multi
    def create(self, vals_list):
        steps = super().create(vals_list)
        steps.mapped('case_id')._on_steps_changed()
        return steps

    def write(self, vals):
        result = super().write(vals)
        self.mapped('case_id')._on_steps_changed()
        return result

    def unlink(self):
        cases = self.mapped('case_id')
        result = super().unlink()
        cases._on_steps_changed()
        return result


class QaTestData(models.Model):
    _name = 'qa.test.data'
    _description = 'Test Data'
    _inherit = ['qa.audit.mixin']

    name = fields.Char(required=True)
    code = fields.Char()
    project_id = fields.Many2one('qa.project', required=True, ondelete='cascade', index=True)
    company_id = fields.Many2one(related='project_id.company_id', store=True, index=True)
    case_id = fields.Many2one('qa.test.case', ondelete='cascade', index=True)
    data_type = fields.Selection([
        ('text', 'Text'), ('json', 'JSON'), ('csv', 'CSV'), ('credentials', 'Credentials'),
        ('file', 'File'), ('url', 'URL'),
    ], default='text', required=True)
    value = fields.Text()
    description = fields.Text()
    is_sensitive = fields.Boolean(help='Sensitive values are masked in lists and audit logs.')
    masked_value = fields.Char(compute='_compute_masked_value')

    @api.depends('value', 'is_sensitive')
    def _compute_masked_value(self):
        for data in self:
            data.masked_value = '********' if data.is_sensitive and data.value else (data.value or '')


class QaTestCaseVersion(models.Model):
    _name = 'qa.test.case.version'
    _description = 'Test Case Version'
    _order = 'case_id, version desc'
    _check_company_auto = True

    case_id = fields.Many2one('qa.test.case', required=True, ondelete='cascade', index=True)
    company_id = fields.Many2one(related='case_id.company_id', store=True, index=True)
    version = fields.Integer(required=True, readonly=True)
    name = fields.Char(required=True)
    description = fields.Html()
    preconditions = fields.Text()
    expected_result = fields.Text()
    test_data = fields.Text()
    steps_json = fields.Json()
    change_summary = fields.Char()
    created_by_id = fields.Many2one('res.users', default=lambda self: self.env.user, readonly=True)
    is_current = fields.Boolean(default=False, index=True)
    state = fields.Selection([
        ('draft', 'Draft'), ('approved', 'Approved'), ('archived', 'Archived'),
    ], default='draft')
    result_count = fields.Integer(compute='_compute_result_count')
    test_type = fields.Char()
    priority = fields.Char()
    severity = fields.Char()

    _version_uniq = models.Constraint(
        'unique (case_id, version)', 'Version numbers must be unique per test case.',
    )

    def _compute_result_count(self):
        for version in self:
            version.result_count = self.env['qa.test.result'].search_count(
                [('case_version_id', '=', version.id)])

    def action_view_results(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Execution Results',
            'res_model': 'qa.test.result',
            'view_mode': 'list,form',
            'domain': [('case_version_id', '=', self.id)],
        }
