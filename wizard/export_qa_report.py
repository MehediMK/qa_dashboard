# -*- coding: utf-8 -*-
import base64
import json
from datetime import date, datetime, time

from odoo import fields, models
from odoo.exceptions import UserError

EXPORT_LEVELS = {
    'global': ('qa.test.case', 'Test Cases'),
    'project': ('qa.test.case', 'Project Test Cases'),
    'website': ('qa.test.case', 'Website Test Cases'),
    'module': ('qa.test.case', 'Module Test Cases'),
    'suite': ('qa.test.case', 'Suite Test Cases'),
    'test_case': ('qa.test.case', 'Test Case'),
    'run': ('qa.test.result', 'Execution Results'),
    'bug': ('qa.bug', 'Bugs'),
    'review': ('qa.review', 'Reviews'),
}

MODEL_FIELDS = {
    'qa.test.case': [
        'code', 'name', 'project_id', 'module_id', 'suite_id', 'website_id', 'test_type',
        'priority', 'severity', 'state', 'automation_status', 'automation_framework',
        'version', 'engineer_id', 'estimated_duration', 'create_date', 'write_date',
    ],
    'qa.test.result': [
        'run_id', 'case_id', 'case_version_id', 'status', 'duration', 'executed_by_id',
        'actual_result', 'comments', 'is_override', 'original_status', 'finished_at',
    ],
    'qa.bug': [
        'reference', 'name', 'project_id', 'website_id', 'environment_id', 'module_id',
        'severity', 'priority', 'status', 'developer_id', 'reporter_id', 'jira_id',
        'reproduction_steps', 'expected_result', 'actual_result', 'resolution',
        'create_date', 'resolved_date',
    ],
    'qa.review': [
        'name', 'run_id', 'project_id', 'reviewer_id', 'requested_by_id', 'state',
        'original_pass_rate', 'decision_note', 'reviewed_at', 'create_date',
    ],
    'qa.requirement': [
        'code', 'name', 'project_id', 'module_id', 'priority', 'state', 'coverage_state',
        'coverage_percentage', 'case_count', 'defect_count',
    ],
}


