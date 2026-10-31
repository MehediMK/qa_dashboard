# -*- coding: utf-8 -*-
from odoo import api, fields, models


class QaAuditLog(models.Model):
    _name = 'qa.audit.log'
    _description = 'QA Audit Log'
    _order = 'create_date desc, id desc'
    _rec_name = 'res_name'

    user_id = fields.Many2one('res.users', required=True, index=True)
    model_name = fields.Char(required=True, index=True)
    res_id = fields.Integer(index=True)
    res_name = fields.Char()
    operation = fields.Selection([
        ('create', 'Create'),
        ('write', 'Update'),
        ('unlink', 'Delete'),
        ('override', 'Override'),
        ('status_change', 'Status Change'),
        ('import', 'Import'),
        ('export', 'Export'),
        ('login', 'Login'),
    ], required=True, index=True)
    old_values = fields.Text()
    new_values = fields.Text()
    context_note = fields.Text()
    ip_address = fields.Char()
    company_id = fields.Many2one('res.company', index=True)

    @api.model
    def _qa_log(self, model_name, res_id, operation, old_values=None, new_values=None,
                note=None, res_name=None, company_id=None):
        return self.sudo().create({
            'user_id': self.env.uid,
            'model_name': model_name,
            'res_id': res_id,
            'res_name': res_name,
            'operation': operation,
            'old_values': old_values,
            'new_values': new_values,
            'context_note': note,
            'company_id': company_id or self.env.company.id,
        })
