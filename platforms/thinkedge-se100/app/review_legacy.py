"""Adapt the synchronous material-review response to the durable review queue."""
import os
import time

from flask import jsonify

from core.models import JTError, digest
from request_language import language
from review_jobs import ACTIVE

WAIT_SECONDS = 2.0
POLL_SECONDS = 0.4


def queue_configured():
    # A partially configured dispatcher must also fail closed, rather than bypass the queue.
    return any(os.environ.get(name) for name in
               ('JT_REVIEW_QUEUE', 'JT_REVIEW_QUEUE_LOCATION', 'JT_REVIEW_WORKER_URL'))


def previous_receipt(repo, ctx, path, raw_body, status_for_code):
    """Preserve pre-upgrade replays, including requests interrupted during the cutover."""
    prior = repo.get('requests', digest([ctx['owner'], path, ctx['operation']]))
    if not prior:
        return None
    if prior['body_hash'] != digest(raw_body):
        raise JTError('IDEMPOTENCY_CONFLICT', 'This request key was used for different content.', 409)
    result = prior.get('result')
    if result is not None:
        code = (result.get('error') or {}).get('code')
        status = prior.get('http_status', status_for_code.get(code, 500)) if code else 200
        return jsonify(result), status
    if prior['until'] > time.time():
        raise JTError('BUSY', 'This request is still running.', 409, True)
    raise JTError('REQUEST_INTERRUPTED', 'Reopen the workspace to check its saved result.', 409)


def respond(jobs, body, ctx, request_id, status_for_code):
    job = jobs.accept(body, ctx, retry_failed=True)
    jid = job['job_id']
    location = '/api/v1/requirements/review-jobs/' + jid
    headers = {'Location': location, 'X-JT-Review-Job': jid}
    deadline = time.monotonic() + WAIT_SECONDS
    while job['status'] in ACTIVE:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            headers['Retry-After'] = '2'
            msg = ('依頼を受け付けました。画面を開き直すと資料整理の進み具合と結果を確認できます。'
                   if language() == 'ja' else
                   'Your review was accepted. Reopen the workspace to see its progress and result.')
            error = {'code': 'REVIEW_IN_PROGRESS', 'message': msg, 'retryable': True}
            return jsonify({'error': {**error, 'request_id': request_id},
                            'job_id': jid, 'job_status': job['status'], 'status_url': location}), 503, headers
        time.sleep(min(remaining, POLL_SECONDS))
        job = jobs.lookup(jid, ctx)
    if job['status'] == 'completed':
        return jsonify(jobs.result(jid, ctx)), 200, headers
    if job['status'] not in ('stale', 'failed'):
        raise JTError('REVIEW_RESULT_UNAVAILABLE', 'The review status could not be verified.', 500)
    reason = job.get('error') or {}
    code = reason.get('code') or ('STALE' if job['status'] == 'stale' else 'MODEL_FAILED')
    status = reason.get('status', status_for_code.get(code, 409 if job['status'] == 'stale' else 500))
    error = {'code': code, 'message': reason.get('message') or 'Reopen the workspace to inspect this review.',
             'request_id': request_id, 'retryable': reason.get('retryable') is True}
    return jsonify({'error': error, 'job_id': jid, 'job_status': job['status'], 'status_url': location}), status, headers
