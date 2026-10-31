# -*- coding: utf-8 -*-
from odoo import fields, models
from odoo.exceptions import UserError

BULK_MODELS = {
    'qa.test.case': 'Test Cases',
    'qa.bug': 'Bugs',
    'qa.test.run': 'Test Runs',
}


class BulkOperation(models.TransientModel):
    _name = 'qa.bulk.operation'
    _description = 'Bulk QA Operation'

    model_name = fields.Selection([
        ('qa.test.case', 'Test Cases'),
        ('qa.bug', 'Bugs'),
        ('qa.test.run', 'Test Runs'),
    ], default='qa.test.case', required=True)
    operation = fields.Selection([
        ('archive', 'Archive'),
        ('activate', 'Activate'),
        ('assign_engineer', 'Assign Engineer'),
        ('assign_developer', 'Assign Developer'),
        ('set_priority', 'Set Priority'),
        ('set_state', 'Set State'),
    ], default='archive', required=True)
    engineer_id = fields.Many2one('res.users', string='Engineer')
    developer_id = fields.Many2one('res.users', string='Developer')
    priority = fields.Selection([
        ('0', 'Low'), ('1', 'Medium'), ('2', 'High'), ('3', 'Critical'),
    ], default='1')
    case_state = fields.Selection([
        ('draft', 'Draft'), ('in_review', 'In Review'), ('approved', 'Approved'),
        ('deprecated', 'Deprecated'),
    ], default='draft')
    bug_state = fields.Selection([
        ('new', 'New'), ('confirmed', 'Confirmed'), ('assigned', 'Assigned'),
        ('in_progress', 'In Progress'), ('fixed', 'Fixed'), ('ready_for_retest', 'Ready for Retest'),
        ('verified', 'Verified'), ('closed', 'Closed'), ('reopened', 'Reopened'),
        ('duplicate', 'Duplicate'), ('wont_fix', "Won't Fix"),
    ], default='confirmed')
    record_ids = fields.Char(string='Record IDs', help='Comma separated IDs. Leave empty when launched from a list selection.')
    affected_count = fields.Integer(readonly=True)

    def _get_records(self):
        self.ensure_one()
        ids = self.env.context.get('active_ids') or []
        if not ids and self.record_ids:
            try:
                ids = [int(value.strip()) for value in self.record_ids.split(',') if value.strip()]
            except ValueError as exc:
                raise UserError('Record IDs must be comma separated integers.') from exc
        if not ids:
            raise UserError('Select records or enter record IDs.')
        return self.env[self.model_name].browse(ids).exists()

    def action_apply(self):
        self.ensure_one()
        records = self._get_records()
        if not records:
            raise UserError('No accessible records were found.')
        if self.operation in ('archive', 'activate') and 'active' not in records._fields:
            raise UserError('This model does not support archiving.')
        values = {}
        if self.operation == 'archive':
            values['active'] = False
        elif self.operation == 'activate':
            values['active'] = True
        elif self.operation == 'assign_engineer':
            if 'engineer_id' not in records._fields or not self.engineer_id:
                raise UserError('Select an engineer and a compatible model.')
            values['engineer_id'] = self.engineer_id.id
        elif self.operation == 'assign_developer':
            if 'developer_id' not in records._fields or not self.developer_id:
                raise UserError('Select a developer and a bug model.')
            values['developer_id'] = self.developer_id.id
        elif self.operation == 'set_priority':
            if 'priority' not in records._fields:
                raise UserError('This model has no priority field.')
            values['priority'] = self.priority
        elif self.operation == 'set_state':
            if self.model_name == 'qa.test.case':
                values['state'] = self.case_state
            elif self.model_name == 'qa.bug':
                values['status'] = self.bug_state
            else:
                raise UserError('State updates are only supported for test cases and bugs.')
        records.write(values)
        self.affected_count = len(records)
        self.env['qa.audit.log'].sudo().create({
            'user_id': self.env.uid,
            'model_name': self.model_name,
            'res_id': 0,
            'res_name': f'Bulk {self.operation}',
            'operation': 'write',
            'new_values': str(values),
            'context_note': f'Bulk operation on {len(records)} records',
            'company_id': self.env.company.id,
        })
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Bulk operation completed',
                'message': f'{len(records)} records updated.',
                'type': 'success',
            },
        }
