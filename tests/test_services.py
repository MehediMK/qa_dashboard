# -*- coding: utf-8 -*-
import base64
import hashlib
import io
import json
import zipfile
from datetime import timedelta
from unittest.mock import patch

from odoo import fields
from odoo.exceptions import UserError
from odoo.tests.common import tagged

from ..services.dashboard_service import get_dashboard_data
from ..services.execution_service import (
    claim_job,
    process_result_callback,
    store_artifact,
)
from ..services.export_service import QaExportService
from ..services.url_guard import UnsafeUrlError, validate_public_url
from .common import QaCommonCase


@tagged('post_install', '-at_install')
class TestDashboardService(QaCommonCase):

    def test_dashboard_uses_real_records(self):
        run = self._create_run([self.case, self.case2])
        run.action_start()
        run.result_ids.filtered(lambda r: r.case_id == self.case).action_pass()
        run.result_ids.filtered(lambda r: r.case_id == self.case2).action_fail()
        run.action_complete()

        data = get_dashboard_data(self.env, {'project_id': self.project.id})
        self.assertEqual(data['kpis']['projects'], 1)
        self.assertEqual(data['kpis']['test_cases'], 2)
        self.assertEqual(data['kpis']['executions'], 1)
        self.assertEqual(data['kpis']['pass_rate'], 50.0)
        self.assertEqual(data['kpis']['failure_rate'], 50.0)
        self.assertEqual(data['kpis']['active_regressions'], 1)
        self.assertEqual(len(data['project_comparison']), 1)
        self.assertEqual(data['project_comparison'][0]['name'], self.project.name)
        self.assertEqual(data['module_coverage'][0]['name'], self.module.name)
        self.assertEqual(data['module_coverage'][0]['total'], 2)
        self.assertEqual(data['module_coverage'][0]['automated'], 1)
        self.assertEqual(len(data['recent_runs']), 1)
        self.assertEqual(data['recent_runs'][0]['reference'], run.reference)
        self.assertIn({'id': self.project.id, 'name': self.project.name},
                      data['filters']['projects'])
        self.assertTrue(data['trend'])

    def test_dashboard_empty_filters_are_safe(self):
        data = get_dashboard_data(self.env, {})
        self.assertIn('kpis', data)
        self.assertIn('trend', data)
        self.assertIn('generated_at', data)


@tagged('post_install', '-at_install')
class TestExportService(QaCommonCase):

    def _report(self, report_type='executive', export_format='json', **vals):
        values = {
            'name': f'QA {report_type} report',
            'report_type': report_type,
            'project_id': self.project.id,
            'company_id': self.company.id,
            'date_from': fields.Date.today() - timedelta(days=30),
            'date_to': fields.Date.today(),
            'export_format': export_format,
        }
        values.update(vals)
        return self.env['qa.report'].create(values)

    def test_all_report_types_generate(self):
        run = self._create_run([self.case, self.case2])
        run.action_start()
        run.result_ids.filtered(lambda r: r.case_id == self.case).action_pass()
        run.result_ids.filtered(lambda r: r.case_id == self.case2).action_fail()
        run.action_complete()
        self.env['qa.review'].create({
            'run_id': run.id,
            'reviewer_id': self.lead_user.id,
        })
        for report_type in (
            'executive', 'project', 'execution', 'coverage', 'defect',
            'regression', 'review', 'automation', 'team', 'traceability',
        ):
            report = self._report(report_type)
            report.action_generate()
            self.assertEqual(report.state, 'generated', report_type)
            self.assertTrue(report.attachment_id, report_type)
            self.assertGreaterEqual(report.row_count, 0)
            payload = json.loads(base64.b64decode(report.attachment_id.datas))
            self.assertEqual(payload['report_type'], report_type)

    def test_all_export_formats(self):
        for fmt, magic in (
            ('csv', b'\xef\xbb\xbf'),
            ('xlsx', b'PK'),
            ('json', b'{'),
            ('pdf', b'%PDF'),
        ):
            report = self._report('executive', fmt)
            report.action_generate()
            content = base64.b64decode(report.attachment_id.datas)
            self.assertTrue(content.startswith(magic), fmt)
            self.assertEqual(report.state, 'generated')
            self.assertTrue(report.last_generated)

    def test_report_download_action(self):
        report = self._report('executive', 'csv')
        with self.assertRaises(UserError):
            report.action_download()
        report.action_generate()
        action = report.action_download()
        self.assertEqual(action['type'], 'ir.actions.act_url')
        self.assertIn(f'/web/content/{report.attachment_id.id}', action['url'])

    def test_export_records_and_zip(self):
        service = QaExportService(self.env)
        content = service.export_records(
            'qa.test.case', [('project_id', '=', self.project.id)],
            ['code', 'name'], 'csv', 'cases')
        self.assertIn(b'TC-QA-001', content)
        archive = service.zip_files([
            ('a.txt', b'alpha'),
            ('b.txt', b'beta'),
        ])
        with zipfile.ZipFile(io.BytesIO(archive)) as zipped:
            self.assertEqual(zipped.read('a.txt'), b'alpha')
            self.assertEqual(zipped.read('b.txt'), b'beta')

    def test_scheduled_report_cron_generates_due_reports(self):
        report = self._report('executive', 'json', schedule='daily',
                              next_run=fields.Datetime.now() - timedelta(hours=1))
        self.env['qa.report']._cron_generate_due()
        report.invalidate_recordset()
        self.assertEqual(report.state, 'generated')
        self.assertTrue(report.next_run)


