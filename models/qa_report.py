# -*- coding: utf-8 -*-
import base64
import json
import logging
from datetime import date, timedelta

from odoo import api, fields, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class QaReport(models.Model):
    _name = 'qa.report'
    _description = 'QA Report'
    _inherit = ['mail.thread']
    _order = 'create_date desc'

    name = fields.Char(required=True, default='QA Report')
    report_type = fields.Selection([
        ('executive', 'QA Executive Summary'),
        ('project', 'Project Quality Report'),
        ('execution', 'Test Execution Report'),
        ('coverage', 'Test Case Coverage Report'),
        ('defect', 'Defect Summary'),
        ('regression', 'Regression Report'),
        ('review', 'QA Review Report'),
        ('automation', 'Automation Coverage Report'),
        ('team', 'Team Performance Report'),
        ('traceability', 'Requirement Traceability Report'),
    ], default='executive', required=True)
    project_id = fields.Many2one('qa.project', ondelete='cascade', index=True)
    company_id = fields.Many2one('res.company', required=True, index=True,
                                 default=lambda self: self.env.company)
    date_from = fields.Date(default=lambda self: date.today() - timedelta(days=30))
    date_to = fields.Date(default=fields.Date.context_today)
    export_format = fields.Selection([
        ('csv', 'CSV'), ('xlsx', 'XLSX'), ('json', 'JSON'), ('pdf', 'PDF'),
    ], default='xlsx', required=True)
    schedule = fields.Selection([
        ('none', 'Manual'), ('daily', 'Daily'), ('weekly', 'Weekly'), ('monthly', 'Monthly'),
    ], default='none', required=True)
    recipients = fields.Char(help='Comma separated email addresses.')
    active = fields.Boolean(default=True)
    state = fields.Selection([
        ('draft', 'Draft'), ('generated', 'Generated'), ('error', 'Error'),
    ], default='draft', readonly=True)
    last_generated = fields.Datetime(readonly=True)
    next_run = fields.Datetime()
    attachment_id = fields.Many2one('ir.attachment', readonly=True)
    error_message = fields.Text(readonly=True)
    row_count = fields.Integer(readonly=True)
    created_by_id = fields.Many2one('res.users', default=lambda self: self.env.user)

    def _report_domain(self):
        self.ensure_one()
        domain = [('company_id', '=', self.company_id.id)]
        if self.project_id:
            domain.append(('project_id', '=', self.project_id.id))
        return domain

    def action_generate(self):
        for report in self:
            try:
                data = self.env['qa.export.service'].generate_report_data(report)
                content = self.env['qa.export.service'].render(
                    data, report.export_format, report.name
                )
                extension = {'csv': 'csv', 'xlsx': 'xlsx', 'json': 'json', 'pdf': 'pdf'}[
                    report.export_format]
                filename = f'{report.name.replace(" ", "_")}_{fields.Date.today()}.{extension}'
                attachment = self.env['ir.attachment'].create({
                    'name': filename,
                    'datas': base64.b64encode(content),
                    'mimetype': self._mimetype(report.export_format),
                    'res_model': 'qa.report',
                    'res_id': report.id,
                })
                report.write({
                    'state': 'generated',
                    'last_generated': fields.Datetime.now(),
                    'attachment_id': attachment.id,
                    'error_message': False,
                    'row_count': data.get('row_count', 0),
                })
                report._schedule_next()
                report._send_email(attachment)
            except Exception as exc:
                _logger.exception('QA report generation failed')
                report.write({'state': 'error', 'error_message': str(exc)[:2000]})
                raise UserError(f'Unable to generate report: {exc}') from exc
        return True

    def _mimetype(self, fmt):
        return {
            'csv': 'text/csv', 'xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            'json': 'application/json', 'pdf': 'application/pdf',
        }[fmt]

    def _schedule_next(self):
        for report in self:
            if report.schedule == 'none':
                report.next_run = False
            else:
                now = fields.Datetime.now()
                delta = {'daily': 1, 'weekly': 7, 'monthly': 30}[report.schedule]
                report.next_run = now + timedelta(days=delta)

    def _send_email(self, attachment):
        self.ensure_one()
        if not self.recipients:
            return
        emails = [e.strip() for e in self.recipients.split(',') if e.strip()]
        if not emails:
            return
        self.env['mail.mail'].create({
            'subject': f'QA Report: {self.name}',
            'body_html': f'<p>Please find the scheduled QA report <strong>{self.name}</strong> attached.</p>',
            'email_to': ','.join(emails),
            'attachment_ids': [(6, 0, attachment.ids)],
        }).send()

    def action_download(self):
        self.ensure_one()
        if not self.attachment_id:
            raise UserError('Generate the report first.')
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{self.attachment_id.id}?download=true',
            'target': 'self',
        }

    @api.model
    def _cron_generate_due(self):
        due = self.search([
            ('active', '=', True), ('schedule', '!=', 'none'),
            '|', ('next_run', '=', False), ('next_run', '<=', fields.Datetime.now()),
        ])
        for report in due:
            try:
                report.action_generate()
            except Exception:
                _logger.exception('Scheduled QA report failed: %s', report.name)
        return True


