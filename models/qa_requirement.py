# -*- coding: utf-8 -*-
from odoo import api, fields, models
from odoo.exceptions import ValidationError


class QaRequirement(models.Model):
    _name = 'qa.requirement'
    _description = 'QA Requirement'
    _inherit = ['mail.thread', 'qa.audit.mixin']
    _order = 'project_id, priority desc, name'
    _check_company_auto = True

    name = fields.Char(required=True, tracking=True)
    code = fields.Char(required=True)
    project_id = fields.Many2one('qa.project', required=True, ondelete='cascade', index=True)
    company_id = fields.Many2one(related='project_id.company_id', store=True, index=True)
    module_id = fields.Many2one('qa.module', ondelete='set null', index=True)
    description = fields.Html()
    acceptance_criteria = fields.Text()
    priority = fields.Selection([
        ('0', 'Low'), ('1', 'Medium'), ('2', 'High'), ('3', 'Critical'),
    ], default='1', required=True)
    state = fields.Selection([
        ('draft', 'Draft'), ('approved', 'Approved'), ('implemented', 'Implemented'),
        ('verified', 'Verified'), ('obsolete', 'Obsolete'),
    ], default='draft', required=True, tracking=True)
    owner_id = fields.Many2one('res.users', string='Owner')
    test_case_ids = fields.Many2many('qa.test.case', 'qa_requirement_case_rel', 'requirement_id',
                                     'case_id', string='Test Cases')
    suite_ids = fields.Many2many('qa.test.suite', 'qa_requirement_suite_rel', 'requirement_id',
                                 'suite_id', string='Test Suites')
    bug_ids = fields.Many2many('qa.bug', 'qa_requirement_bug_rel', 'requirement_id', 'bug_id',
                               string='Defects')
    coverage_state = fields.Selection([
        ('uncovered', 'Uncovered'), ('covered', 'Covered'), ('failed', 'Failing'),
    ], compute='_compute_coverage', store=True)
    coverage_percentage = fields.Float(compute='_compute_coverage', store=True)
    case_count = fields.Integer(compute='_compute_coverage', store=True)
    defect_count = fields.Integer(compute='_compute_coverage', store=True)

    _requirement_code_uniq = models.Constraint(
        'unique (company_id, code)', 'Requirement reference must be unique per company.',
    )

    @api.constrains('module_id', 'project_id')
    def _check_module(self):
        for requirement in self:
            if requirement.module_id and requirement.module_id.project_id != requirement.project_id:
                raise ValidationError('The module does not belong to the selected project.')

    @api.depends('test_case_ids', 'test_case_ids.last_result', 'bug_ids')
    def _compute_coverage(self):
        for requirement in self:
            cases = requirement.test_case_ids
            requirement.case_count = len(cases)
            requirement.defect_count = len(requirement.bug_ids)
            if cases.filtered(lambda c: c.last_result == 'failed'):
                requirement.coverage_state = 'failed'
                requirement.coverage_percentage = 100.0
            elif cases.filtered(lambda c: c.state in ('approved', 'in_review') or c.automation_status == 'automated'):
                requirement.coverage_state = 'covered'
                requirement.coverage_percentage = 100.0
            elif cases:
                requirement.coverage_state = 'covered'
                requirement.coverage_percentage = 50.0
            else:
                requirement.coverage_state = 'uncovered'
                requirement.coverage_percentage = 0.0

    def action_open_cases(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Traceable Test Cases',
            'res_model': 'qa.test.case',
            'view_mode': 'list,form',
            'domain': [('id', 'in', self.test_case_ids.ids)],
            'context': {'default_project_id': self.project_id.id},
        }

    def action_open_bugs(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Requirement Defects',
            'res_model': 'qa.bug',
            'view_mode': 'list,form',
            'domain': [('id', 'in', self.bug_ids.ids)],
        }
