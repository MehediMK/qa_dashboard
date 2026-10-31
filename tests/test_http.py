# -*- coding: utf-8 -*-
import base64
import hashlib
import hmac
import json

from odoo.tests.common import HttpCase, tagged

from .common import QaCommonCase


@tagged('post_install', '-at_install')
class TestHttpEndpoints(QaCommonCase, HttpCase):

    def _worker_headers(self, token):
        return {
            'Content-Type': 'application/json',
            'X-QA-Worker-Token': token,
        }

    def test_health_and_version(self):
        response = self.url_open('/qa/health')
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload['status'], 'ok')
        self.assertEqual(payload['module'], 'qa_dashboard')

        version = self.url_open('/qa/api/version')
        self.assertEqual(version.status_code, 200)
        self.assertEqual(version.json()['module'], 'qa_dashboard')

    def test_worker_registration_rejects_invalid_token(self):
        response = self.url_open(
            '/qa/api/worker/register',
            data=json.dumps({'hostname': 'test-host'}),
            headers=self._worker_headers('invalid-token'),
        )
        self.assertEqual(response.status_code, 401)
        self.assertFalse(response.json()['ok'])

    def test_worker_register_poll_result_artifact_and_log(self):
        worker = self.env['qa.execution.worker'].create({
            'name': 'HTTP Worker',
            'code': 'HTTP-WORKER',
            'company_id': self.company.id,
            'frameworks': 'playwright',
        })
        token = worker._issue_token()
        self.env.flush_all()

        response = self.url_open(
            '/qa/api/worker/register',
            data=json.dumps({
                'hostname': 'http-worker-host',
                'version': '1.2.3',
                'frameworks': 'playwright',
                'max_concurrency': 3,
            }),
            headers=self._worker_headers(token),
        )
        self.assertEqual(response.status_code, 200, response.text)
        payload = response.json()
        self.assertTrue(payload['ok'])
        self.assertEqual(payload['worker_id'], worker.id)
        worker.invalidate_recordset()
        self.assertEqual(worker.hostname, 'http-worker-host')
        self.assertEqual(worker.state, 'online')

        run = self._create_run(
            [self.case, self.case2], run_type='automated', framework='playwright')
        run.action_queue()
        self.env.flush_all()

        poll = self.url_open(
            '/qa/api/worker/poll',
            data=json.dumps({'frameworks': ['playwright']}),
            headers=self._worker_headers(token),
        )
        self.assertEqual(poll.status_code, 200, poll.text)
        job = poll.json()['job']
        self.assertEqual(job['job_id'], run.id)
        self.assertEqual(len(job['cases']), 2)

        results = []
        for index, case_job in enumerate(job['cases']):
            status = 'passed' if index == 0 else 'failed'
            results.append({
                'result_uid': case_job['result_uid'],
                'status': status,
                'actual_result': 'HTTP worker result',
                'duration': 1.25,
                'steps': [{
                    'sequence': step['sequence'],
                    'status': status,
                    'actual_result': 'Step result',
                    'duration': 0.25,
                } for step in case_job['steps']],
            })
        callback = self.url_open(
            '/qa/api/worker/result',
            data=json.dumps({'job_id': run.id, 'results': results, 'complete': True}),
            headers=self._worker_headers(token),
        )
        self.assertEqual(callback.status_code, 200, callback.text)
        self.assertEqual(callback.json()['applied'], 2)
        run.invalidate_recordset()
        self.assertEqual(run.status, 'failed')
        self.assertEqual(run.pass_rate, 50.0)

        content = b'fake-screenshot-bytes'
        artifact = self.url_open(
            '/qa/api/worker/artifact',
            data=json.dumps({
                'job_id': run.id,
                'result_uid': results[0]['result_uid'],
                'name': 'http-shot.png',
                'file_name': 'http-shot.png',
                'artifact_type': 'screenshot',
                'mime_type': 'image/png',
                'content': base64.b64encode(content).decode(),
                'checksum': hashlib.sha256(content).hexdigest(),
            }),
            headers=self._worker_headers(token),
        )
        self.assertEqual(artifact.status_code, 200, artifact.text)
        artifact_id = artifact.json()['artifact_id']
        self.assertTrue(self.env['qa.test.artifact'].browse(artifact_id).exists())

        log = self.url_open(
            '/qa/api/worker/log',
            data=json.dumps({
                'job_id': run.id,
                'logs': [{'level': 'info', 'message': 'HTTP worker log entry'}],
            }),
            headers=self._worker_headers(token),
        )
        self.assertEqual(log.status_code, 200, log.text)
        self.assertEqual(log.json()['accepted'], 1)

    def test_inbound_webhook_signature(self):
        webhook = self.env['qa.webhook'].create({
            'name': 'Inbound Test',
            'direction': 'incoming',
            'secret': 'inbound-secret',
            'event_types': '*',
        })
        self.env.flush_all()
        body = json.dumps({'event': 'ping', 'payload': {'hello': 'world'}}).encode()
        signature = hmac.new(b'inbound-secret', body, hashlib.sha256).hexdigest()
        response = self.url_open(
            f'/qa/webhook/{webhook.id}',
            data=body,
            headers={
                'Content-Type': 'application/json',
                'X-QA-Signature': signature,
                'X-QA-Event': 'ping',
            },
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()['message'], 'pong')
        log = self.env['qa.webhook.log'].search([
            ('webhook_id', '=', webhook.id), ('direction', '=', 'incoming'),
        ], limit=1)
        self.assertTrue(log)
        self.assertTrue(log.success)

        rejected = self.url_open(
            f'/qa/webhook/{webhook.id}',
            data=body,
            headers={'Content-Type': 'application/json', 'X-QA-Signature': 'bad'},
        )
        self.assertEqual(rejected.status_code, 403)

    def test_dashboard_jsonrpc_endpoint(self):
        self.authenticate(self.admin.login, 'test-password')
        run = self._create_run([self.case])
        run.action_start()
        run.result_ids.action_pass()
        run.action_complete()
        self.env.flush_all()
        response = self.url_open(
            '/qa/api/dashboard',
            json={
                'jsonrpc': '2.0',
                'method': 'call',
                'params': {'filters': {'project_id': self.project.id}},
            },
        )
        self.assertEqual(response.status_code, 200, response.text)
        payload = response.json()
        self.assertIn('result', payload, payload)
        self.assertEqual(payload['result']['kpis']['projects'], 1)
        self.assertEqual(payload['result']['kpis']['test_cases'], 2)