class QaImportHistory(models.Model):
    _name = 'qa.import.history'
    _description = 'QA Import History'
    _order = 'create_date desc'

    name = fields.Char(required=True)
    project_id = fields.Many2one('qa.project', ondelete='cascade', index=True)
    company_id = fields.Many2one('res.company', required=True, index=True,
                                 default=lambda self: self.env.company)
    file_name = fields.Char()
    file_format = fields.Char()
    mode = fields.Selection([
        ('create', 'Create new'), ('update', 'Create or update'), ('skip', 'Skip duplicates'),
    ], default='create')
    total_rows = fields.Integer()
    created_count = fields.Integer()
    updated_count = fields.Integer()
    skipped_count = fields.Integer()
    error_count = fields.Integer()
    errors_json = fields.Text()
    state = fields.Selection([
        ('draft', 'Draft'), ('completed', 'Completed'), ('partial', 'Partially Completed'),
        ('failed', 'Failed'),
    ], default='draft')
    attachment_id = fields.Many2one('ir.attachment', string='Error Report')
    user_id = fields.Many2one('res.users', default=lambda self: self.env.user)
    duration = fields.Float()

    def action_download_errors(self):
        self.ensure_one()
        if not self.attachment_id:
            raise UserError('No error report is available.')
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{self.attachment_id.id}?download=true',
            'target': 'self',
        }


class QaScriptGeneration(models.Model):
    _name = 'qa.script.generation'
    _description = 'Generated Automation Script'
    _order = 'create_date desc'

    name = fields.Char(required=True, default='Generated Script')
    framework = fields.Selection([
        ('playwright', 'Playwright'), ('cypress', 'Cypress'), ('selenium', 'Selenium'),
        ('postman', 'Postman / Newman'), ('k6', 'k6'),
    ], default='playwright', required=True)
    language = fields.Selection([
        ('javascript', 'JavaScript'), ('typescript', 'TypeScript'), ('python', 'Python'),
        ('java', 'Java'), ('json', 'JSON'),
    ], default='javascript', required=True)
    project_id = fields.Many2one('qa.project', required=True, ondelete='cascade', index=True)
    environment_id = fields.Many2one('qa.environment', ondelete='set null')
    company_id = fields.Many2one(related='project_id.company_id', store=True, index=True)
    suite_ids = fields.Many2many('qa.test.suite', 'qa_script_suite_rel', 'script_id', 'suite_id')
    case_ids = fields.Many2many('qa.test.case', 'qa_script_case_rel', 'script_id', 'case_id')
    code = fields.Text(readonly=True)
    status = fields.Selection([
        ('draft', 'Draft'), ('generated', 'Generated'), ('error', 'Error'),
    ], default='draft', readonly=True)
    error_message = fields.Text(readonly=True)
    generated_at = fields.Datetime(readonly=True)
    created_by_id = fields.Many2one('res.users', default=lambda self: self.env.user)
    notes = fields.Text()

    def action_generate(self):
        for script in self:
            try:
                code = self.env['qa.script.generator'].generate(script)
                script.write({
                    'code': code,
                    'status': 'generated',
                    'generated_at': fields.Datetime.now(),
                    'error_message': False,
                })
            except Exception as exc:
                _logger.exception('Script generation failed')
                script.write({'status': 'error', 'error_message': str(exc)[:2000]})
                raise UserError(f'Unable to generate script: {exc}') from exc
        return True

    def action_download(self):
        self.ensure_one()
        if not self.code:
            raise UserError('Generate the script first.')
        extension = {
            'javascript': 'js', 'typescript': 'ts', 'python': 'py', 'java': 'java', 'json': 'json',
        }.get(self.language, 'txt')
        attachment = self.env['ir.attachment'].create({
            'name': f'{self.name.replace(" ", "_")}.{extension}',
            'datas': base64.b64encode(self.code.encode()),
            'mimetype': 'text/plain',
            'res_model': self._name,
            'res_id': self.id,
        })
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'self',
        }

    def action_download_zip(self):
        self.ensure_one()
        if not self.code:
            raise UserError('Generate the script first.')
        extension = {
            'javascript': 'js', 'typescript': 'ts', 'python': 'py', 'java': 'java', 'json': 'json',
        }.get(self.language, 'txt')
        content = self.env['qa.export.service'].zip_files([
            (f'{self.name.replace(" ", "_")}.{extension}', self.code.encode()),
        ])
        attachment = self.env['ir.attachment'].create({
            'name': f'{self.name.replace(" ", "_")}.zip',
            'datas': base64.b64encode(content),
            'mimetype': 'application/zip',
        })
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'self',
        }
