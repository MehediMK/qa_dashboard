# -*- coding: utf-8 -*-
from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError


class QaBug(models.Model):
    _name = 'qa.bug'
    _description = 'QA Bug'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'qa.audit.mixin']
    _order = 'priority desc, create_date desc'
    _check_company_auto = True

    name = fields.Char(string='Title', required=True, tracking=True)
    reference = fields.Char(readonly=True, copy=False, index=True)
    description = fields.Html()
    project_id = fields.Many2one('qa.project', required=True, ondelete='cascade', index=True,
                                 tracking=True)
    company_id = fields.Many2one(related='project_id.company_id', store=True, index=True)
    website_id = fields.Many2one('qa.website', ondelete='set null', index=True)
    environment_id = fields.Many2one('qa.environment', ondelete='set null', index=True)
    module_id = fields.Many2one('qa.module', ondelete='set null', index=True)
    test_case_id = fields.Many2one('qa.test.case', ondelete='set null', index=True)
    test_run_id = fields.Many2one('qa.test.run', ondelete='set null', index=True)
    test_result_id = fields.Many2one('qa.test.result', ondelete='set null', index=True)
    severity = fields.Selection([
        ('minor', 'Minor'), ('major', 'Major'), ('critical', 'Critical'), ('blocker', 'Blocker'),
    ], default='major', required=True, tracking=True, index=True)
    priority = fields.Selection([
        ('0', 'Low'), ('1', 'Medium'), ('2', 'High'), ('3', 'Critical'),
    ], default='1', required=True, tracking=True)
    developer_id = fields.Many2one('res.users', string='Assigned Developer', tracking=True)
    reporter_id = fields.Many2one('res.users', string='Reported By',
                                  default=lambda self: self.env.user, tracking=True)
    reproduction_steps = fields.Text()
    expected_result = fields.Text()
    actual_result = fields.Text()
    jira_id = fields.Char(string='External Jira ID', copy=False)
    jira_url = fields.Char()
    status = fields.Selection([
        ('new', 'New'),
        ('confirmed', 'Confirmed'),
        ('assigned', 'Assigned'),
        ('in_progress', 'In Progress'),
        ('fixed', 'Fixed'),
        ('ready_for_retest', 'Ready for Retest'),
        ('verified', 'Verified'),
        ('closed', 'Closed'),
        ('reopened', 'Reopened'),
        ('duplicate', 'Duplicate'),
        ('wont_fix', "Won't Fix"),
    ], default='new', required=True, tracking=True, index=True)
    resolution = fields.Text()
    resolved_date = fields.Datetime(readonly=True)
    attachment_ids = fields.Many2many('ir.attachment', 'qa_bug_attachment_rel', 'bug_id',
                                      'attachment_id', string='Attachments')
    related_bug_ids = fields.Many2many('qa.bug', 'qa_bug_related_rel', 'bug_id', 'related_id',
                                       string='Related Bugs')
    duplicate_of_id = fields.Many2one('qa.bug', string='Duplicate Of', ondelete='set null')
    comment_ids = fields.One2many('qa.bug.comment', 'bug_id', string='Comments')
    active = fields.Boolean(default=True)
    age_days = fields.Integer(compute='_compute_age_days')

    _bug_reference_uniq = models.Constraint(
        'unique (company_id, reference)', 'Bug reference must be unique per company.',
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('reference'):
                vals['reference'] = self.env['ir.sequence'].next_by_code('qa.bug') or 'BUG'
        return super().create(vals_list)

    @api.constrains('website_id', 'module_id', 'test_case_id', 'project_id')
    def _check_project_relations(self):
        for bug in self:
            for field_name, label in (
                ('website_id', 'website'), ('module_id', 'module'), ('test_case_id', 'test case'),
            ):
                record = bug[field_name]
                if record and record.project_id != bug.project_id:
                    raise ValidationError(f'The {label} does not belong to the selected project.')

    def _compute_age_days(self):
        now = fields.Datetime.now()
        for bug in self:
            bug.age_days = max(0, (now - bug.create_date).days) if bug.create_date else 0

    def _transition(self, allowed_from, new_status, note=None):
        for bug in self:
            if bug.status not in allowed_from:
                raise UserError(f'Cannot move bug {bug.reference} from {bug.status} to {new_status}.')
            old = bug.status
            values = {'status': new_status}
            if new_status in ('verified', 'closed'):
                values['resolved_date'] = fields.Datetime.now()
            bug.write(values)
            self.env['qa.audit.log'].sudo().create({
                'user_id': self.env.user.id,
                'model_name': bug._name,
                'res_id': bug.id,
                'res_name': bug.reference,
                'operation': 'status_change',
                'old_values': f'{{"status": "{old}"}}',
                'new_values': f'{{"status": "{new_status}"}}',
                'context_note': note,
                'company_id': bug.company_id.id,
            })
            bug.message_post(body=note or f'Status changed from {old} to {new_status}.')
        return True

    def action_confirm(self):
        return self._transition(('new', 'reopened'), 'confirmed')

    def action_assign(self):
        if any(not bug.developer_id for bug in self):
            raise UserError('Assign a developer before confirming the assignment.')
        return self._transition(('confirmed', 'reopened'), 'assigned')

    def action_start(self):
        return self._transition(('assigned',), 'in_progress')

    def action_fix(self):
        if any(not bug.resolution for bug in self):
            raise UserError('Describe the resolution before marking the bug fixed.')
        return self._transition(('in_progress',), 'fixed')

    def action_ready_retest(self):
        return self._transition(('fixed',), 'ready_for_retest')

    def action_verify(self):
        return self._transition(('ready_for_retest',), 'verified')

    def action_close(self):
        return self._transition(('verified', 'wont_fix', 'duplicate'), 'closed')

    def action_reopen(self):
        return self._transition(('fixed', 'ready_for_retest', 'verified', 'closed'), 'reopened')

    def action_mark_duplicate(self):
        if any(not bug.duplicate_of_id for bug in self):
            raise UserError('Select the original bug before marking this bug as a duplicate.')
        return self._transition(('new', 'confirmed', 'assigned', 'in_progress'), 'duplicate')

    def action_wont_fix(self):
        if any(not bug.resolution for bug in self):
            raise UserError('Describe why the bug will not be fixed.')
        return self._transition(('new', 'confirmed', 'assigned', 'in_progress', 'reopened'), 'wont_fix')

    def action_create_jira_issue(self):
        self.ensure_one()
        integration = self.env['qa.integration'].search([
            ('type', '=', 'jira'), ('active', '=', True),
            ('company_id', '=', self.company_id.id),
        ], limit=1)
        if not integration:
            raise UserError('Configure an active Jira integration first.')
        integration.create_jira_issue(self)
        return True


class QaBugComment(models.Model):
    _name = 'qa.bug.comment'
    _description = 'Bug Comment'
    _order = 'create_date desc'

    bug_id = fields.Many2one('qa.bug', required=True, ondelete='cascade', index=True)
    author_id = fields.Many2one('res.users', default=lambda self: self.env.user, required=True)
    body = fields.Text(required=True)
    is_internal = fields.Boolean(default=True)
    company_id = fields.Many2one(related='bug_id.company_id', store=True, index=True)

    @api.model_create_multi
    def create(self, vals_list):
        comments = super().create(vals_list)
        for comment in comments:
            comment.bug_id.message_post(body=f'{comment.author_id.name}: {comment.body}')
        return comments
