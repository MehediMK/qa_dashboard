# -*- coding: utf-8 -*-
"""Database-driven dashboard analytics."""
import json
import logging
from datetime import datetime, timedelta

from odoo import fields

_logger = logging.getLogger(__name__)


def _parse_date(value, end=False):
    if not value:
        return None
    try:
        date = fields.Date.from_string(value)
    except (TypeError, ValueError):
        return None
    if end:
        return datetime.combine(date, datetime.max.time())
    return datetime.combine(date, datetime.min.time())


def _int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _result_domain(env, filters):
    domain = [('company_id', 'in', env.companies.ids or [env.company.id])]
    if filters.get('project_id'):
        domain.append(('project_id', '=', _int(filters['project_id'])))
    if filters.get('website_id'):
        domain.append(('run_id.website_id', '=', _int(filters['website_id'])))
    if filters.get('environment_id'):
        domain.append(('run_id.environment_id', '=', _int(filters['environment_id'])))
    if filters.get('module_id'):
        domain.append(('case_id.module_id', '=', _int(filters['module_id'])))
    if filters.get('suite_id'):
        domain.append(('case_id.suite_id', '=', _int(filters['suite_id'])))
    if filters.get('engineer_id'):
        domain.append(('case_id.engineer_id', '=', _int(filters['engineer_id'])))
    if filters.get('test_type'):
        domain.append(('case_id.test_type', '=', filters['test_type']))
    if filters.get('run_status'):
        domain.append(('run_id.status', '=', filters['run_status']))
    date_from = _parse_date(filters.get('date_from'))
    date_to = _parse_date(filters.get('date_to'), end=True)
    if date_from:
        domain.append(('run_id.started_at', '>=', date_from))
    if date_to:
        domain.append(('run_id.started_at', '<=', date_to))
    return domain


def _case_domain(env, filters):
    domain = [('company_id', 'in', env.companies.ids or [env.company.id])]
    if filters.get('project_id'):
        domain.append(('project_id', '=', _int(filters['project_id'])))
    if filters.get('website_id'):
        domain.append(('website_id', '=', _int(filters['website_id'])))
    if filters.get('module_id'):
        domain.append(('module_id', '=', _int(filters['module_id'])))
    if filters.get('suite_id'):
        domain.append(('suite_id', '=', _int(filters['suite_id'])))
    if filters.get('engineer_id'):
        domain.append(('engineer_id', '=', _int(filters['engineer_id'])))
    if filters.get('test_type'):
        domain.append(('test_type', '=', filters['test_type']))
    return domain


def _run_domain(env, filters):
    domain = [('company_id', 'in', env.companies.ids or [env.company.id])]
    if filters.get('project_id'):
        domain.append(('project_id', '=', _int(filters['project_id'])))
    if filters.get('website_id'):
        domain.append(('website_id', '=', _int(filters['website_id'])))
    if filters.get('environment_id'):
        domain.append(('environment_id', '=', _int(filters['environment_id'])))
    if filters.get('run_status'):
        domain.append(('status', '=', filters['run_status']))
    date_from = _parse_date(filters.get('date_from'))
    date_to = _parse_date(filters.get('date_to'), end=True)
    if date_from:
        domain.append(('started_at', '>=', date_from))
    if date_to:
        domain.append(('started_at', '<=', date_to))
    return domain


def _bug_domain(env, filters):
    domain = [('company_id', 'in', env.companies.ids or [env.company.id])]
    if filters.get('project_id'):
        domain.append(('project_id', '=', _int(filters['project_id'])))
    if filters.get('website_id'):
        domain.append(('website_id', '=', _int(filters['website_id'])))
    if filters.get('module_id'):
        domain.append(('module_id', '=', _int(filters['module_id'])))
    date_from = _parse_date(filters.get('date_from'))
    date_to = _parse_date(filters.get('date_to'), end=True)
    if date_from:
        domain.append(('create_date', '>=', date_from))
    if date_to:
        domain.append(('create_date', '<=', date_to))
    return domain


