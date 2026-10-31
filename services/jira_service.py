# -*- coding: utf-8 -*-
"""Thin helpers around configured Jira integrations."""
import logging

_logger = logging.getLogger(__name__)


def get_jira(env, company=None):
    return env['qa.integration'].sudo().search([
        ('type', '=', 'jira'), ('active', '=', True),
        ('company_id', '=', (company or env.company).id),
    ], limit=1)


def create_issue(env, bug):
    integration = get_jira(env, bug.company_id)
    if not integration:
        return False
    return integration.create_jira_issue(bug)


def sync_issue(env, bug):
    integration = get_jira(env, bug.company_id)
    if not integration or not bug.jira_id:
        return False
    return integration.sync_jira_issue(bug)
