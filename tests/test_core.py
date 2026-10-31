# -*- coding: utf-8 -*-
import json

from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests.common import tagged

from .common import QaCommonCase


@tagged('post_install', '-at_install')
class TestVersioning(QaCommonCase):

    def test_initial_snapshot_contains_steps(self):
        self.assertEqual(self.case.version, 1)
        self.assertEqual(len(self.case.version_ids), 1)
        version = self.case.current_version_id
        self.assertTrue(version)
        self.assertTrue(version.is_current)
        self.assertEqual(version.version, 1)
        self.assertEqual(len(version.steps_json), 4)
        self.assertEqual(version.steps_json[0]['automation_action'], 'goto')
        self.assertEqual(version.steps_json[1]['selector'], '#email')

    def test_unlocked_content_update_reuses_version(self):
        self.case.write({'name': 'Login with a valid account'})
        self.assertEqual(self.case.version, 1)
        self.assertEqual(len(self.case.version_ids), 1)
        self.assertEqual(self.case.current_version_id.name, 'Login with a valid account')

    def test_approved_change_creates_new_version_and_returns_to_review(self):
        self.case.with_user(self.admin).action_approve()
        self.assertEqual(self.case.state, 'approved')
        self.case.write({'name': 'Login with a valid account'})
        self.assertEqual(self.case.version, 2)
        self.assertEqual(self.case.state, 'in_review')
        self.assertEqual(sorted(self.case.version_ids.mapped('version')), [1, 2])
        current = self.case.current_version_id
        self.assertEqual(current.version, 2)
        self.assertEqual(len(self.case.version_ids.filtered('is_current')), 1)

    def test_step_change_after_approval_creates_version(self):
        self.case.with_user(self.admin).action_approve()
        self.env['qa.test.step'].create({
            'case_id': self.case.id,
            'sequence': 50,
            'action': 'Close the browser',
            'expected_result': 'The session ends.',
            'automation_action': 'custom',
        })
        self.assertEqual(self.case.version, 2)
        self.assertEqual(self.case.state, 'in_review')
        self.assertEqual(len(self.case.current_version_id.steps_json), 5)

    def test_result_reference_locks_current_version(self):
        run = self._create_run([self.case2])
        run.action_start()
        result = run.result_ids
        self.assertEqual(result.case_version_id, self.case2.current_version_id)
        self.case2.write({'description': '<p>Changed after execution.</p>'})
        self.assertEqual(self.case2.version, 2)
        self.assertEqual(result.case_version_id.version, 1)

    def test_duplicate_does_not_copy_results(self):
        run = self._create_run([self.case])
        run.action_start()
        action = self.case.action_duplicate()
        duplicate = self.env['qa.test.case'].browse(action['res_id'])
        self.assertNotEqual(duplicate.code, self.case.code)
        self.assertFalse(duplicate.result_ids)
        self.assertEqual(len(duplicate.step_ids), 4)
        self.assertEqual(duplicate.current_version_id.version, 1)
        self.assertEqual(duplicate.state, 'draft')

    def test_last_result_search(self):
        run = self._create_run([self.case])
        run.action_start()
        run.result_ids.action_fail()
        found = self.env['qa.test.case'].search([('last_result', '=', 'failed')])
        self.assertIn(self.case, found)
        not_failed = self.env['qa.test.case'].search([('last_result', '!=', 'failed')])
        self.assertNotIn(self.case, not_failed)

    def test_only_lead_or_admin_can_approve(self):
        with self.assertRaises(UserError):
            self.case.with_user(self.engineer_user).action_approve()