@tagged('post_install', '-at_install')
class TestScriptGenerator(QaCommonCase):

    def _script(self, framework, language='javascript'):
        return self.env['qa.script.generation'].create({
            'name': f'{framework} script',
            'framework': framework,
            'language': language,
            'project_id': self.project.id,
            'environment_id': self.environment.id,
            'case_ids': [(6, 0, [self.case.id])],
        })

    def test_playwright_generation_contains_real_actions(self):
        script = self._script('playwright')
        script.action_generate()
        self.assertEqual(script.status, 'generated')
        self.assertIn("require('@playwright/test')", script.code)
        self.assertIn('page.goto', script.code)
        self.assertIn("page.locator(\"#email\").fill", script.code)
        self.assertIn("page.locator(\"#submit\").click", script.code)
        self.assertIn('toContainText', script.code)
        self.assertIn('staging.qa.example.com', script.code)

    def test_typescript_playwright_generation(self):
        script = self._script('playwright', 'typescript')
        script.action_generate()
        self.assertIn("import { test, expect }", script.code)

    def test_cypress_generation(self):
        script = self._script('cypress')
        script.action_generate()
        self.assertIn('cy.visit', script.code)
        self.assertIn("cy.get(\"#email\").clear().type", script.code)

    def test_selenium_generators(self):
        python_script = self._script('selenium', 'python')
        python_script.action_generate()
        self.assertIn('webdriver.Chrome', python_script.code)
        self.assertIn('By.CSS_SELECTOR', python_script.code)

        java_script = self._script('selenium', 'java')
        java_script.action_generate()
        self.assertIn('public class QaGeneratedTest', java_script.code)

        js_script = self._script('selenium', 'javascript')
        js_script.action_generate()
        self.assertIn("require('selenium-webdriver')", js_script.code)

    def test_postman_collection_is_valid_json(self):
        script = self._script('postman', 'json')
        script.action_generate()
        collection = json.loads(script.code)
        self.assertEqual(
            collection['info']['schema'],
            'https://schema.getpostman.com/json/collection/v2.1.0/collection.json')
        self.assertEqual(collection['variable'][0]['key'], 'baseUrl')
        self.assertEqual(collection['item'][0]['name'], f'{self.case.code} - {self.case.name}')

    def test_k6_generation(self):
        script = self._script('k6')
        script.action_generate()
        self.assertIn("import http from 'k6/http'", script.code)
        self.assertIn('http_req_failed', script.code)

    def test_custom_steps_are_marked_as_todo(self):
        script = self.env['qa.script.generation'].create({
            'name': 'Custom step script',
            'framework': 'playwright',
            'language': 'javascript',
            'project_id': self.project.id,
            'case_ids': [(6, 0, [self.case2.id])],
        })
        script.action_generate()
        self.assertIn('TODO: translate this manual step', script.code)

    def test_download_and_zip(self):
        script = self._script('playwright')
        with self.assertRaises(UserError):
            script.action_download()
        script.action_generate()
        download = script.action_download()
        self.assertEqual(download['type'], 'ir.actions.act_url')
        self.assertTrue(download['url'])
        zipped = script.action_download_zip()
        attachment_id = int(zipped['url'].split('/web/content/')[1].split('?')[0])
        attachment = self.env['ir.attachment'].browse(attachment_id)
        with zipfile.ZipFile(io.BytesIO(base64.b64decode(attachment.datas))) as archive:
            self.assertEqual(len(archive.namelist()), 1)
            self.assertIn('playwright script'.replace(' ', '_'), archive.namelist()[0])

    def test_generation_requires_cases(self):
        script = self.env['qa.script.generation'].create({
            'name': 'Empty script',
            'framework': 'playwright',
            'project_id': self.project.id,
        })
        with self.assertRaises(UserError):
            script.action_generate()
        # The raised error rolls the status write back; the user receives
        # the exception, which is the actual feedback in the UI.
        self.assertEqual(script.status, 'draft')


