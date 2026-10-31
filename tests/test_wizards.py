# -*- coding: utf-8 -*-
import base64
import csv
import io
import json
import zipfile
from datetime import date, timedelta

from odoo.exceptions import UserError
from odoo.tests.common import tagged

from .common import QaCommonCase


def _csv(rows):
    output = io.StringIO()
    writer = csv.writer(output)
    for row in rows:
        writer.writerow(row)
    return output.getvalue()


@tagged('post_install', '-at_install')
class TestImportWizard(QaCommonCase):

    HEADERS = ['code', 'name', 'module', 'suite', 'test_type', 'priority',
               'severity', 'steps', 'tags', 'automation_status']

    def _wizard(self, paste_data=None, **vals):
        values = {
            'project_id': self.project.id,
            'file_format': 'auto',
        }
        if paste_data is not None:
            values['paste_data'] = paste_data
        values.update(vals)
        return self.env['qa.import.test.cases'].create(values)

    def _csv_payload(self, code='TC-IMP-001', name='Imported checkout case'):
        return _csv([
            self.HEADERS,
            [code, name, 'Checkout', 'Checkout Regression', 'functional', 'high',
             'major', 'Open the cart | | The cart is visible\nClick checkout | | '
             'Checkout starts', 'smoke,regression', 'automated'],
        ])

    def test_csv_import_creates_case_steps_and_tags(self):
        wizard = self._wizard(self._csv_payload())
        wizard.action_parse()
        self.assertEqual(wizard.state, 'parsed')
        self.assertEqual(wizard.total_rows, 1)
        self.assertEqual(wizard.valid_rows, 1)
        self.assertIn('name', json.loads(wizard.mapping_json))
        action = wizard.action_import()
        history = self.env['qa.import.history'].browse(action['res_id'])
        self.assertEqual(history.created_count, 1)
        self.assertEqual(history.error_count, 0)
        self.assertEqual(history.state, 'completed')
        case = self.env['qa.test.case'].search([('code', '=', 'TC-IMP-001')])
        self.assertEqual(len(case), 1)
        self.assertEqual(case.name, 'Imported checkout case')
        self.assertEqual(case.module_id, self.module)
        self.assertEqual(case.suite_id, self.suite)
        self.assertEqual(case.priority, '2')
        self.assertEqual(case.severity, 'major')
        self.assertEqual(case.automation_status, 'automated')
        self.assertEqual(len(case.step_ids), 2)
        self.assertEqual(sorted(case.tag_ids.mapped('name')), ['regression', 'smoke'])
        self.assertEqual(case.version, 1)
        self.assertEqual(len(case.current_version_id.steps_json), 2)

    def test_update_mode_updates_existing_case(self):
        first = self._wizard(self._csv_payload('TC-IMP-002', 'Original name'))
        first.action_parse()
        first.action_import()
        second = self._wizard(
            self._csv_payload('TC-IMP-002', 'Updated name'), mode='update')
        second.action_parse()
        action = second.action_import()
        history = self.env['qa.import.history'].browse(action['res_id'])
        self.assertEqual(history.updated_count, 1)
        self.assertEqual(history.created_count, 0)
        case = self.env['qa.test.case'].search([('code', '=', 'TC-IMP-002')])
        self.assertEqual(case.name, 'Updated name')
        self.assertEqual(len(case.step_ids), 2)

    def test_skip_mode_skips_duplicates(self):
        first = self._wizard(self._csv_payload('TC-IMP-003', 'Original'))
        first.action_parse()
        first.action_import()
        second = self._wizard(
            self._csv_payload('TC-IMP-003', 'Ignored'), mode='skip')
        second.action_parse()
        action = second.action_import()
        history = self.env['qa.import.history'].browse(action['res_id'])
        self.assertEqual(history.skipped_count, 1)
        self.assertEqual(history.created_count, 0)
        case = self.env['qa.test.case'].search([('code', '=', 'TC-IMP-003')])
        self.assertEqual(case.name, 'Original')

    def test_invalid_rows_produce_error_report(self):
        payload = _csv([
            self.HEADERS,
            ['TC-IMP-004', '', 'Checkout', '', 'functional', 'low', 'minor',
             '', '', 'manual'],
        ])
        wizard = self._wizard(payload)
        wizard.action_parse()
        self.assertEqual(wizard.invalid_rows, 1)
        action = wizard.action_import()
        history = self.env['qa.import.history'].browse(action['res_id'])
        self.assertEqual(history.error_count, 1)
        self.assertEqual(history.state, 'failed')
        self.assertTrue(history.attachment_id)
        errors = base64.b64decode(history.attachment_id.datas).decode('utf-8-sig')
        self.assertIn('name is required', errors)

    def test_xlsx_import(self):
        from openpyxl import Workbook

        workbook = Workbook()
        sheet = workbook.active
        sheet.append(self.HEADERS)
        sheet.append(['TC-IMP-005', 'XLSX imported case', 'Checkout', 'Checkout Regression',
                      'regression', 'medium', 'major', 'Open page | | Page visible',
                      'xlsx', 'manual'])
        buffer = io.BytesIO()
        workbook.save(buffer)
        wizard = self._wizard(file=base64.b64encode(buffer.getvalue()), file_name='cases.xlsx')
        wizard.action_parse()
        self.assertEqual(wizard.total_rows, 1)
        action = wizard.action_import()
        history = self.env['qa.import.history'].browse(action['res_id'])
        self.assertEqual(history.created_count, 1)
        case = self.env['qa.test.case'].search([('code', '=', 'TC-IMP-005')])
        self.assertTrue(case)
        self.assertEqual(len(case.step_ids), 1)

    def test_json_paste_import(self):
        payload = json.dumps([{
            'code': 'TC-IMP-006',
            'name': 'JSON imported case',
            'module': 'Checkout',
            'suite': 'Checkout Regression',
            'test_type': 'api',
            'priority': 'critical',
            'severity': 'blocker',
            'steps': [{
                'sequence': 10,
                'action': 'Call the checkout endpoint',
                'input_data': '{"cart": []}',
                'expected_result': 'HTTP 400',
                'selector': '',
                'automation_action': 'custom',
                'timeout': 30,
            }],
            'tags': ['api'],
        }])
        wizard = self._wizard(payload)
        wizard.action_parse()
        self.assertEqual(wizard.total_rows, 1)
        action = wizard.action_import()
        history = self.env['qa.import.history'].browse(action['res_id'])
        self.assertEqual(history.created_count, 1)
        case = self.env['qa.test.case'].search([('code', '=', 'TC-IMP-006')])
        self.assertEqual(case.priority, '3')
        self.assertEqual(case.severity, 'blocker')
        self.assertEqual(len(case.step_ids), 1)

    def test_parse_requires_name_column(self):
        payload = _csv([['code', 'description'], ['TC-IMP-007', 'No name']])
        wizard = self._wizard(payload)
        with self.assertRaises(UserError):
            wizard.action_parse()

    def test_import_requires_preview(self):
        wizard = self._wizard(self._csv_payload())
        with self.assertRaises(UserError):
            wizard.action_import()

    def test_template_download(self):
        wizard = self._wizard()
        action = wizard.action_download_template()
        self.assertEqual(action['type'], 'ir.actions.act_url')
        attachment_id = int(action['url'].split('/web/content/')[1].split('?')[0])
        attachment = self.env['ir.attachment'].browse(attachment_id)
        content = base64.b64decode(attachment.datas).decode('utf-8-sig')
        self.assertIn('code,name', content)