def _review_domain(env, filters):
    domain = [('company_id', 'in', env.companies.ids or [env.company.id])]
    if filters.get('project_id'):
        domain.append(('project_id', '=', _int(filters['project_id'])))
    date_from = _parse_date(filters.get('date_from'))
    date_to = _parse_date(filters.get('date_to'), end=True)
    if date_from:
        domain.append(('create_date', '>=', date_from))
    if date_to:
        domain.append(('create_date', '<=', date_to))
    return domain


def _trend(env, filters):
    result_domain = _result_domain(env, filters)
    results = env['qa.test.result'].search(result_domain, limit=20000)
    buckets = {}
    for result in results:
        date = (result.finished_at or result.create_date or fields.Datetime.now()).date()
        key = str(date)
        bucket = buckets.setdefault(key, {'date': key, 'passed': 0, 'failed': 0,
                                          'blocked': 0, 'flaky': 0, 'skipped': 0})
        if result.status in bucket:
            bucket[result.status] += 1
    rows = [buckets[key] for key in sorted(buckets)]
    if not rows:
        today = fields.Date.today()
        rows = [{'date': str(today - timedelta(days=i)), 'passed': 0, 'failed': 0,
                 'blocked': 0, 'flaky': 0, 'skipped': 0} for i in range(13, -1, -1)]
    return rows


def _group_results(env, domain, group_field):
    groups = env['qa.test.result']._read_group(
        domain, [group_field, 'status'], ['__count'])
    result = {}
    for group_value, status, count in groups:
        key = getattr(group_value, 'display_name', group_value) or 'Unassigned'
        bucket = result.setdefault(key, {'name': key, 'passed': 0, 'failed': 0,
                                         'blocked': 0, 'flaky': 0, 'total': 0})
        if status in bucket:
            bucket[status] += count
        bucket['total'] += count
    return list(result.values())


def _read_group(env, model, domain, groupby):
    try:
        return env[model]._read_group(domain, groupby, ['__count'])
    except Exception:
        _logger.exception('Dashboard read_group failed for %s', model)
        return []


