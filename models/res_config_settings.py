# -*- coding: utf-8 -*-
from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    qa_require_review_on_change = fields.Boolean(
        string='Require review after approved test case changes',
        config_parameter='qa_dashboard.require_review_on_change', default=True,
    )
    qa_require_independent_review = fields.Boolean(
        string='Require independent execution review',
        config_parameter='qa_dashboard.require_independent_review', default=True,
    )
    qa_default_execution_timeout = fields.Integer(
        string='Default execution timeout (s)',
        config_parameter='qa_dashboard.default_execution_timeout', default=300,
    )
    qa_artifact_retention_days = fields.Integer(
        string='Artifact retention (days)',
        config_parameter='qa_dashboard.artifact_retention_days', default=90,
    )
    qa_worker_poll_interval = fields.Integer(
        string='Worker poll interval (s)',
        config_parameter='qa_dashboard.worker_poll_interval', default=5,
    )
    qa_dashboard_refresh_seconds = fields.Integer(
        string='Dashboard refresh (s)',
        config_parameter='qa_dashboard.dashboard_refresh_seconds', default=0,
    )
    qa_ai_enabled = fields.Boolean(
        string='Enable optional AI assistance',
        config_parameter='qa_dashboard.ai_enabled', default=False,
    )
    qa_webhook_public_url = fields.Char(
        string='Public Odoo base URL for callbacks',
        config_parameter='qa_dashboard.webhook_public_url',
        help='Used in documentation and worker configuration. Never include credentials.',
    )
