# -*- coding: utf-8 -*-
"""Execution coordination between Odoo and automation workers."""
import base64
import hashlib
import json
import logging
import uuid

from odoo import fields
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)

ALLOWED_RESULT_STATUSES = {'passed', 'failed', 'blocked', 'skipped', 'flaky'}
ALLOWED_STEP_STATUSES = {'passed', 'failed', 'blocked', 'skipped', 'not_run'}


def build_job_payload(env, run):
    """Return the complete, serialisable job description for a worker."""
    run.ensure_one()
    cases = []
    for result in run.result_ids.sorted('sequence'):
        case = result.case_id
        version = result.case_version_id or case.current_version_id
        steps = version.steps_json if version and version.steps_json else [{
            'sequence': step.sequence,
            'action': step.action,
            'input_data': step.input_data,
            'expected_result': step.expected_result,
            'selector': step.selector,
            'automation_action': step.automation_action,
            'timeout': step.timeout,
        } for step in case.step_ids.sorted('sequence')]
        cases.append({
            'result_uid': result.result_uid,
            'case_id': case.id,
            'case_code': case.code,
            'name': case.name,
            'test_type': case.test_type,
            'preconditions': version.preconditions if version else case.preconditions,
            'expected_result': version.expected_result if version else case.expected_result,
            'steps': steps,
        })
    environment = run.environment_id
    website = run.website_id or (environment.website_id if environment else False)
    base_url = (environment.base_url if environment else False) or (website.base_url if website else '')
    return {
        'job_id': run.id,
        'reference': run.reference,
        'framework': run.framework,
        'run_type': run.run_type,
        'timeout': run.timeout,
        'retries': run.retries,
        'parallelism': run.parallelism,
        'base_url': base_url,
        'environment': environment.name if environment else '',
        'environment_headers': environment._execution_headers() if environment else {},
        'verify_ssl': environment.verify_ssl if environment else True,
        'project': run.project_id.name,
        'company_id': run.company_id.id,
        'cases': cases,
        'callback': {
            'result_path': '/qa/api/worker/result',
            'artifact_path': '/qa/api/worker/artifact',
        },
    }


def claim_job(env, worker, frameworks=None):
    """Atomically claim a queued run for a worker.

    Uses ``FOR UPDATE SKIP LOCKED`` so two workers can never claim the same job.
    """
    query = """
        SELECT id FROM qa_test_run
        WHERE status = 'queued' AND run_type IN ('automated', 'cicd', 'scheduled')
          AND company_id = %s
          AND framework != 'manual'
    """
    params = [worker.company_id.id]
    if frameworks:
        query += ' AND framework = ANY(%s)'
        params.append(list(frameworks))
    query += ' ORDER BY priority DESC, id ASC LIMIT 1 FOR UPDATE SKIP LOCKED'
    # Pending ORM writes (for example a run that was just queued) must reach
    # the database before the raw locking query runs.
    env.flush_all()
    env.cr.execute(query, params)
    row = env.cr.fetchone()
    if not row:
        return None
    run = env['qa.test.run'].browse(row[0])
    run.write({
        'status': 'running',
        'worker_id': worker.id,
        'started_at': fields.Datetime.now(),
    })
    run._log('info', f'Job claimed by worker {worker.name}.', source='worker')
    worker.write({
        'state': 'busy',
        'last_seen': fields.Datetime.now(),
        'active_jobs': worker.active_jobs + 1,
    })
    return build_job_payload(env, run)