class ExportQaReport(models.TransientModel):
    _name = 'qa.export.report'
    _description = 'Export QA Data'

    export_level = fields.Selection([
        ('global', 'Global backup'),
        ('project', 'Project'),
        ('website', 'Website'),
        ('module', 'Module'),
        ('suite', 'Suite'),
        ('test_case', 'Test case'),
        ('run', 'Execution run'),
        ('bug', 'Bug'),
        ('review', 'Review history'),
    ], default='project', required=True)
    project_id = fields.Many2one('qa.project')
    website_id = fields.Many2one('qa.website')
    module_id = fields.Many2one('qa.module')
    suite_id = fields.Many2one('qa.test.suite')
    test_case_id = fields.Many2one('qa.test.case')
    run_id = fields.Many2one('qa.test.run')
    bug_id = fields.Many2one('qa.bug')
    review_id = fields.Many2one('qa.review')
    export_format = fields.Selection([
        ('csv', 'CSV'), ('xlsx', 'XLSX'), ('json', 'JSON'), ('pdf', 'PDF'), ('zip', 'ZIP backup'),
    ], default='xlsx', required=True)
    date_from = fields.Date(default=lambda self: date.today().replace(day=1))
    date_to = fields.Date(default=fields.Date.context_today)
    include_archived = fields.Boolean()
    filename = fields.Char(default='qa_export')
    exported_count = fields.Integer(readonly=True)
    attachment_id = fields.Many2one('ir.attachment', readonly=True)
    error_message = fields.Text(readonly=True)

    def _domain(self, model):
        self.ensure_one()
        domain = [('company_id', 'in', self.env.companies.ids)]
        if not self.include_archived and 'active' in self.env[model]._fields:
            domain.append(('active', '=', True))
        if model == 'qa.test.case':
            if self.project_id:
                domain.append(('project_id', '=', self.project_id.id))
            if self.website_id:
                domain.append(('website_id', '=', self.website_id.id))
            if self.module_id:
                domain.append(('module_id', '=', self.module_id.id))
            if self.suite_id:
                domain.append(('suite_id', '=', self.suite_id.id))
            if self.test_case_id:
                domain.append(('id', '=', self.test_case_id.id))
        elif model == 'qa.test.result':
            if self.run_id:
                domain.append(('run_id', '=', self.run_id.id))
            elif self.project_id:
                domain.append(('project_id', '=', self.project_id.id))
        elif model == 'qa.bug':
            if self.bug_id:
                domain.append(('id', '=', self.bug_id.id))
            elif self.project_id:
                domain.append(('project_id', '=', self.project_id.id))
        elif model == 'qa.review':
            if self.review_id:
                domain.append(('id', '=', self.review_id.id))
            elif self.project_id:
                domain.append(('project_id', '=', self.project_id.id))
        if self.date_from:
            domain.append(('create_date', '>=', datetime.combine(self.date_from, time.min)))
        if self.date_to:
            domain.append(('create_date', '<=', datetime.combine(self.date_to, time.max)))
        return domain

    def action_export(self):
        self.ensure_one()
        service = self.env['qa.export.service']
        if self.export_level == 'global':
            return self._export_global(service)
        model, label = EXPORT_LEVELS[self.export_level]
        fields_list = MODEL_FIELDS[model]
        domain = self._domain(model)
        count = self.env[model].search_count(domain)
        self.exported_count = count
        if self.export_format == 'zip':
            files = [
                (f'{self.filename}.{fmt}',
                 service.export_records(model, domain, fields_list, fmt,
                                        f'{self.filename} - {label}'))
                for fmt in ('csv', 'xlsx', 'json', 'pdf')
            ]
            files.append(('metadata.json', json.dumps({
                'model': model,
                'export_level': self.export_level,
                'record_count': count,
                'generated_at': str(fields.Datetime.now()),
                'files': [name for name, _ in files],
            }, indent=2).encode()))
            content = service.zip_files(files)
            extension = 'zip'
            mimetype = 'application/zip'
        else:
            content = service.export_records(model, domain, fields_list, self.export_format,
                                             f'{self.filename} - {label}')
            extension = self.export_format
            mimetype = {
                'csv': 'text/csv',
                'xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                'json': 'application/json', 'pdf': 'application/pdf',
            }[extension]
        attachment = self.env['ir.attachment'].create({
            'name': f'{self.filename}.{extension}',
            'datas': base64.b64encode(content),
            'mimetype': mimetype,
            'res_model': self._name,
            'res_id': self.id,
        })
        self.attachment_id = attachment.id
        self.env['qa.audit.log'].sudo().create({
            'user_id': self.env.uid,
            'model_name': model,
            'res_id': 0,
            'res_name': self.filename,
            'operation': 'export',
            'new_values': json.dumps({'format': self.export_format, 'records': count}),
            'context_note': f'Export level: {self.export_level}',
            'company_id': self.env.company.id,
        })
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'self',
        }

    def _export_global(self, service):
        self.ensure_one()
        domain = [('company_id', 'in', self.env.companies.ids)]
        if self.project_id:
            domain.append(('project_id', '=', self.project_id.id))
        if self.date_from:
            domain.append(('create_date', '>=', datetime.combine(self.date_from, time.min)))
        if self.date_to:
            domain.append(('create_date', '<=', datetime.combine(self.date_to, time.max)))
        files = []
        total = 0
        for model in ('qa.test.case', 'qa.test.result', 'qa.bug', 'qa.review', 'qa.requirement'):
            model_domain = list(domain)
            count = self.env[model].search_count(model_domain)
            total += count
            files.append((
                f'{model.replace(".", "_")}.csv',
                service.export_records(model, model_domain, MODEL_FIELDS[model], 'csv',
                                       f'{self.filename} - {model}'),
            ))
        metadata = {
            'generated_at': str(fields.Datetime.now()),
            'company': self.env.company.name,
            'project': self.project_id.name if self.project_id else 'All projects',
            'date_from': str(self.date_from or ''),
            'date_to': str(self.date_to or ''),
            'record_count': total,
            'files': [name for name, _ in files],
        }
        files.append(('metadata.json', json.dumps(metadata, indent=2).encode()))
        content = service.zip_files(files)
        self.exported_count = total
        attachment = self.env['ir.attachment'].create({
            'name': f'{self.filename}.zip',
            'datas': base64.b64encode(content),
            'mimetype': 'application/zip',
            'res_model': self._name,
            'res_id': self.id,
        })
        self.attachment_id = attachment.id
        self.env['qa.audit.log'].sudo().create({
            'user_id': self.env.uid,
            'model_name': 'qa.export.report',
            'res_id': self.id,
            'res_name': self.filename,
            'operation': 'export',
            'new_values': json.dumps({'format': 'zip', 'records': total}),
            'context_note': 'Global QA backup export',
            'company_id': self.env.company.id,
        })
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'self',
        }
