# -*- coding: utf-8 -*-
{
    'name': 'QA Dashboard',
    'version': '19.0.1.0.0',
    'category': 'Quality Assurance',
    'summary': 'Quality assurance management, manual and automated test execution',
    'description': """
QA Dashboard
============

A complete quality assurance command centre for Odoo 19:

* Projects, websites, environments, modules and teams
* Test suites, versioned test cases, steps and test data
* CSV / XLSX / JSON bulk import and multi-level exports
* Manual and automated execution engine with history
* QA lead review and audited result overrides
* Defect management with full lifecycle
* Requirement traceability
* Playwright automation worker (separate service)
* Script generation for Playwright, Cypress, Selenium, Postman and k6
* Jira, Slack, GitHub, GitLab and generic webhook integrations
* OWL command centre dashboard backed by real ORM data
* Reports, audit trail and multi-company security
    """,
    'author': 'QA Dashboard',
    'website': 'https://example.com/qa-dashboard',
    'license': 'LGPL-3',
    'depends': ['base', 'mail', 'web'],
    'data': [
        'security/qa_security.xml',
        'security/ir.model.access.csv',
        'data/sequence.xml',
        'data/mail_templates.xml',
        'data/cron.xml',
        'views/qa_project_views.xml',
        'views/qa_website_views.xml',
        'views/qa_environment_views.xml',
        'views/qa_module_views.xml',
        'views/qa_team_views.xml',
        'views/qa_suite_views.xml',
        'views/qa_case_views.xml',
        'views/qa_run_views.xml',
        'views/qa_review_views.xml',
        'views/qa_bug_views.xml',
        'views/qa_requirement_views.xml',
        'views/qa_integration_views.xml',
        'views/qa_report_views.xml',
        'views/qa_settings_views.xml',
        'views/qa_audit_views.xml',
        'wizard/import_test_cases_views.xml',
        'wizard/export_qa_report_views.xml',
        'wizard/bulk_operation_views.xml',
        'views/qa_dashboard_action.xml',
        'report/qa_reports.xml',
        'report/qa_report_templates.xml',
        'views/menus.xml',
    ],
    'demo': [
        'demo/demo_data.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'qa_dashboard/static/src/scss/qa_dashboard.scss',
            'qa_dashboard/static/src/services/qa_service.js',
            'qa_dashboard/static/src/dashboard/**/*.js',
            'qa_dashboard/static/src/xml/**/*.xml',
        ],
    },
    'installable': True,
    'application': True,
    'auto_install': False,
    'post_init_hook': 'post_init_hook',
}