@tagged('post_install', '-at_install')
class TestRunLifecycle(QaCommonCase):

    def test_manual_run_lifecycle(self):
        run = self._create_run([self.case, self.case2])
        self.assertTrue(run.reference.startswith('RUN'))
        run.action_start()
        self.assertEqual(run.status, 'running')
        self.assertEqual(run.total_count, 2)
        self.assertEqual(len(run.result_ids), 2)
        first = run.result_ids.filtered(lambda r: r.case_id == self.case)
        second = run.result_ids.filtered(lambda r: r.case_id == self.case2)
        self.assertEqual(len(first.step_execution_ids), 4)
        self.assertEqual(len(second.step_execution_ids), 1)

        first.action_pass()
        second.action_fail()
        self.assertEqual(run.passed_count, 1)
        self.assertEqual(run.failed_count, 1)
        self.assertEqual(run.pass_rate, 50.0)
        self.assertEqual(run.progress, 100.0)
        run.action_complete()
        self.assertEqual(run.status, 'failed')
        self.assertTrue(run.finished_at)
        self.assertIn('1 passed', run.summary)
        self.assertEqual(run.review_state, 'none')

    def test_run_requires_selected_cases(self):
        run = self.env['qa.test.run'].create({
            'project_id': self.project.id,
            'run_type': 'manual',
            'framework': 'manual',
        })
        with self.assertRaises(UserError):
            run.action_start()

    def test_run_cannot_complete_with_unexecuted_results(self):
        run = self._create_run([self.case])
        run.action_start()
        with self.assertRaises(UserError):
            run.action_complete()

    def test_finished_run_cannot_be_cancelled(self):
        run = self._completed_run([self.case])
        with self.assertRaises(UserError):
            run.action_cancel()

    def test_rerun_failed_creates_clean_run(self):
        run = self._create_run([self.case, self.case2])
        run.action_start()
        run.result_ids.filtered(lambda r: r.case_id == self.case).action_pass()
        run.result_ids.filtered(lambda r: r.case_id == self.case2).action_fail()
        run.action_complete()
        action = run.action_rerun_failed()
        rerun = self.env['qa.test.run'].browse(action['res_id'])
        self.assertEqual(rerun.case_ids, self.case2)
        self.assertFalse(rerun.result_ids)
        self.assertEqual(rerun.status, 'draft')
        self.assertFalse(rerun.worker_id)
        self.assertNotEqual(rerun.reference, run.reference)

    def test_automated_run_must_be_queued(self):
        run = self._create_run(
            [self.case], run_type='automated', framework='playwright')
        with self.assertRaises(UserError):
            run.action_start()
        run.action_queue()
        self.assertEqual(run.status, 'queued')

    def test_queue_rejects_manual_runs(self):
        run = self._create_run([self.case])
        with self.assertRaises(UserError):
            run.action_queue()

    def test_constraints(self):
        with self.assertRaises(ValidationError):
            self._create_run([self.case], parallelism=0)
        with self.assertRaises(ValidationError):
            self._create_run([self.case], timeout=5)
        with self.assertRaises(ValidationError):
            self._create_run([self.case], retries=11)

    def test_review_submission_and_approval(self):
        run = self._completed_run([self.case])
        action = run.action_submit_review()
        review = self.env['qa.review'].browse(action['res_id'])
        self.assertEqual(review.state, 'pending')
        self.assertEqual(review.reviewer_id, self.lead_user)
        self.assertEqual(review.original_pass_rate, 100.0)
        review.with_user(self.lead_user).action_approve()
        self.assertEqual(review.state, 'approved')
        self.assertTrue(review.reviewed_at)
        self.assertEqual(review.history_ids[0].action, 'approve')
        self.assertEqual(run.review_state, 'approved')

    def test_review_request_changes(self):
        run = self._completed_run([self.case])
        review = self.env['qa.review'].browse(run.action_submit_review()['res_id'])
        with self.assertRaises(UserError):
            review.with_user(self.lead_user).action_request_changes()
        review.decision_note = 'Please add a screenshot of the failure.'
        review.with_user(self.lead_user).action_request_changes()
        self.assertEqual(review.state, 'changes_requested')
        self.assertEqual(review.history_ids[0].action, 'request_changes')

    def test_blocking_comment_prevents_approval(self):
        run = self._completed_run([self.case])
        review = self.env['qa.review'].browse(run.action_submit_review()['res_id'])
        self.env['qa.review.comment'].create({
            'review_id': review.id,
            'comment': 'Evidence is missing.',
            'is_blocking': True,
        })
        with self.assertRaises(UserError):
            review.with_user(self.lead_user).action_approve()
        review.comment_ids.unlink()
        review.with_user(self.lead_user).action_approve()
        self.assertEqual(review.state, 'approved')

    def test_review_override_updates_run(self):
        run = self._create_run([self.case, self.case2])
        run.action_start()
        run.result_ids.filtered(lambda r: r.case_id == self.case).action_pass()
        run.result_ids.filtered(lambda r: r.case_id == self.case2).action_fail()
        run.action_complete()
        self.assertEqual(run.status, 'failed')
        review = self.env['qa.review'].browse(run.action_submit_review()['res_id'])
        review.decision_note = 'The failure is an environment issue.'
        review.override_result = 'passed'
        review.with_user(self.lead_user).action_override()
        self.assertEqual(review.state, 'overridden')
        self.assertEqual(run.status, 'completed')
        self.assertEqual(review.original_run_status, 'failed')
        audit = self.env['qa.audit.log'].search([
            ('model_name', '=', 'qa.review'), ('operation', '=', 'override'),
            ('res_id', '=', review.id),
        ])
        self.assertTrue(audit)

    def test_engineer_cannot_decide_review(self):
        run = self._completed_run([self.case])
        review = self.env['qa.review'].browse(run.action_submit_review()['res_id'])
        with self.assertRaises(AccessError):
            review.with_user(self.engineer_user).action_approve()

    def test_result_override_requires_reason_and_role(self):
        run = self._create_run([self.case])
        run.action_start()
        result = run.result_ids
        result.action_fail()
        with self.assertRaises(UserError):
            result.with_user(self.lead_user).action_override()
        result.with_user(self.lead_user).write({'override_reason': 'Known flaky selector.'})
        with self.assertRaises(AccessError):
            result.with_user(self.engineer_user).action_override()
        result.with_user(self.lead_user).action_override()
        self.assertTrue(result.is_override)
        self.assertEqual(result.original_status, 'failed')
        self.assertEqual(result.override_by_id, self.lead_user)
        self.assertTrue(result.override_date)