@tagged('post_install', '-at_install')
class TestExportWizard(QaCommonCase):

    def _wizard(self, **vals):
        values = {
            'export_level': 'project',
            'project_id': self.project.id,
            'export_format': 'csv',
            'date_from': date.today() - timedelta(days=30),
            'date_to': date.today(),
            'filename': 'qa_test_export',
        }
        values.update(vals)
        return self.env['qa.export.report'].create(values)

    def test_project_csv_export(self):
        wizard = self._wizard()
        action = wizard.action_export()
        self.assertEqual(action['type'], 'ir.actions.act_url')
        self.assertGreaterEqual(wizard.exported_count, 2)
        self.assertTrue(wizard.attachment_id)
        content = base64.b64decode(wizard.attachment_id.datas)
        self.assertIn(b'TC-QA-001', content)
        audit = self.env['qa.audit.log'].search([
            ('operation', '=', 'export'), ('res_name', '=', 'qa_test_export'),
        ], limit=1)
        self.assertTrue(audit)

    def test_project_xlsx_json_and_pdf_export(self):
        for fmt, magic in (('xlsx', b'PK'), ('json', b'{'), ('pdf', b'%PDF')):
            wizard = self._wizard(export_format=fmt, filename=f'qa_export_{fmt}')
            wizard.action_export()
            content = base64.b64decode(wizard.attachment_id.datas)
            self.assertTrue(content.startswith(magic), fmt)

    def test_project_zip_export(self):
        wizard = self._wizard(export_format='zip', filename='qa_zip_export')
        wizard.action_export()
        self.assertEqual(wizard.attachment_id.mimetype, 'application/zip')
        with zipfile.ZipFile(io.BytesIO(base64.b64decode(wizard.attachment_id.datas))) as archive:
            names = archive.namelist()
            self.assertIn('metadata.json', names)
            self.assertIn('qa_zip_export.csv', names)
            self.assertIn('qa_zip_export.xlsx', names)
            self.assertIn('qa_zip_export.json', names)
            self.assertIn('qa_zip_export.pdf', names)
            metadata = json.loads(archive.read('metadata.json'))
            self.assertEqual(metadata['export_level'], 'project')
            self.assertGreaterEqual(metadata['record_count'], 2)

    def test_global_backup_export(self):
        wizard = self._wizard(export_level='global', export_format='zip',
                              filename='qa_global_backup')
        wizard.action_export()
        self.assertTrue(wizard.attachment_id)
        with zipfile.ZipFile(io.BytesIO(base64.b64decode(wizard.attachment_id.datas))) as archive:
            names = archive.namelist()
            self.assertIn('metadata.json', names)
            self.assertIn('qa_test_case.csv', names)
            self.assertIn('qa_test_result.csv', names)
            self.assertIn('qa_bug.csv', names)
            self.assertIn('qa_review.csv', names)
            self.assertIn('qa_requirement.csv', names)

    def test_run_level_export(self):
        run = self._create_run([self.case])
        run.action_start()
        run.result_ids.action_pass()
        run.action_complete()
        wizard = self._wizard(export_level='run', run_id=run.id,
                              export_format='json', filename='run_export')
        wizard.action_export()
        self.assertEqual(wizard.exported_count, 1)
        payload = json.loads(base64.b64decode(wizard.attachment_id.datas))
        self.assertEqual(payload['filters']['records'], 1)