@tagged('post_install', '-at_install')
class TestUrlGuard(QaCommonCase):

    def test_blocked_urls(self):
        for url in (
            'http://127.0.0.1', 'http://localhost', 'http://169.254.169.254',
            'http://[::1]/', 'ftp://example.com', 'file:///etc/passwd',
            'http://user:pass@example.com', 'not-a-url',
        ):
            with self.assertRaises(UnsafeUrlError, msg=url):
                validate_public_url(url)

    def test_public_ip_is_allowed(self):
        infos = [(2, 1, 6, '', ('93.184.216.34', 80))]
        with patch('odoo.addons.qa_dashboard.services.url_guard.socket.getaddrinfo',
                   return_value=infos):
            self.assertEqual(validate_public_url('http://example.com'),
                             'http://example.com')

    def test_private_ip_is_blocked(self):
        infos = [(2, 1, 6, '', ('10.0.0.5', 80))]
        with patch('odoo.addons.qa_dashboard.services.url_guard.socket.getaddrinfo',
                   return_value=infos):
            with self.assertRaises(UnsafeUrlError):
                validate_public_url('http://internal.example.com')

    def test_allow_private_skips_resolution(self):
        self.assertEqual(validate_public_url('http://127.0.0.1:8069', allow_private=True),
                         'http://127.0.0.1:8069')

    def test_unresolvable_host(self):
        import socket
        with patch('odoo.addons.qa_dashboard.services.url_guard.socket.getaddrinfo',
                   side_effect=socket.gaierror('not found')):
            with self.assertRaises(UnsafeUrlError):
                validate_public_url('https://does-not-exist.invalid')