@tagged('post_install', '-at_install')
class TestBugsAndRequirements(QaCommonCase):

    def _bug(self, **vals):
        values = {
            'name': 'Checkout button is not disabled',
            'project_id': self.project.id,
            'website_id': self.website.id,
            'environment_id': self.environment.id,
            'module_id': self.module.id,
            'test_case_id': self.case2.id,
            'severity': 'critical',
            'priority': '3',
        }
        values.update(vals)
        return self.env['qa.bug'].create(values)

    def test_bug_lifecycle(self):
        bug = self._bug()
        self.assertTrue(bug.reference.startswith('BUG'))
        bug.action_confirm()
        self.assertEqual(bug.status, 'confirmed')
        with self.assertRaises(UserError):
            bug.action_assign()
        bug.developer_id = self.engineer_user
        bug.action_assign()
        self.assertEqual(bug.status, 'assigned')
        bug.action_start()
        self.assertEqual(bug.status, 'in_progress')
        with self.assertRaises(UserError):
            bug.action_fix()
        bug.resolution = 'Disabled the button when the cart is empty.'
        bug.action_fix()
        bug.action_ready_retest()
        bug.action_verify()
        self.assertEqual(bug.status, 'verified')
        self.assertTrue(bug.resolved_date)
        bug.action_close()
        self.assertEqual(bug.status, 'closed')
        bug.action_reopen()
        self.assertEqual(bug.status, 'reopened')
        bug.action_confirm()
        self.assertEqual(bug.status, 'confirmed')

    def test_invalid_transition_is_rejected(self):
        bug = self._bug()
        with self.assertRaises(UserError):
            bug.action_start()

    def test_duplicate_and_wont_fix(self):
        original = self._bug()
        duplicate = self._bug(name='Duplicate checkout defect')
        duplicate.duplicate_of_id = original
        duplicate.action_mark_duplicate()
        self.assertEqual(duplicate.status, 'duplicate')
        duplicate.action_close()
        self.assertEqual(duplicate.status, 'closed')

        wont_fix = self._bug(name='Cosmetic checkout issue', severity='minor')
        wont_fix.resolution = 'Accepted product decision.'
        wont_fix.action_wont_fix()
        self.assertEqual(wont_fix.status, 'wont_fix')
        wont_fix.action_close()
        self.assertEqual(wont_fix.status, 'closed')

    def test_bug_relations_must_match_project(self):
        other_project = self.env['qa.project'].create({
            'name': 'Other Project', 'code': 'QATST2'})
        with self.assertRaises(ValidationError):
            self._bug(project_id=other_project.id)

    def test_requirement_coverage(self):
        self.case.with_user(self.admin).action_approve()
        self.requirement.invalidate_recordset()
        self.assertEqual(self.requirement.case_count, 1)
        self.assertEqual(self.requirement.coverage_state, 'covered')
        self.assertEqual(self.requirement.coverage_percentage, 100.0)

        run = self._create_run([self.case])
        run.action_start()
        run.result_ids.action_fail()
        run.action_complete()
        self.requirement.invalidate_recordset()
        self.assertEqual(self.requirement.coverage_state, 'failed')

    def test_requirement_without_cases_is_uncovered(self):
        requirement = self.env['qa.requirement'].create({
            'name': 'Uncovered requirement',
            'code': 'REQ-QA-002',
            'project_id': self.project.id,
        })
        self.assertEqual(requirement.coverage_state, 'uncovered')
        self.assertEqual(requirement.coverage_percentage, 0.0)

    def test_bug_comment_posts_to_chatter(self):
        bug = self._bug()
        before = len(bug.message_ids)
        self.env['qa.bug.comment'].create({
            'bug_id': bug.id,
            'body': 'Reproduced on staging.',
        })
        self.assertGreater(len(bug.message_ids), before)


