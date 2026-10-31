# -*- coding: utf-8 -*-
"""Thin helpers around configured Slack integrations."""
import logging

_logger = logging.getLogger(__name__)


def get_slack(env, company=None):
    return env['qa.integration'].sudo().search([
        ('type', '=', 'slack'), ('active', '=', True),
        ('company_id', '=', (company or env.company).id),
    ], limit=1)


def notify(env, text, company=None):
    integration = get_slack(env, company)
    if not integration:
        return False
    try:
        integration.send_slack_message(text)
        return True
    except Exception:
        _logger.exception('Unable to send Slack notification')
        return False


def notify_run_failure(env, run):
    if run.failed_count:
        return notify(env, f':red_circle: QA execution {run.reference} failed '
                            f'({run.failed_count} failures, pass rate {run.pass_rate:.1f}%)',
                      run.company_id)
    return False


def notify_critical_bug(env, bug):
    if bug.severity in ('critical', 'blocker'):
        return notify(env, f':bug: Critical QA bug {bug.reference}: {bug.name}', bug.company_id)
    return False


def notify_review(env, review):
    return notify(env, f':mag: QA review requested for {review.run_id.reference} '
                        f'(reviewer: {review.reviewer_id.name})', review.company_id)