@tagged('post_install', '-at_install')
class TestWorkerExecution(QaCommonCase):

    def _worker(self, code='WORKER-A'):
        return self.env['qa.execution.worker'].create({
            'name': f'Worker {code}',
            'code': code,
            'company_id': self.company.id,
            'frameworks': 'playwright',
        })

    def test_token_authentication(self):
        worker = self._worker()
        token = worker._issue_token()
        self.assertEqual(len(token), 54)
        self.assertEqual(len(worker.token_hash), 64)
        self.assertEqual(self.env['qa.execution.worker'].authenticate(token), worker)
        self.assertFalse(self.env['qa.execution.worker'].authenticate('wrong-token'))
        self.assertFalse(self.env['qa.execution.worker'].authenticate(False))

    def test_claim_and_complete_job(self):
        worker = self._worker()
        token = worker._issue_token()
        self.assertTrue(token)
        run = self._create_run(
            [self.case, self.case2], run_type='automated', framework='playwright')
        run.action_queue()
        self.assertEqual(run.status, 'queued')

        job = claim_job(self.env, worker, ['playwright'])
        self.assertIsNotNone(job)
        self.assertEqual(job['job_id'], run.id)
        self.assertEqual(job['framework'], 'playwright')
        self.assertEqual(len(job['cases']), 2)
        self.assertEqual(len(job['cases'][0]['steps']), 4)
        self.assertEqual(job['base_url'], self.environment.base_url)
        self.assertEqual(run.status, 'running')
        self.assertEqual(worker.state, 'busy')
        self.assertEqual(worker.active_jobs, 1)

        results = []
        for index, case_job in enumerate(job['cases']):
            status = 'passed' if index == 0 else 'failed'
            results.append({
                'result_uid': case_job['result_uid'],
                'status': status,
                'actual_result': 'Worker result',
                'duration': 2.5,
                'steps': [{
                    'sequence': step['sequence'],
                    'status': status,
                    'actual_result': 'Step completed',
                    'duration': 0.5,
                } for step in case_job['steps']],
            })
        outcome = process_result_callback(self.env, worker, {
            'job_id': run.id,
            'results': results,
            'complete': True,
        })
        self.assertEqual(outcome, {'applied': 2, 'skipped': 0})
        run.invalidate_recordset()
        self.assertEqual(run.status, 'failed')
        self.assertEqual(run.passed_count, 1)
        self.assertEqual(run.failed_count, 1)
        self.assertEqual(run.pass_rate, 50.0)
        self.assertEqual(worker.state, 'online')
        self.assertEqual(worker.active_jobs, 0)
        for result in run.result_ids:
            self.assertIn(result.status, ('passed', 'failed'))
            for step in result.step_execution_ids:
                self.assertEqual(step.status, result.status)

    def test_artifact_upload_and_checksum(self):
        worker = self._worker()
        run = self._create_run([self.case], run_type='automated', framework='playwright')
        run.action_queue()
        claim_job(self.env, worker, ['playwright'])
        result = run.result_ids[0]
        content = b'\x89PNG\r\n\x1a\nfake-image'
        payload = {
            'job_id': run.id,
            'result_uid': result.result_uid,
            'name': 'failure.png',
            'file_name': 'failure.png',
            'artifact_type': 'screenshot',
            'mime_type': 'image/png',
            'content': base64.b64encode(content).decode(),
            'checksum': hashlib.sha256(content).hexdigest(),
        }
        outcome = store_artifact(self.env, worker, payload)
        artifact = self.env['qa.test.artifact'].browse(outcome['artifact_id'])
        self.assertEqual(artifact.file_size, len(content))
        self.assertEqual(artifact.checksum, payload['checksum'])
        self.assertEqual(base64.b64decode(artifact.file), content)
        self.assertEqual(artifact.result_id, result)

        payload['checksum'] = '0' * 64
        with self.assertRaises(UserError):
            store_artifact(self.env, worker, payload)

    def test_worker_ownership_is_enforced(self):
        worker_a = self._worker('WORKER-A')
        worker_b = self._worker('WORKER-B')
        run = self._create_run([self.case], run_type='automated', framework='playwright')
        run.action_queue()
        self.assertIsNotNone(claim_job(self.env, worker_b, ['playwright']))
        with self.assertRaises(UserError):
            process_result_callback(self.env, worker_a, {'job_id': run.id, 'results': []})
        with self.assertRaises(UserError):
            store_artifact(self.env, worker_a, {
                'job_id': run.id, 'content': base64.b64encode(b'x').decode()})

    def test_stale_workers_are_marked_offline(self):
        worker = self._worker()
        worker.write({
            'state': 'online',
            'last_seen': fields.Datetime.now() - timedelta(minutes=30),
        })
        self.env['qa.execution.worker']._cron_mark_offline()
        worker.invalidate_recordset()
        self.assertEqual(worker.state, 'offline')

    def test_expired_artifacts_are_removed(self):
        artifact = self.env['qa.test.artifact'].create({
            'name': 'Expired',
            'retention_until': fields.Date.today() - timedelta(days=1),
        })
        self.env['qa.test.artifact']._cron_clean_expired()
        self.assertFalse(artifact.exists())