@tagged('post_install', '-at_install')
class TestSecurity(QaCommonCase):

    def test_project_member_can_read(self):
        self.assertEqual(
            self.project.with_user(self.viewer_user).read(['name'])[0]['name'],
            self.project.name)

    def test_outsider_cannot_read_project_records(self):
        with self.assertRaises(AccessError):
            self.project.with_user(self.outsider_user).read(['name'])
        self.assertFalse(self.env['qa.test.case'].with_user(self.outsider_user).search([
            ('id', '=', self.case.id)]))

    def test_engineer_cannot_create_projects(self):
        with self.assertRaises(AccessError):
            self.env['qa.project'].with_user(self.engineer_user).create({
                'name': 'Unauthorized', 'code': 'NOPE'})

    def test_viewer_cannot_modify_cases(self):
        with self.assertRaises(AccessError):
            self.case.with_user(self.viewer_user).write({'name': 'Changed by viewer'})

    def test_lead_can_modify_cases(self):
        self.case.with_user(self.lead_user).write({'name': 'Lead updated the case'})
        self.assertEqual(self.case.name, 'Lead updated the case')

    def test_company_isolation(self):
        company2 = self.env['res.company'].create({'name': 'QA Second Company'})
        self.admin.company_ids = [(4, company2.id)]
        other_project = self.env['qa.project'].create({
            'name': 'Other Company Project',
            'code': 'QATST-OTHER',
            'company_id': company2.id,
        })
        self.assertFalse(self.env['qa.project'].with_user(self.lead_user).search([
            ('id', '=', other_project.id)]))
        with self.assertRaises(AccessError):
            other_project.with_user(self.lead_user).read(['name'])

    def test_worker_token_is_admin_only(self):
        worker = self.env['qa.execution.worker'].create({
            'name': 'Token Worker', 'code': 'TOKEN-WORKER'})
        worker._issue_token()
        with self.assertRaises(AccessError):
            worker.with_user(self.lead_user).read(['token_hash'])

    def test_integration_secret_is_admin_only(self):
        integration = self.env['qa.integration'].create({
            'name': 'Secret Integration',
            'type': 'github',
            'api_token': 'super-secret-token',
        })
        with self.assertRaises(AccessError):
            integration.with_user(self.lead_user).read(['api_token'])

    def test_audit_trail_records_changes_and_hides_secrets(self):
        self.case.write({'name': 'Audited change'})
        logs = self.env['qa.audit.log'].search([
            ('model_name', '=', 'qa.test.case'), ('res_id', '=', self.case.id),
            ('operation', '=', 'write'),
        ])
        self.assertTrue(logs)
        self.assertIn('Audited change', logs[0].new_values)

        integration = self.env['qa.integration'].create({
            'name': 'Audited Integration',
            'type': 'webhook',
            'api_token': 'do-not-log-this',
            'secret': 'also-do-not-log',
        })
        create_log = self.env['qa.audit.log'].search([
            ('model_name', '=', 'qa.integration'), ('res_id', '=', integration.id),
            ('operation', '=', 'create'),
        ], limit=1)
        self.assertTrue(create_log)
        self.assertNotIn('do-not-log-this', create_log.new_values or '')
        self.assertNotIn('also-do-not-log', create_log.new_values or '')

    def test_sensitive_test_data_is_masked(self):
        data = self.env['qa.test.data'].create({
            'name': 'Login credentials',
            'project_id': self.project.id,
            'case_id': self.case.id,
            'data_type': 'credentials',
            'value': 'secret-value',
            'is_sensitive': True,
        })
        self.assertEqual(data.masked_value, '********')
        data.is_sensitive = False
        self.assertEqual(data.masked_value, 'secret-value')


