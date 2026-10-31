# -*- coding: utf-8 -*-
"""Shared fixtures for the QA Dashboard test suite."""
from odoo import fields
from odoo.tests.common import TransactionCase, tagged


@tagged('post_install', '-at_install')
class QaCommonCase(TransactionCase):
    """Create a small but realistic project with users and test assets.

    Every record is created inside the test transaction, so the tests do not
    depend on the demo dataset (which may or may not be installed).
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.admin = cls.env.ref('base.user_admin')
        cls.admin_group = cls.env.ref('qa_dashboard.group_qa_admin')
        if cls.admin_group not in cls.admin.group_ids:
            cls.admin.write({'group_ids': [(4, cls.admin_group.id)]})

        cls.group_user = cls.env.ref('base.group_user')
        cls.viewer_group = cls.env.ref('qa_dashboard.group_qa_viewer')
        cls.engineer_group = cls.env.ref('qa_dashboard.group_qa_engineer')
        cls.lead_group = cls.env.ref('qa_dashboard.group_qa_lead')

        def make_user(login, groups):
            return cls.env['res.users'].create({
                'name': login.replace('.', ' ').title(),
                'login': login,
                'email': f'{login}@example.com',
                'group_ids': [(6, 0, [cls.group_user.id] + [g.id for g in groups])],
            })

        cls.lead_user = make_user('qa.lead', [cls.lead_group])
        cls.engineer_user = make_user('qa.engineer', [cls.engineer_group])
        cls.viewer_user = make_user('qa.viewer', [cls.viewer_group])
        cls.outsider_user = make_user('qa.outsider', [cls.viewer_group])

        # Never let a test completion trigger a real outbound HTTP call.
        cls.env['qa.webhook'].search([
            ('direction', '=', 'outgoing'), ('active', '=', True),
        ]).write({'active': False})

        cls.project = cls.env['qa.project'].create({
            'name': 'QA Test Project',
            'code': 'QATST',
            'status': 'active',
            'owner_id': cls.admin.id,
            'qa_lead_id': cls.lead_user.id,
            'description': '<p>Project used by the automated test suite.</p>',
        })
        cls.env['qa.project.member'].create([
            {'project_id': cls.project.id, 'user_id': cls.engineer_user.id,
             'role': 'engineer'},
            {'project_id': cls.project.id, 'user_id': cls.viewer_user.id,
             'role': 'viewer'},
        ])
        cls.env.flush_all()

        cls.website = cls.env['qa.website'].create({
            'name': 'QA Storefront',
            'code': 'QASTORE',
            'project_id': cls.project.id,
            'base_url': 'https://qa.example.com',
            'website_type': 'ecommerce',
        })
        cls.environment = cls.env['qa.environment'].create({
            'name': 'QA Staging',
            'code': 'QASTG',
            'project_id': cls.project.id,
            'website_id': cls.website.id,
            'env_type': 'staging',
            'base_url': 'https://staging.qa.example.com',
            'is_default': True,
        })
        cls.module = cls.env['qa.module'].create({
            'name': 'Checkout',
            'code': 'CHECKOUT',
            'project_id': cls.project.id,
        })
        cls.suite = cls.env['qa.test.suite'].create({
            'name': 'Checkout Regression',
            'code': 'SUIT-QA-01',
            'project_id': cls.project.id,
            'module_id': cls.module.id,
            'suite_type': 'regression',
            'engineer_id': cls.engineer_user.id,
        })
        cls.tag = cls.env['qa.test.tag'].create({
            'name': 'smoke',
            'project_id': cls.project.id,
        })

        cls.case = cls.env['qa.test.case'].create({
            'name': 'Login with valid credentials',
            'code': 'TC-QA-001',
            'project_id': cls.project.id,
            'module_id': cls.module.id,
            'suite_id': cls.suite.id,
            'website_id': cls.website.id,
            'test_type': 'functional',
            'priority': '2',
            'severity': 'major',
            'preconditions': 'A confirmed user account exists.',
            'expected_result': 'The dashboard is displayed.',
            'test_data': 'qa@example.com / Secret123',
            'engineer_id': cls.engineer_user.id,
            'automation_status': 'automated',
            'automation_framework': 'playwright',
            'tag_ids': [(6, 0, [cls.tag.id])],
            'step_ids': [
                (0, 0, {
                    'sequence': 10,
                    'action': 'Open the login page',
                    'automation_action': 'goto',
                    'selector': 'https://qa.example.com/login',
                    'expected_result': 'The login form is visible.',
                }),
                (0, 0, {
                    'sequence': 20,
                    'action': 'Enter a valid email address',
                    'automation_action': 'fill',
                    'selector': '#email',
                    'input_data': 'qa@example.com',
                    'expected_result': 'The email field accepts the value.',
                }),
                (0, 0, {
                    'sequence': 30,
                    'action': 'Click Sign in',
                    'automation_action': 'click',
                    'selector': '#submit',
                    'expected_result': 'The dashboard is displayed.',
                }),
                (0, 0, {
                    'sequence': 40,
                    'action': 'Assert the dashboard heading',
                    'automation_action': 'assert_text',
                    'selector': 'h1',
                    'expected_result': 'Dashboard',
                }),
            ],
        })
        cls.case2 = cls.env['qa.test.case'].create({
            'name': 'Checkout with an empty cart',
            'code': 'TC-QA-002',
            'project_id': cls.project.id,
            'module_id': cls.module.id,
            'suite_id': cls.suite.id,
            'website_id': cls.website.id,
            'test_type': 'regression',
            'priority': '1',
            'severity': 'minor',
            'expected_result': 'The checkout button is disabled.',
            'step_ids': [
                (0, 0, {
                    'sequence': 10,
                    'action': 'Open the cart and verify the checkout button',
                    'automation_action': 'custom',
                    'expected_result': 'The checkout button is disabled.',
                }),
            ],
        })
        cls.requirement = cls.env['qa.requirement'].create({
            'name': 'Customers must be able to sign in',
            'code': 'REQ-QA-001',
            'project_id': cls.project.id,
            'module_id': cls.module.id,
            'acceptance_criteria': 'A valid user reaches the dashboard.',
            'state': 'approved',
            'test_case_ids': [(6, 0, [cls.case.id])],
        })
        cls.env.flush_all()

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _create_run(self, cases=None, **vals):
        cases = cases or [self.case]
        values = {
            'project_id': self.project.id,
            'website_id': self.website.id,
            'environment_id': self.environment.id,
            'case_ids': [(6, 0, [case.id for case in cases])],
            'run_type': 'manual',
            'framework': 'manual',
        }
        values.update(vals)
        return self.env['qa.test.run'].create(values)

    def _completed_run(self, cases=None):
        run = self._create_run(cases)
        run.action_start()
        for result in run.result_ids:
            result.action_pass()
        run.action_complete()
        return run
