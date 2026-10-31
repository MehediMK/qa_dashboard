# -*- coding: utf-8 -*-
import base64
import csv
import io
import json
import logging
from datetime import datetime

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError

_logger = logging.getLogger(__name__)

FIELD_SYNONYMS = {
    'code': ('code', 'reference', 'ref', 'case_id', 'test_case_id', 'id'),
    'name': ('name', 'title', 'test_case', 'summary', 'testcase'),
    'description': ('description', 'details', 'notes'),
    'module': ('module', 'module_name', 'functional_module', 'feature'),
    'suite': ('suite', 'suite_name', 'test_suite'),
    'website': ('website', 'website_name', 'application'),
    'test_type': ('test_type', 'type', 'case_type'),
    'priority': ('priority', 'prio'),
    'severity': ('severity',),
    'preconditions': ('preconditions', 'precondition', 'pre_conditions'),
    'expected_result': ('expected_result', 'expected', 'expected_results'),
    'test_data': ('test_data', 'data', 'testdata'),
    'steps': ('steps', 'test_steps', 'step', 'procedure'),
    'tags': ('tags', 'tag', 'labels'),
    'automation_status': ('automation_status', 'automation', 'automated'),
    'automation_framework': ('automation_framework', 'framework'),
    'engineer': ('engineer', 'assigned_engineer', 'owner', 'assignee'),
}

PRIORITY_MAP = {
    'low': '0', '0': '0', 'medium': '1', '1': '1', 'high': '2', '2': '2',
    'critical': '3', '3': '3', 'urgent': '3',
}
TEST_TYPE_MAP = {
    'functional': 'functional', 'ui': 'ui', 'api': 'api', 'integration': 'integration',
    'regression': 'regression', 'smoke': 'smoke', 'sanity': 'sanity', 'security': 'security',
    'performance': 'performance', 'accessibility': 'accessibility',
    'compatibility': 'compatibility', 'exploratory': 'exploratory',
}
SEVERITY_MAP = {
    'minor': 'minor', 'major': 'major', 'critical': 'critical', 'blocker': 'blocker',
}
AUTOMATION_MAP = {
    'manual': 'manual', 'no': 'manual', 'ready': 'ready', 'automated': 'automated',
    'yes': 'automated', 'broken': 'broken',
}


