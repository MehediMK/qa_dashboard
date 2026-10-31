# -*- coding: utf-8 -*-
import json

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError


class QaReview(models.Model):
    _name = 'qa.review'
    _description = 'QA Execution Review'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'qa.audit.mixin']
    _order = 'create_date desc'
    _check_company_auto = True

    name = fields.Char(default='New Review', required=True)
    run_id = fields.Many2one('qa.test.run', required=True, ondelete='cascade', index=True)
    project_id = fields.Many2one(related='run_id.project_id', store=True, index=True)
    company_id = fields.Many2one(related='run_id.company_id', store=True, index=True)
    reviewer_id = fields.Many2one('res.users', required=True, string='Reviewer',
                                  default=lambda self: self.env.user)
    requested_by_id = fields.Many2one('res.users', string='Requested By',
                                      default=lambda self: self.env.user)
    state = fields.Selection([
        ('pending', 'Pending Review'),
        ('approved', 'Approved'),
        ('changes_requested', 'Changes Requested'),
        ('escalated', 'Escalated'),
        ('overridden', 'Overridden'),
    ], default='pending', required=True, tracking=True, index=True)
    decision_note = fields.Text()
    override_result = fields.Selection([
        ('passed', 'Passed'), ('failed', 'Failed'),
    ], string='Override Outcome')
    original_pass_rate = fields.Float(readonly=True)
    original_run_status = fields.Char(readonly=True)
    reviewed_at = fields.Datetime(readonly=True)
    due_date = fields.Date()
    comment_ids = fields.One2many('qa.review.comment', 'review_id', string='Comments')
    history_ids = fields.One2many('qa.review.history', 'review_id', string='History')
    blocking_comment_count = fields.Integer(compute='_compute_comment_counts')
    comment_count = fields.Integer(compute='_compute_comment_counts')

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('name') or vals.get('name') == 'New Review':
                vals['name'] = self.env['ir.sequence'].next_by_code('qa.review') or 'REV'
            run = self.env['qa.test.run'].browse(vals.get('run_id'))
            vals.setdefault('original_pass_rate', run.pass_rate)
            vals.setdefault('original_run_status', run.status)
        return super().create(vals_list)

    def _compute_comment_counts(self):
        for review in self:
            review.comment_count = len(review.comment_ids)
            review.blocking_comment_count = len(review.comment_ids.filtered('is_blocking'))

    def _check_reviewer(self):
        user = self.env.user
        is_lead = user.has_group('qa_dashboard.group_qa_lead') or \
            user.has_group('qa_dashboard.group_qa_admin')
        if not is_lead:
            raise AccessError('Only QA Leads and QA Administrators can decide reviews.')
        if self.reviewer_id != user and not user.has_group('qa_dashboard.group_qa_admin'):
            raise AccessError('Only the assigned reviewer can decide this review.')

    def _log_history(self, action, from_state, to_state, note=None):
        self.ensure_one()
        return self.env['qa.review.history'].create({
            'review_id': self.id,
            'action': action,
            'from_state': from_state,
            'to_state': to_state,
            'user_id': self.env.user.id,
            'note': note,
        })

    def action_approve(self):
        for review in self:
            review._check_reviewer()
            if review.state != 'pending':
                raise UserError('Only pending reviews can be approved.')
            if review.blocking_comment_count:
                raise UserError('Resolve all blocking comments before approving.')
            old = review.state
            review.write({'state': 'approved', 'reviewed_at': fields.Datetime.now()})
            review._log_history('approve', old, review.state, review.decision_note)
            review.run_id.message_post(
                body=f'Execution approved by {self.env.user.name}.',
                partner_ids=[review.requested_by_id.partner_id.id] if review.requested_by_id else [],
            )
        return True

    def action_request_changes(self):
        for review in self:
            review._check_reviewer()
            if review.state != 'pending':
                raise UserError('Only pending reviews can request changes.')
            if not review.decision_note:
                raise UserError('Describe the requested changes in the decision note.')
            old = review.state
            review.write({'state': 'changes_requested', 'reviewed_at': fields.Datetime.now()})
            review._log_history('request_changes', old, review.state, review.decision_note)
            review.run_id.message_post(
                body=f'Changes requested by {self.env.user.name}: {review.decision_note}',
                partner_ids=[review.requested_by_id.partner_id.id] if review.requested_by_id else [],
            )
        return True

    def action_escalate(self):
        for review in self:
            review._check_reviewer()
            if review.state != 'pending':
                raise UserError('Only pending reviews can be escalated.')
            if not review.decision_note:
                raise UserError('Describe the escalation reason in the decision note.')
            old = review.state
            review.write({'state': 'escalated', 'reviewed_at': fields.Datetime.now()})
            review._log_history('escalate', old, review.state, review.decision_note)
            review.run_id.message_post(body=f'Review escalated by {self.env.user.name}.')
        return True

    def action_override(self):
        for review in self:
            review._check_reviewer()
            if not review.decision_note:
                raise UserError('An override justification is mandatory.')
            if not review.override_result:
                raise UserError('Select the override outcome.')
            if review.state in ('approved', 'changes_requested'):
                raise UserError('This review has already been decided.')
            old = review.state
            original_status = review.run_id.status
            review.write({
                'state': 'overridden',
                'reviewed_at': fields.Datetime.now(),
                'original_run_status': original_status,
                'original_pass_rate': review.run_id.pass_rate,
            })
            review.run_id.write({
                'status': 'completed' if review.override_result == 'passed' else 'failed',
            })
            review._log_history(
                'override', old, review.state,
                f'Original run status {original_status}; override {review.override_result}. '
                f'{review.decision_note}',
            )
            self.env['qa.audit.log'].sudo().create({
                'user_id': self.env.user.id,
                'model_name': 'qa.review',
                'res_id': review.id,
                'res_name': review.name,
                'operation': 'override',
                'old_values': json.dumps({
                    'run_status': original_status,
                    'pass_rate': review.original_pass_rate,
                }),
                'new_values': json.dumps({
                    'run_status': review.override_result,
                    'reason': review.decision_note,
                }),
                'context_note': review.decision_note,
                'company_id': review.company_id.id,
            })
            review.run_id.message_post(body=f'Review outcome overridden to {review.override_result} '
                                            f'by {self.env.user.name}. Reason: {review.decision_note}')
        return True

    def action_add_comment(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Add Review Comment',
            'res_model': 'qa.review.comment',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_review_id': self.id},
        }

    def action_open_run(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Test Run',
            'res_model': 'qa.test.run',
            'res_id': self.run_id.id,
            'view_mode': 'form',
        }