def get_dashboard_data(env, filters=None):
    filters = filters or {}
    company_ids = env.companies.ids or [env.company.id]
    project_domain = [('company_id', 'in', company_ids)]
    if filters.get('project_id'):
        project_domain.append(('id', '=', _int(filters['project_id'])))
    projects = env['qa.project'].search(project_domain)
    case_domain = _case_domain(env, filters)
    cases = env['qa.test.case'].search(case_domain)
    run_domain = _run_domain(env, filters)
    runs = env['qa.test.run'].search(run_domain)
    result_domain = _result_domain(env, filters)
    results = env['qa.test.result'].search(result_domain)
    bug_domain = _bug_domain(env, filters)
    bugs = env['qa.bug'].search(bug_domain)
    review_domain = _review_domain(env, filters)
    reviews = env['qa.review'].search(review_domain)

    executed = results.filtered(lambda r: r.status != 'not_run')
    passed = results.filtered(lambda r: r.status == 'passed')
    failed = results.filtered(lambda r: r.status == 'failed')
    blocked = results.filtered(lambda r: r.status == 'blocked')
    flaky = results.filtered(lambda r: r.status == 'flaky')
    open_bugs = bugs.filtered(lambda b: b.status not in ('closed', 'verified', 'duplicate', 'wont_fix'))
    critical_bugs = open_bugs.filtered(lambda b: b.severity in ('critical', 'blocker'))
    finished_runs = runs.filtered(lambda r: r.status in ('completed', 'failed'))
    avg_duration = sum(r.duration for r in finished_runs) / len(finished_runs) if finished_runs else 0.0

    kpis = {
        'projects': len(projects),
        'active_projects': len(projects.filtered(lambda p: p.status == 'active')),
        'websites': env['qa.website'].search_count([('company_id', 'in', company_ids)]),
        'test_cases': len(cases),
        'automated_cases': len(cases.filtered(lambda c: c.automation_status == 'automated')),
        'manual_cases': len(cases.filtered(lambda c: c.automation_status == 'manual')),
        'executions': len(runs),
        'pass_rate': round(len(passed) * 100.0 / len(executed), 2) if executed else 0.0,
        'failure_rate': round(len(failed) * 100.0 / len(executed), 2) if executed else 0.0,
        'blocked': len(blocked),
        'flaky': len(flaky),
        'open_bugs': len(open_bugs),
        'critical_bugs': len(critical_bugs),
        'pending_reviews': len(reviews.filtered(lambda r: r.state == 'pending')),
        'active_regressions': len(failed),
        'avg_duration': round(avg_duration, 2),
        'review_turnaround_hours': round(
            sum((r.reviewed_at - r.create_date).total_seconds() / 3600.0
                for r in reviews.filtered('reviewed_at')) /
            max(1, len(reviews.filtered('reviewed_at'))), 2),
    }

    trend = _trend(env, filters)
    project_comparison = _group_results(env, result_domain, 'project_id')
    module_coverage = []
    for module, automation_status, count in _read_group(
            env, 'qa.test.case', case_domain, ['module_id', 'automation_status']):
        name = getattr(module, 'display_name', module) or 'Unassigned'
        bucket = next((m for m in module_coverage if m['name'] == name), None)
        if not bucket:
            bucket = {'name': name, 'total': 0, 'automated': 0}
            module_coverage.append(bucket)
        bucket['total'] += count
        if automation_status == 'automated':
            bucket['automated'] += count
    bug_severity = {}
    for severity, count in _read_group(env, 'qa.bug', bug_domain, ['severity']):
        bug_severity[severity or 'unknown'] = count
    flaky_cases = _group_results(env, result_domain + [('status', '=', 'flaky')], 'case_id')[:10]
    team_workload = []
    for engineer, count in _read_group(env, 'qa.test.case', case_domain, ['engineer_id']):
        name = getattr(engineer, 'display_name', engineer) or 'Unassigned'
        team_workload.append({'name': name, 'cases': count})
    team_workload.sort(key=lambda item: item['cases'], reverse=True)

    recent_runs = env['qa.test.run'].search_read(
        run_domain, ['reference', 'name', 'project_id', 'status', 'pass_rate',
                     'failed_count', 'total_count', 'started_at', 'run_type'],
        limit=10, order='create_date desc',
    )
    for run in recent_runs:
        for key in ('started_at',):
            if run.get(key):
                run[key] = str(run[key])

    return {
        'kpis': kpis,
        'trend': trend,
        'project_comparison': project_comparison,
        'module_coverage': sorted(module_coverage, key=lambda m: m['total'], reverse=True)[:12],
        'bug_severity': bug_severity,
        'flaky_cases': flaky_cases,
        'team_workload': team_workload[:12],
        'recent_runs': recent_runs,
        'filters': {
            'projects': [{'id': p.id, 'name': p.name} for p in projects],
            'websites': [{'id': w.id, 'name': w.name} for w in env['qa.website'].search(
                [('company_id', 'in', company_ids)])],
            'environments': [{'id': e.id, 'name': e.name} for e in env['qa.environment'].search(
                [('company_id', 'in', company_ids)])],
            'modules': [{'id': m.id, 'name': m.name} for m in env['qa.module'].search(
                [('company_id', 'in', company_ids)])],
            'suites': [{'id': s.id, 'name': s.name} for s in env['qa.test.suite'].search(
                [('company_id', 'in', company_ids)])],
            'engineers': [{'id': u.id, 'name': u.name} for u in env['res.users'].search(
                [('share', '=', False)])],
        },
        'generated_at': str(fields.Datetime.now()),
    }