class ImportTestCases(models.TransientModel):
    _name = 'qa.import.test.cases'
    _description = 'Import Test Cases'

    project_id = fields.Many2one('qa.project', required=True)
    module_id = fields.Many2one('qa.module', string='Default Module')
    suite_id = fields.Many2one('qa.test.suite', string='Default Suite')
    website_id = fields.Many2one('qa.website', string='Default Website')
    engineer_id = fields.Many2one('res.users', string='Default Engineer')
    mode = fields.Selection([
        ('create', 'Create new only'),
        ('update', 'Create or update by reference'),
        ('skip', 'Skip duplicates'),
    ], default='create', required=True)
    file = fields.Binary(string='File')
    file_name = fields.Char()
    paste_data = fields.Text(string='Paste spreadsheet data',
                             help='Paste CSV, TSV or JSON data directly.')
    file_format = fields.Selection([
        ('auto', 'Auto detect'), ('csv', 'CSV'), ('xlsx', 'XLSX'), ('json', 'JSON'),
    ], default='auto', required=True)
    mapping_json = fields.Text(string='Column mapping (JSON)',
                               help='Edit the automatic header mapping if needed.')
    parsed_rows = fields.Text(readonly=True)
    preview_html = fields.Html(readonly=True, sanitize=False)
    state = fields.Selection([
        ('upload', 'Upload'), ('parsed', 'Preview'), ('imported', 'Imported'),
    ], default='upload', readonly=True)
    total_rows = fields.Integer(readonly=True)
    valid_rows = fields.Integer(readonly=True)
    invalid_rows = fields.Integer(readonly=True)
    duplicate_rows = fields.Integer(readonly=True)
    import_history_id = fields.Many2one('qa.import.history', readonly=True)

    def _read_source(self):
        self.ensure_one()
        if self.paste_data:
            raw = self.paste_data.encode('utf-8')
            fmt = self.file_format
            if fmt == 'auto':
                stripped = self.paste_data.lstrip()
                if stripped.startswith(('[', '{')):
                    fmt = 'json'
                else:
                    fmt = 'paste'
            return raw, fmt
        if not self.file:
            raise UserError('Upload a file or paste spreadsheet data.')
        raw = base64.b64decode(self.file)
        fmt = self.file_format
        if fmt == 'auto':
            name = (self.file_name or '').lower()
            if name.endswith('.xlsx'):
                fmt = 'xlsx'
            elif name.endswith('.json'):
                fmt = 'json'
            else:
                fmt = 'csv'
        return raw, fmt

    def _parse(self, raw, fmt):
        if fmt == 'xlsx':
            try:
                from openpyxl import load_workbook
            except ImportError as exc:
                raise UserError('openpyxl is required to import XLSX files.') from exc
            workbook = load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
            sheet = workbook.active
            rows = list(sheet.iter_rows(values_only=True))
            if not rows:
                raise UserError('The workbook is empty.')
            headers = [str(cell or '').strip() for cell in rows[0]]
            records = []
            for row in rows[1:]:
                if not any(cell is not None and str(cell).strip() for cell in row):
                    continue
                records.append({headers[i]: (row[i] if i < len(row) else '') for i in range(len(headers))})
            return headers, records
        if fmt == 'json':
            try:
                payload = json.loads(raw.decode('utf-8-sig'))
            except ValueError as exc:
                raise UserError(f'Invalid JSON: {exc}') from exc
            if isinstance(payload, dict):
                payload = payload.get('cases') or payload.get('data') or [payload]
            if not isinstance(payload, list):
                raise UserError('JSON must contain a list of test cases or a "cases" list.')
            headers = []
            for record in payload:
                if isinstance(record, dict):
                    for key in record:
                        if key not in headers:
                            headers.append(key)
            return headers, [record for record in payload if isinstance(record, dict)]
        text = raw.decode('utf-8-sig')
        sample = text[:4096]
        delimiter = '\t' if sample.count('\t') > sample.count(',') else ','
        reader = csv.DictReader(io.StringIO(text), delimiter=delimiter)
        headers = reader.fieldnames or []
        return headers, [row for row in reader if any(str(v or '').strip() for v in row.values())]

    def _auto_mapping(self, headers):
        mapping = {}
        normalized = {str(h or '').strip().lower().replace(' ', '_'): h for h in headers}
        for target, synonyms in FIELD_SYNONYMS.items():
            for synonym in synonyms:
                if synonym in normalized:
                    mapping[target] = normalized[synonym]
                    break
        return mapping

    def action_parse(self):
        self.ensure_one()
        if not self.project_id:
            raise UserError('Select a target project.')
        raw, fmt = self._read_source()
        headers, records = self._parse(raw, fmt)
        if not headers or not records:
            raise UserError('No data rows were found.')
        mapping = self._auto_mapping(headers)
        if not mapping.get('name'):
            raise UserError('A "name" or "title" column is required. Edit the mapping JSON if needed.')
        self.mapping_json = json.dumps(mapping, indent=2)
        self.parsed_rows = json.dumps(records, default=str)
        self.state = 'parsed'
        self._refresh_preview(headers, records, mapping)
        return self._reopen()

    def _refresh_preview(self, headers, records, mapping):
        self.ensure_one()
        existing = set(self.env['qa.test.case'].search([
            ('project_id', '=', self.project_id.id),
            ('company_id', '=', self.project_id.company_id.id),
        ]).mapped('code'))
        valid = 0
        duplicates = 0
        rows_html = []
        for index, record in enumerate(records[:100], start=1):
            code = str(record.get(mapping.get('code', ''), '') or '').strip()
            name = str(record.get(mapping.get('name', ''), '') or '').strip()
            duplicate = bool(code and code in existing)
            is_valid = bool(name) and not (duplicate and self.mode == 'create')
            valid += 1 if is_valid else 0
            duplicates += 1 if duplicate else 0
            cells = ''.join(
                f'<td>{self._escape(str(record.get(h, "") or ""))}</td>' for h in headers
            )
            css = 'background:#fee2e2;' if not is_valid else ('background:#fef3c7;' if duplicate else '')
            rows_html.append(f'<tr style="{css}"><td>{index}</td>{cells}</tr>')
        header_html = ''.join(f'<th>{self._escape(h)}</th>' for h in headers)
        self.total_rows = len(records)
        self.valid_rows = valid
        self.invalid_rows = len(records) - valid
        self.duplicate_rows = duplicates
        self.preview_html = f"""
            <div style="font-family:Arial,sans-serif;">
              <p><strong>{len(records)}</strong> rows detected.
                 <strong>{valid}</strong> valid, <strong>{len(records) - valid}</strong> invalid,
                 <strong>{duplicates}</strong> duplicate references.</p>
              <div style="overflow:auto;max-height:420px;border:1px solid #e2e8f0;">
                <table style="width:100%;border-collapse:collapse;font-size:12px;">
                  <thead><tr style="background:#f1f5f9;position:sticky;top:0;">
                    <th>#</th>{header_html}
                  </tr></thead>
                  <tbody>{''.join(rows_html)}</tbody>
                </table>
              </div>
              <p style="color:#64748b;font-size:12px;">Showing the first 100 rows. All rows are validated on import.</p>
            </div>
        """

    @staticmethod
    def _escape(value):
        return (value.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                .replace('"', '&quot;'))

    def _reopen(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Import Test Cases',
            'res_model': self._name,
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'new',
        }

    def _resolve_priority(self, value):
        return PRIORITY_MAP.get(str(value or '').strip().lower(), '1')

    def _resolve_type(self, value):
        return TEST_TYPE_MAP.get(str(value or '').strip().lower(), 'functional')

    def _resolve_severity(self, value):
        return SEVERITY_MAP.get(str(value or '').strip().lower(), 'major')

    def _resolve_automation(self, value):
        return AUTOMATION_MAP.get(str(value or '').strip().lower(), 'manual')

    def _resolve_record(self, model, value, project, default):
        value = str(value or '').strip()
        if not value:
            return default
        record = self.env[model].search([
            ('project_id', '=', project.id),
            '|', ('name', '=', value), ('code', '=', value),
        ], limit=1)
        return record or default

    def _parse_steps(self, value):
        steps = []
        if not value:
            return steps
        if isinstance(value, list):
            return value
        for index, line in enumerate(str(value).splitlines(), start=1):
            line = line.strip()
            if not line:
                continue
            parts = [part.strip() for part in line.split('|')]
            action = parts[0]
            input_data = parts[1] if len(parts) > 1 else ''
            expected = parts[2] if len(parts) > 2 else ''
            selector = parts[3] if len(parts) > 3 else ''
            steps.append({
                'sequence': index * 10,
                'action': action,
                'input_data': input_data,
                'expected_result': expected,
                'selector': selector,
                'automation_action': 'custom',
                'timeout': 30,
            })
        return steps

    def _row_values(self, record, mapping):
        def value(key):
            column = mapping.get(key)
            return record.get(column, '') if column else ''

        raw_tags = value('tags')
        if isinstance(raw_tags, (list, tuple)):
            tags = [str(tag).strip() for tag in raw_tags if str(tag).strip()]
        else:
            tags = [tag.strip() for tag in str(raw_tags or '').split(',') if tag.strip()]

        return {
            'code': str(value('code') or '').strip(),
            'name': str(value('name') or '').strip(),
            'description': str(value('description') or ''),
            'module': value('module'),
            'suite': value('suite'),
            'website': value('website'),
            'test_type': value('test_type'),
            'priority': value('priority'),
            'severity': value('severity'),
            'preconditions': str(value('preconditions') or ''),
            'expected_result': str(value('expected_result') or ''),
            'test_data': str(value('test_data') or ''),
            'steps': self._parse_steps(value('steps')),
            'tags': tags,
            'automation_status': value('automation_status'),
            'automation_framework': value('automation_framework'),
            'engineer': value('engineer'),
        }

    def action_import(self):
        self.ensure_one()
        if not self.parsed_rows:
            raise UserError('Parse and preview the file first.')
        try:
            records = json.loads(self.parsed_rows)
            mapping = json.loads(self.mapping_json or '{}')
        except ValueError as exc:
            raise UserError('The preview data is invalid. Parse the file again.') from exc
        started = datetime.now()
        created = updated = skipped = errors = 0
        error_rows = []
        history = self.env['qa.import.history'].create({
            'name': f'Import {self.file_name or "pasted data"}',
            'project_id': self.project_id.id,
            'file_name': self.file_name or 'pasted data',
            'file_format': self.file_format,
            'mode': self.mode,
            'total_rows': len(records),
            'user_id': self.env.user.id,
            'company_id': self.project_id.company_id.id,
        })
        for index, record in enumerate(records, start=1):
            try:
                values = self._row_values(record, mapping)
                if not values['name']:
                    raise ValidationError('A test case name is required.')
                code = values['code'] or self._generate_code(values['name'])
                existing = self.env['qa.test.case'].search([
                    ('code', '=', code), ('company_id', '=', self.project_id.company_id.id),
                ], limit=1)
                if existing and self.mode == 'skip':
                    skipped += 1
                    continue
                module = self._resolve_record('qa.module', values['module'], self.project_id, self.module_id)
                suite = self._resolve_record('qa.test.suite', values['suite'], self.project_id, self.suite_id)
                website = self._resolve_record('qa.website', values['website'], self.project_id, self.website_id)
                engineer = self.engineer_id
                if values['engineer']:
                    user = self.env['res.users'].search([
                        '|', ('name', '=', str(values['engineer']).strip()),
                        ('login', '=', str(values['engineer']).strip()),
                    ], limit=1)
                    engineer = user or engineer
                case_vals = {
                    'code': code,
                    'name': values['name'],
                    'description': values['description'],
                    'project_id': self.project_id.id,
                    'module_id': module.id if module else False,
                    'suite_id': suite.id if suite else False,
                    'website_id': website.id if website else False,
                    'test_type': self._resolve_type(values['test_type']),
                    'priority': self._resolve_priority(values['priority']),
                    'severity': self._resolve_severity(values['severity']),
                    'preconditions': values['preconditions'],
                    'expected_result': values['expected_result'],
                    'test_data': values['test_data'],
                    'automation_status': self._resolve_automation(values['automation_status']),
                    'engineer_id': engineer.id if engineer else False,
                    'change_summary': 'Bulk import',
                }
                if existing and self.mode == 'update':
                    existing.write(case_vals)
                    existing.step_ids.unlink()
                    case = existing
                    updated += 1
                else:
                    case = self.env['qa.test.case'].create(case_vals)
                    created += 1
                for step in values['steps']:
                    self.env['qa.test.step'].create({
                        'case_id': case.id,
                        'sequence': step['sequence'],
                        'action': step['action'],
                        'input_data': step['input_data'],
                        'expected_result': step['expected_result'],
                        'selector': step['selector'],
                        'automation_action': step.get('automation_action', 'custom'),
                        'timeout': step.get('timeout', 30),
                    })
                if values['tags']:
                    tag_ids = []
                    for tag_name in values['tags']:
                        tag = self.env['qa.test.tag'].search([
                            ('name', '=', tag_name), ('project_id', '=', self.project_id.id),
                        ], limit=1)
                        if not tag:
                            tag = self.env['qa.test.tag'].create({
                                'name': tag_name, 'project_id': self.project_id.id,
                            })
                        tag_ids.append(tag.id)
                    case.tag_ids = [(6, 0, tag_ids)]
            except Exception as exc:
                errors += 1
                error_rows.append({'row': index, 'error': str(exc), 'data': record})
        history.write({
            'created_count': created,
            'updated_count': updated,
            'skipped_count': skipped,
            'error_count': errors,
            'state': 'completed' if not errors else ('partial' if created + updated else 'failed'),
            'errors_json': json.dumps(error_rows, indent=2, default=str) if error_rows else False,
            'duration': (datetime.now() - started).total_seconds(),
        })
        if error_rows:
            error_content = self._error_csv(error_rows)
            attachment = self.env['ir.attachment'].create({
                'name': f'import_errors_{datetime.now().strftime("%Y%m%d%H%M%S")}.csv',
                'datas': base64.b64encode(error_content),
                'mimetype': 'text/csv',
                'res_model': 'qa.import.history',
                'res_id': history.id,
            })
            history.attachment_id = attachment.id
        self.write({'state': 'imported', 'import_history_id': history.id})
        self.env['qa.audit.log'].sudo().create({
            'user_id': self.env.user.id,
            'model_name': 'qa.test.case',
            'res_id': 0,
            'res_name': history.name,
            'operation': 'import',
            'new_values': json.dumps({'created': created, 'updated': updated,
                                      'skipped': skipped, 'errors': errors}),
            'context_note': f'Imported from {self.file_name or "pasted data"}',
            'company_id': self.project_id.company_id.id,
        })
        return {
            'type': 'ir.actions.act_window',
            'name': 'Import Result',
            'res_model': 'qa.import.history',
            'res_id': history.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def _generate_code(self, name):
        base = ''.join(ch for ch in name.upper() if ch.isalnum())[:12] or 'CASE'
        counter = 1
        code = f'{base}-{counter:03d}'
        while self.env['qa.test.case'].search_count([('code', '=', code)]):
            counter += 1
            code = f'{base}-{counter:03d}'
        return code

    def _error_csv(self, error_rows):
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(['row', 'error', 'data'])
        for row in error_rows:
            writer.writerow([row['row'], row['error'], json.dumps(row['data'], default=str)])
        return output.getvalue().encode('utf-8-sig')

    def action_download_template(self):
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(['code', 'name', 'description', 'module', 'suite', 'test_type',
                         'priority', 'severity', 'preconditions', 'expected_result',
                         'test_data', 'steps', 'tags', 'automation_status', 'automation_framework'])
        writer.writerow([
            'TC-001', 'Login with valid credentials', 'Verify a user can sign in.',
            'Authentication', 'Authentication Suite', 'functional', 'high', 'major',
            'A valid user account exists.', 'User lands on the dashboard.',
            'user@example.com / secret', 'Open the login page | | Login form is visible\n'
            'Enter valid credentials | user@example.com | Password field accepts input\n'
            'Click Sign in | | Dashboard is displayed', 'smoke,login', 'manual', 'none',
        ])
        content = output.getvalue().encode('utf-8-sig')
        attachment = self.env['ir.attachment'].create({
            'name': 'qa_test_case_import_template.csv',
            'datas': base64.b64encode(content),
            'mimetype': 'text/csv',
        })
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'self',
        }