def process_result_callback(env, worker, payload):
    """Apply a worker result payload. Idempotent by ``result_uid``."""
    run_id = payload.get('job_id')
    run = env['qa.test.run'].sudo().browse(int(run_id)) if run_id else env['qa.test.run']
    if not run.exists():
        raise UserError('Unknown execution job.')
    if run.worker_id and run.worker_id != worker:
        raise UserError('This job is owned by another worker.')
    if run.status not in ('running', 'queued'):
        raise UserError('This execution is no longer running.')
    run.write({'worker_id': worker.id, 'started_at': run.started_at or fields.Datetime.now()})
    applied = 0
    skipped = 0
    for result_data in payload.get('results', []):
        uid = result_data.get('result_uid')
        result = env['qa.test.result'].sudo().search([
            ('run_id', '=', run.id), ('result_uid', '=', uid),
        ], limit=1)
        if not result:
            skipped += 1
            continue
        status = result_data.get('status')
        if status not in ALLOWED_RESULT_STATUSES:
            skipped += 1
            continue
        result.write({
            'status': status,
            'actual_result': result_data.get('actual_result') or '',
            'duration': float(result_data.get('duration') or 0.0),
            'started_at': result_data.get('started_at') or result.started_at,
            'finished_at': result_data.get('finished_at') or fields.Datetime.now(),
            'retry_count': int(result_data.get('retry_count') or 0),
        })
        for step_data in result_data.get('steps', []):
            sequence = step_data.get('sequence')
            step = result.step_execution_ids.filtered(lambda s: s.sequence == sequence)[:1]
            if not step:
                continue
            step_status = step_data.get('status')
            if step_status not in ALLOWED_STEP_STATUSES:
                step_status = 'not_run'
            step.write({
                'status': step_status,
                'actual_result': step_data.get('actual_result') or '',
                'duration': float(step_data.get('duration') or 0.0),
                'error_message': step_data.get('error_message') or '',
                'log': step_data.get('log') or '',
            })
        applied += 1
    run._log('info', f'Worker {worker.name} submitted {applied} results '
                     f'({skipped} ignored).', source='worker',
             metadata={'applied': applied, 'skipped': skipped})
    completed = False
    if payload.get('complete'):
        if not run.result_ids.filtered(lambda r: r.status == 'not_run'):
            run.sudo().action_complete()
            completed = True
    worker.write({
        'last_seen': fields.Datetime.now(),
        'state': 'online',
        'active_jobs': max(0, worker.active_jobs - 1) if completed else worker.active_jobs,
    })
    return {'applied': applied, 'skipped': skipped}


def store_artifact(env, worker, payload):
    """Store a worker artifact with checksum and size validation."""
    run = env['qa.test.run'].sudo().browse(int(payload.get('job_id') or 0))
    if not run.exists():
        raise UserError('Unknown execution job.')
    if run.worker_id and run.worker_id != worker:
        raise UserError('This job is owned by another worker.')
    result = env['qa.test.result'].sudo().search([
        ('run_id', '=', run.id), ('result_uid', '=', payload.get('result_uid')),
    ], limit=1) if payload.get('result_uid') else env['qa.test.result']
    raw = payload.get('content') or ''
    try:
        content = base64.b64decode(raw, validate=True)
    except Exception as exc:
        raise UserError('Artifact content is not valid base64.') from exc
    if len(content) > 100 * 1024 * 1024:
        raise UserError('Artifact exceeds the 100 MB limit.')
    checksum = hashlib.sha256(content).hexdigest()
    expected = payload.get('checksum')
    if expected and expected != checksum:
        raise UserError('Artifact checksum mismatch.')
    artifact = env['qa.test.artifact'].sudo().create({
        'name': payload.get('name') or 'Worker artifact',
        'run_id': run.id,
        'result_id': result.id if result else False,
        'artifact_type': payload.get('artifact_type') or 'other',
        'file': base64.b64encode(content),
        'file_name': payload.get('file_name') or payload.get('name') or 'artifact',
        'file_size': len(content),
        'mime_type': payload.get('mime_type') or 'application/octet-stream',
        'checksum': checksum,
    })
    run._log('info', f'Artifact {artifact.name} uploaded by {worker.name}.', source='worker')
    return {'artifact_id': artifact.id, 'checksum': checksum, 'size': len(content)}