@tagged('post_install', '-at_install')
class TestBulkOperation(QaCommonCase):

    def test_set_priority_and_archive(self):
        wizard = self.env['qa.bulk.operation'].with_context(
            active_ids=[self.case.id, self.case2.id]).create({
                'model_name': 'qa.test.case',
                'operation': 'set_priority',
                'priority': '3',
            })
        action = wizard.action_apply()
        self.assertEqual(action['type'], 'ir.actions.client')
        self.assertEqual(wizard.affected_count, 2)
        self.assertEqual(self.case.priority, '3')
        self.assertEqual(self.case2.priority, '3')

        archive = self.env['qa.bulk.operation'].with_context(
            active_ids=[self.case2.id]).create({
                'model_name': 'qa.test.case',
                'operation': 'archive',
            })
        archive.action_apply()
        self.assertFalse(self.case2.active)

    def test_assign_engineer_and_developer(self):
        wizard = self.env['qa.bulk.operation'].with_context(
            active_ids=[self.case.id]).create({
                'model_name': 'qa.test.case',
                'operation': 'assign_engineer',
                'engineer_id': self.lead_user.id,
            })
        wizard.action_apply()
        self.assertEqual(self.case.engineer_id, self.lead_user)

        bug = self.env['qa.bug'].create({
            'name': 'Bulk bug', 'project_id': self.project.id})
        bug_wizard = self.env['qa.bulk.operation'].with_context(
            active_ids=[bug.id]).create({
                'model_name': 'qa.bug',
                'operation': 'assign_developer',
                'developer_id': self.engineer_user.id,
            })
        bug_wizard.action_apply()
        self.assertEqual(bug.developer_id, self.engineer_user)

    def test_requires_records(self):
        wizard = self.env['qa.bulk.operation'].create({
            'model_name': 'qa.test.case',
            'operation': 'archive',
        })
        with self.assertRaises(UserError):
            wizard.action_apply()