class QaReviewComment(models.Model):
    _name = 'qa.review.comment'
    _description = 'QA Review Comment'
    _inherit = ['mail.thread']
    _order = 'create_date desc'

    review_id = fields.Many2one('qa.review', required=True, ondelete='cascade', index=True)
    result_id = fields.Many2one('qa.test.result', ondelete='cascade', index=True)
    step_id = fields.Many2one('qa.step.execution', ondelete='cascade', index=True)
    author_id = fields.Many2one('res.users', default=lambda self: self.env.user, required=True)
    comment = fields.Text(required=True)
    is_blocking = fields.Boolean()
    company_id = fields.Many2one(related='review_id.company_id', store=True, index=True)

    @api.model_create_multi
    def create(self, vals_list):
        comments = super().create(vals_list)
        for comment in comments:
            comment.review_id.message_post(body=f'Review comment by {comment.author_id.name}: '
                                                 f'{comment.comment}')
        return comments


class QaReviewHistory(models.Model):
    _name = 'qa.review.history'
    _description = 'QA Review History'
    _order = 'create_date desc'

    review_id = fields.Many2one('qa.review', required=True, ondelete='cascade', index=True)
    action = fields.Char(required=True)
    from_state = fields.Char()
    to_state = fields.Char()
    user_id = fields.Many2one('res.users', default=lambda self: self.env.user, required=True)
    note = fields.Text()
    company_id = fields.Many2one(related='review_id.company_id', store=True, index=True)