@tagged('post_install', '-at_install')
class TestIntegrations(QaCommonCase):

    def test_webhook_signature(self):
        webhook = self.env['qa.webhook'].create({
            'name': 'Test Webhook',
            'direction': 'outgoing',
            'event_types': 'run.completed',
            'target_url': False,
            'secret': 'shared-secret',
        })
        body = b'{"event": "run.completed"}'
        signature = webhook._sign(body)
        self.assertEqual(len(signature), 64)
        self.assertEqual(signature, webhook._sign(body))

    def test_webhook_dispatch_filters_events(self):
        webhook = self.env['qa.webhook'].create({
            'name': 'Filtered Webhook',
            'direction': 'outgoing',
            'event_types': 'bug.created',
            'target_url': False,
        })
        # A webhook without a target is a no-op but must not raise.
        self.assertFalse(webhook._deliver('run.completed', {'x': 1}))
        self.assertFalse(webhook._deliver('bug.created', {'x': 1}))

    def test_integration_log_records_operation(self):
        integration = self.env['qa.integration'].create({
            'name': 'Logging Integration',
            'type': 'webhook',
        })
        integration._log('test', {'hello': 'world'}, 200, 'ok', True, None, 0.1)
        self.assertEqual(len(integration.log_ids), 1)
        self.assertEqual(integration.log_ids.operation, 'test')
        self.assertTrue(integration.log_ids.success)

    def test_ai_config_requires_key(self):
        config = self.env['qa.ai.config'].create({
            'name': 'AI Provider',
            'provider': 'openai',
        })
        with self.assertRaises(UserError):
            config.action_test_connection()

    def test_jira_issue_requires_integration(self):
        # Make the test independent from any integration that may exist in the
        # demo data.
        self.env['qa.integration'].search([
            ('type', '=', 'jira'), ('active', '=', True),
        ]).write({'active': False})
        bug = self.env['qa.bug'].create({
            'name': 'Jira bug',
            'project_id': self.project.id,
        })
        with self.assertRaises(UserError):
            bug.action_create_jira_issue()


@tagged('post_install', '-at_install')
class TestAuditJSON(QaCommonCase):

    def test_review_override_audit_is_valid_json(self):
        run = self._completed_run([self.case])
        review = self.env['qa.review'].browse(run.action_submit_review()['res_id'])
        review.decision_note = 'Reason with "quotes" and \\ backslashes.'
        review.override_result = 'passed'
        review.with_user(self.lead_user).action_override()
        audit = self.env['qa.audit.log'].search([
            ('model_name', '=', 'qa.review'), ('res_id', '=', review.id),
            ('operation', '=', 'override'),
        ], limit=1)
        payload = json.loads(audit.new_values)
        self.assertEqual(payload['run_status'], 'passed')
        self.assertIn('quotes', payload['reason'])
