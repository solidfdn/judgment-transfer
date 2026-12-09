"""Durable material review. A successful receipt has a named Cloud Task."""
import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit

from flask import g, jsonify, request

import config
from core.models import JTError, digest
from request_language import clear_language, language, select_language
from service import now

WORKER_PATH = '/internal/review-jobs/dispatch'
ACTIVE = {'queued', 'running', 'retrying'}
MAX_ATTEMPTS = 3
LEASE_SECONDS = 240
ID_PATTERN = re.compile(r'rj_[a-f0-9]{40}')
WORKSPACE_PATTERN = re.compile(r'ws_[a-f0-9]{32}')


class LocalDispatch:
    def __init__(self):
        self.executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix='jt-review')
        self.lock = threading.Lock()
        self.pending = set()

    def authorized(self, job_id, signature):
        return False

    def enqueue(self, job_id):
        with self.lock:
            if job_id in self.pending:
                return
            if len(self.pending) >= 12:
                raise JTError('REVIEW_QUEUE_UNAVAILABLE', 'The local queue is full. Retry after another review finishes.', 503, True)
            self.pending.add(job_id)
            self.executor.submit(self.run, job_id)

    def run(self, job_id):
        try:
            for _ in range(MAX_ATTEMPTS):
                if self.jobs.dispatch(job_id) != 503:
                    break
                job = self.jobs.repo.get('review_jobs', job_id)
                if not job or job.get('lease'):
                    break
        finally:
            with self.lock:
                self.pending.discard(job_id)


class CloudDispatch:
    def __init__(self, secret):
        self.secret = secret.encode()
        self.local = threading.local()

    def target(self):
        url = os.environ.get('JT_REVIEW_WORKER_URL', '')
        parsed = urlsplit(url)
        if (parsed.scheme != 'https' or not re.fullmatch(r'[a-z0-9-]+(?:\.[a-z0-9-]+)*\.run\.app', parsed.netloc)
                or parsed.path != WORKER_PATH or parsed.query or parsed.fragment):
            raise JTError('REVIEW_QUEUE_UNAVAILABLE', 'Review dispatch is unavailable.', 503, True)
        return url

    def signature(self, job_id):
        data = '\0'.join(('jt-material-review-v1', self.target(), config.CODE_HASH, job_id)).encode()
        return hmac.new(self.secret, data, hashlib.sha256).hexdigest()

    def authorized(self, job_id, signature):
        return bool(ID_PATTERN.fullmatch(job_id) and re.fullmatch(r'[0-9a-f]{64}', signature)
                    and hmac.compare_digest(self.signature(job_id), signature))

    def enqueue(self, job_id):
        project = config.PROJECT
        region = os.environ.get('JT_REVIEW_QUEUE_LOCATION', '')
        queue = os.environ.get('JT_REVIEW_QUEUE', '')
        if not all(re.fullmatch(r'[a-z0-9-]+', value) for value in (project, region, queue)):
            raise JTError('REVIEW_QUEUE_UNAVAILABLE', 'Review dispatch is unavailable.', 503, True)
        parent = f'projects/{project}/locations/{region}/queues/{queue}'
        body = json.dumps({'job_id': job_id}).encode()
        task = {'name': f'{parent}/tasks/{job_id}', 'dispatchDeadline': '300s', 'httpRequest': {
            'url': self.target(), 'httpMethod': 'POST',
            'headers': {'Content-Type': 'application/json', 'X-JT-Review-Dispatch': self.signature(job_id)},
            'body': base64.b64encode(body).decode('ascii')}}
        try:
            if not getattr(self.local, 'session', None):
                import google.auth
                from google.auth.transport.requests import AuthorizedSession
                credentials, _ = google.auth.default(scopes=['https://www.googleapis.com/auth/cloud-platform'])
                self.local.session = AuthorizedSession(credentials)
            response = self.local.session.post(f'https://cloudtasks.googleapis.com/v2/{parent}/tasks',
                                               json={'task': task}, timeout=10)
            if response.status_code in (200, 201, 409):
                return
            print(json.dumps({'event': 'review_enqueue_failure', 'status': response.status_code,
                              'job_id': job_id}), flush=True)
        except Exception as exc:
            print(json.dumps({'event': 'review_enqueue_failure', 'error_type': type(exc).__name__,
                              'job_id': job_id}), flush=True)
        raise JTError('REVIEW_QUEUE_UNAVAILABLE', 'The request is saved; reopen it to confirm dispatch.', 503, True)


def view(job):
    keys = ('job_id', 'workspace_id', 'status', 'goal', 'source_hashes', 'attempts', 'created_at',
            'updated_at', 'error', 'result_trace_id', 'review_status', 'retained_previous')
    return {k: job[k] for k in keys if k in job}


def source_keys(workspace):
    return [('sources', workspace['workspace_id'] + '-' + sid) for sid in workspace['source_ids']]


def prior_trace(workspace):
    return (workspace.get('requirements_review') or {}).get('trace_id')


def same_input(job, workspace, hashes, goal, lang):
    return (job['version'] == workspace['version'] and job['goal'] == goal and job['lang'] == lang
            and job['source_ids'] == workspace['source_ids'] and job['source_hashes'] == hashes)


def current_snapshot(job, workspace):
    return (workspace and not workspace['frozen'] and workspace.get('review_job_id') == job['job_id']
            and workspace['goal'] == job['workspace_goal'] and workspace['version'] == job['version']
            and workspace['source_ids'] == job['source_ids'] and prior_trace(workspace) == job['prior_trace'])


def changed():
    return JTError('STALE', 'The materials or review changed. Open the current workspace.', 409)


def interrupted():
    return JTError('REVIEW_EXECUTION_UNCONFIRMED',
                   'The worker stopped before a response could be saved. Your materials are saved.', 503, False)


def stop(job, error, status='failed'):
    job.update(status=status, updated_at=now(), error={'code': error.code, 'message': error.message,
                                                     'status': error.status, 'retryable': error.retryable})
    for key in ('lease', 'until', 'model_checkpoint'):
        job.pop(key, None)


class Jobs:
    def __init__(self, service, dispatcher):
        self.service, self.repo, self.dispatcher = service, service.repo, dispatcher

    def ensure_dispatched(self, job):
        if job['status'] == 'queued' and not job.get('dispatched'):
            if job['revision'] != config.CODE_HASH:
                raise JTError('REVIEW_QUEUE_UNAVAILABLE', 'Reopen this review from its original release.', 503, True)
            self.dispatcher.enqueue(job['job_id'])
            key = ('review_jobs', job['job_id'])
            def record(values):
                values[key]['dispatched'] = True
                return values[key]
            return self.repo.atomic([key], record)
        return job

    def accept(self, body, ctx, *, retry_failed=False):
        wid = body.get('workspace_id')
        if (not isinstance(wid, str) or not WORKSPACE_PATTERN.fullmatch(wid)
                or not isinstance(body.get('goal', ''), str)
                or ('retry_review' in body and type(body['retry_review']) is not bool)):
            raise JTError('INVALID_INPUT', 'Provide a workspace, a text goal and a boolean retry flag.')
        lang = language() or 'en'
        req = ('review_requests', digest([ctx['owner'], ctx['operation']]))
        identity = digest([body, lang])
        requested_id = 'rj_' + req[1][:40]
        def replay(receipt):
            if receipt['identity'] != identity:
                raise JTError('IDEMPOTENCY_CONFLICT', 'This request key was used for different content.', 409)
            return self.lookup(receipt['job_id'], ctx)
        receipt = self.repo.get(*req)
        if receipt:
            return self.ensure_dispatched(replay(receipt))
        if not callable(getattr(self.service.adapter, 'invoke', None)):
            raise JTError('LIVE_REQUIRED', 'Requirements review needs the AI-connected application.', 409)
        for _ in range(5):
            initial = self.service.workspace(wid, ctx)
            wk = ('workspaces', wid)
            jk = ('review_jobs', requested_id)
            previous_id = initial.get('review_job_id')
            pk = ('review_jobs', previous_id) if previous_id else None
            sources = source_keys(initial)
            keys = [wk, req, jk, *sources] + ([pk] if pk and pk != jk else [])
            def admit(values):
                if values[req]:
                    return 'replay', values[req]
                ws = values[wk]
                if not ws or ws['owner'] != ctx['owner']:
                    raise JTError('NOT_FOUND', 'Workspace not found.', 404)
                if ws.get('review_job_id') != previous_id or ws['source_ids'] != initial['source_ids']:
                    return 'reread', None
                if ws['frozen']:
                    raise JTError('FROZEN', 'This evaluation is frozen.', 409)
                if not sources:
                    raise JTError('SOURCE_REQUIRED', 'Add a file or explanation first.')
                hashes = {sid: values[key]['version_hash'] for sid, key in zip(ws['source_ids'], sources)}
                goal = (body.get('goal') or ws['goal'])[:2000]
                previous = values[pk] if pk else None
                explicit_retry = body.get('retry_review') is True
                reuse = False
                if previous and same_input(previous, ws, hashes, goal, lang):
                    if previous['status'] in ACTIVE:
                        reuse = current_snapshot(previous, ws)
                    elif previous['status'] == 'completed':
                        reuse = previous.get('result_trace_id') == prior_trace(ws) and not explicit_retry
                    elif previous['status'] == 'failed':
                        reuse = current_snapshot(previous, ws) and (not (explicit_retry or retry_failed) or
                               not previous.get('error', {}).get('retryable'))
                if reuse:
                    job = previous
                else:
                    if previous and previous['status'] in ACTIVE:
                        stop(previous, changed(), 'stale')
                    job = {'job_id': requested_id, 'workspace_id': wid, 'owner': ctx['owner'], 'admin': ctx['admin'],
                           'revision': config.CODE_HASH, 'version': ws['version'], 'workspace_goal': ws['goal'],
                           'prior_trace': prior_trace(ws), 'source_ids': list(ws['source_ids']), 'source_hashes': hashes,
                           'goal': goal, 'lang': lang, 'retry_review': explicit_retry, 'status': 'queued',
                           'attempts': 0, 'created_at': now(), 'updated_at': now()}
                    ws['review_job_id'] = requested_id
                    values[jk] = job
                values[req] = {'identity': identity, 'job_id': job['job_id']}
                return 'ready', job
            action, item = self.repo.atomic(keys, admit)
            if action == 'replay':
                return self.ensure_dispatched(replay(item))
            if action == 'ready':
                return self.ensure_dispatched(item)
        raise JTError('BUSY', 'The materials are changing. Retry with the same request.', 409, True)

    def lookup(self, job_id, ctx):
        if not isinstance(job_id, str) or not ID_PATTERN.fullmatch(job_id):
            raise JTError('NOT_FOUND', 'Review request not found.', 404)
        job = self.repo.get('review_jobs', job_id)
        if not job or job['owner'] != ctx['owner']:
            raise JTError('NOT_FOUND', 'Review request not found.', 404)
        return job

    def result(self, job_id, ctx):
        job = self.lookup(job_id, ctx)
        if job['status'] != 'completed':
            raise JTError('REVIEW_NOT_COMPLETED', 'The review has no completed result yet.', 409)
        result = self.repo.get('review_job_results', job_id)
        if not result or result['trace_id'] != job['result_trace_id'] or result['source_hashes'] != job['source_hashes']:
            raise JTError('REVIEW_RESULT_UNAVAILABLE', 'The requested review result could not be verified.', 500)
        return result

    def recover_dispatch(self, job):
        # A connection can end after Firestore has committed but before createTask returns.
        # A named task makes reconciliation safe after an ambiguous create response.
        if job:
            try:
                if isinstance(self.dispatcher, LocalDispatch) and job['status'] in ACTIVE:
                    if not job.get('lease') or job.get('until', 0) <= time.time():
                        self.dispatcher.enqueue(job['job_id'])
                    return job
                return self.ensure_dispatched(job)
            except JTError as exc:
                if exc.code != 'REVIEW_QUEUE_UNAVAILABLE':
                    raise
        return job

    def dispatch(self, job_id):
        jk = ('review_jobs', job_id)
        first = self.repo.get(*jk)
        if not first:
            return 204
        wk = ('workspaces', first['workspace_id'])
        lease = secrets.token_hex(16)
        def claim(values):
            job = values[jk]
            if not job or job['status'] not in ACTIVE:
                return 'done', None
            if job['revision'] != config.CODE_HASH:
                return 'busy', None
            if not current_snapshot(job, values[wk]):
                stop(job, changed(), 'stale')
                return 'done', None
            if job.get('lease') and job['until'] > time.time():
                return 'busy', None
            if (self.service.adapter.mode != 'LOCAL_OV' and job.get('lease')
                    and job.get('phase') == 'generating' and not job.get('model_checkpoint')):
                # A terminated external request has an unknowable charge and response.
                # Never start a duplicate generation solely because a lease expired.
                stop(job, interrupted())
                return 'done', None
            starting_generation = not job.get('lease') and not job.get('model_checkpoint')
            if job['attempts'] >= MAX_ATTEMPTS and starting_generation:
                stop(job, JTError('MODEL_FAILED', 'The review could not finish. Your materials are saved.', 503, True))
                return 'done', None
            if starting_generation:
                job['attempts'] += 1
            job.update(status='running', lease=lease, until=time.time() + LEASE_SECONDS, updated_at=now())
            return 'run', job
        action, job = self.repo.atomic([jk, wk], claim)
        if action == 'done':
            return 204
        if action == 'busy':
            return 503
        scoped = ScopedReview(self.service, job, lease)
        token = select_language(job['lang'])
        try:
            from requirements_review import review_requirements
            review_requirements(scoped, {'workspace_id': job['workspace_id'], 'goal': job['goal'],
                                        'retry_review': job['retry_review']},
                                {'owner': job['owner'], 'admin': job['admin'], 'operation': job_id})
            return 204
        except JTError as exc:
            error = exc
        except Exception as exc:
            print(json.dumps({'event': 'review_worker_failure', 'job_id': job_id,
                              'error_type': type(exc).__name__}), flush=True)
            error = interrupted()
        finally:
            clear_language(token)
        trace_id = (getattr(error, 'trace', None) or {}).get('trace_id')
        if not isinstance(trace_id, str) or not re.fullmatch(r'trace_[a-f0-9]{32}', trace_id):
            trace_id = None
        repair = output_repair(error)
        def release(values):
            current = values[jk]
            if current.get('lease') != lease or current['status'] not in ACTIVE:
                return 204 if current['status'] not in ACTIVE else 503
            if error.code == 'WORKER_LEASE_LOST':
                return 503
            if trace_id:
                ids = current.setdefault('failed_trace_ids', [])
                if trace_id not in ids and len(ids) < MAX_ATTEMPTS:
                    ids.append(trace_id)
            if error.code == 'REVIEW_EXECUTION_UNCONFIRMED' and current.get('model_checkpoint'):
                # The model output is already durable. A transient failure while
                # finalizing it can be replayed without another reservation or call.
                saves = current.get('save_retries', 0)
                if saves < MAX_ATTEMPTS - 1:
                    current.update(status='retrying', phase='generated', save_retries=saves+1, updated_at=now())
                    for key in ('lease', 'until'):
                        current.pop(key, None)
                    return 503
            retry = (not current.get('format_repair') and current['attempts'] < MAX_ATTEMPTS
                     and (bool(repair) or transient(error)))
            if retry:
                if repair:
                    current['format_repair'] = repair
                current.update(status='retrying', updated_at=now(), phase='waiting')
                for key in ('lease', 'until', 'model_checkpoint'):
                    current.pop(key, None)
                return 503
            stop(current, error, 'stale' if error.code in ('FROZEN', 'STALE') else 'failed')
            return 204
        code = self.repo.atomic([jk], release)
        if trace_id:
            print(json.dumps({'event': 'review_job_attempt_failed', 'job_id': job_id, 'trace_id': trace_id,
                              'code': error.code, 'attempt': job['attempts'], 'worker_status': code}), flush=True)
        return code


def output_repair(error):
    """Only a paid, unblocked, completed generation with an identifiable format issue."""
    trace = getattr(error, 'trace', None) or {}
    attempts = trace.get('attempts') or []
    if not error.retryable or trace.get('mode') != 'LIVE' or not attempts:
        return None
    entry = attempts[-1]
    if (entry.get('stage') != 'validate_response' or entry.get('usage_settled') is not True or
            entry.get('candidate_count') != 1 or entry.get('finish_reason') != 'STOP' or entry.get('response_blocked') or
            not entry.get('output_tokens') or entry.get('validation_error')):
        return None
    if error.code == 'MODEL_REVIEW_INVALID' and entry.get('status') == 'OK':
        reason = getattr(error, 'validation', {}) or {}
        if reason.get('reason') == 'invalid_review_structure' and reason.get('path') == 'checks':
            return {'reason': 'six_distinct_aspects', 'issues': [{'path': ['checks'], 'constraint': 'unique_aspects'}]}
        return None
    if error.code != 'MODEL_FAILED' or entry.get('status') != 'FAILED':
        return None
    if entry.get('error_type') == 'JSONDecodeError':
        return {'reason': 'invalid_json', 'issues': []}
    if entry.get('error_type') != 'ValueError':
        return None
    # Never feed back unknown model-produced keys, values, quoted text, or exception messages.
    keys = {'checks','observations','questions','aspect','status','finding','source_refs','source_id','locator',
            'field_id','source_field','value','question','why_needed','summary'}
    constraints = {'type','enum','pattern','minItems','maxItems','minLength','maxLength','required',
                   'additionalProperties','oneOf','anyOf','const'}
    issues = []
    for item in (entry.get('validation_errors') or [])[:8]:
        if not isinstance(item, dict):
            continue
        path, constraint = item.get('path'), item.get('constraint')
        if (isinstance(constraint, str) and constraint in constraints and isinstance(path, list) and len(path) <= 6
                and all((type(p) is int and 0 <= p <= 64) or (isinstance(p, str) and p in keys) for p in path)):
            issue = {'path': path, 'constraint': constraint}
            if issue not in issues:
                issues.append(issue)
    if issues:
        return {'reason': 'invalid_schema', 'issues': issues}
    return None


def transient(error):
    if error.code == 'REVIEW_ACCOUNTING_UNAVAILABLE':
        return error.retryable
    if error.code != 'MODEL_FAILED' or not error.retryable:
        return False
    attempts = (getattr(error, 'trace', None) or {}).get('attempts') or []
    last = attempts[-1] if attempts else {}
    if last.get('stage') not in ('count_tokens', 'generate_content'):
        return False
    return (str(last.get('provider_code')) in ('429', '500', '502', '503', '504') or
            last.get('error_type') in ('TimeoutError', 'ReadTimeout', 'ConnectTimeout', 'PoolTimeout',
                                       'ConnectError', 'ReadError', 'RemoteProtocolError'))


class ScopedReview:
    """Fence all workspace writes and atomically publish the result with its receipt."""
    def __init__(self, service, job, lease):
        self.service, self.job, self.lease = service, job, lease
        self.jk = ('review_jobs', job['job_id'])
        self.wk = ('workspaces', job['workspace_id'])
        self.repo = self
        self.blobs = service.blobs
        self.adapter = self

    def guard(self, values):
        job = values[self.jk]
        if job['status'] != 'running' or job.get('lease') != self.lease:
            raise JTError('WORKER_LEASE_LOST', 'Another worker owns this review.', 409)
        if not current_snapshot(job, values[self.wk]):
            raise changed()
        return job

    def workspace(self, wid, ctx):
        result = self.service.workspace(wid, ctx)
        if not current_snapshot(self.job, result):
            raise changed()
        return result

    def sources(self, ws):
        result = self.service.sources(ws)
        if {s['source_id']: s['version_hash'] for s in result} != self.job['source_hashes']:
            raise changed()
        return result

    def atomic(self, keys, callback):
        def write(values):
            self.guard(values)
            return callback(values)
        return self.service.repo.atomic([*keys, self.jk], write)

    def invoke(self, purpose, payload, schema, sources, owner, admin=False):
        def start(values):
            job = self.guard(values)
            job['phase'] = 'generating'
            return job.get('model_checkpoint')
        checkpoint = self.service.repo.atomic([self.jk, self.wk], start)
        if checkpoint:
            return checkpoint['result'], {k:checkpoint[k] for k in ('trace_id','observation_projection') if k in checkpoint}
        if self.job.get('format_repair'):
            payload = {**payload, 'review_format_repair': self.job['format_repair'],
                       'instruction': payload['instruction'] + (
                           ' Recreate the review from the saved sources. A prior completed response failed output '
                           'format validation. Correct the listed schema locations, return one valid JSON object, '
                           'and include each required aspect exactly once. Keep all original evidence restrictions. '
                           'The repair metadata gives format constraints only and supplies no business facts.')}
        if self.service.adapter.mode == 'LOCAL_OV' and purpose == 'extract' and payload.get('aspects'):
            def review_stage(index, total, generate):
                def renew(values):
                    job = self.guard(values)
                    job['until'] = time.time() + LEASE_SECONDS
                    parts = job.setdefault('section_checkpoints', [])
                    return parts[index] if index < len(parts) else None
                part = self.service.repo.atomic([self.jk, self.wk], renew)
                if part is not None:
                    return part['result'], {'trace_id':part['trace_id']}
                stage_result, stage_trace = generate()
                def record(values):
                    job = self.guard(values)
                    assert len(job['section_checkpoints']) == index
                    job['section_checkpoints'].append({'result':stage_result,'trace_id':stage_trace['trace_id']})
                    job['until'] = time.time() + LEASE_SECONDS
                self.service.repo.atomic([self.jk, self.wk], record)
                return stage_result, stage_trace
            result, trace = self.service.adapter.review(payload, sources, checkpoint=review_stage)
        else:
            result, trace = self.service.adapter.invoke(purpose, payload, schema, sources, owner, admin)
        attempts = trace.get('attempts') or []
        notes = (attempts[-1].get('observation_projection') or {}) if attempts else {}
        counts = {k:notes[k] for k in ('omitted', 'unbound', 'unreadable_observations')
                  if type(notes.get(k)) is int and notes[k] > 0}
        def checkpoint_result(values):
            job = self.guard(values)
            job['phase'] = 'generated'
            job['model_checkpoint'] = {'result': result, 'trace_id': trace['trace_id']}
            if counts:
                job['model_checkpoint']['observation_projection'] = counts
        self.service.repo.atomic([self.jk, self.wk], checkpoint_result)
        return result, trace

    def commit_review(self, keys, callback):
        result_key = ('review_job_results', self.job['job_id'])
        def complete(values):
            job = self.guard(values)
            result = callback(values)
            if values[result_key] is not None:
                raise JTError('REVIEW_RESULT_CONFLICT', 'A result is already recorded for this request.', 409)
            values[result_key] = result
            job.update(status='completed', updated_at=now(), result_trace_id=result['trace_id'],
                       review_status=result.get('review_status', 'complete'),
                       retained_previous=result.get('retained_previous', False))
            for key in ('lease', 'until', 'phase', 'model_checkpoint', 'section_checkpoints'):
                job.pop(key, None)
            return result
        return self.service.repo.atomic([*keys, self.jk, result_key], complete)


def register(app, service):
    dispatcher = LocalDispatch() if service.adapter.mode == 'LOCAL_OV' else CloudDispatch(app.secret_key)
    jobs = Jobs(service, dispatcher)
    if isinstance(dispatcher, LocalDispatch):
        dispatcher.jobs = jobs
    app.extensions['jt_review_jobs'] = jobs

    @app.post('/api/v1/requirements/review-jobs')
    def create_review_job():
        body = request.get_json(silent=True)
        if not isinstance(body, dict):
            raise JTError('INVALID_INPUT', 'A JSON object is required.')
        job = jobs.accept(body, g.ctx)
        return jsonify(view(job)), 202 if job['status'] in ACTIVE else 200

    @app.get('/api/v1/requirements/review-jobs/<job_id>')
    def get_review_job(job_id):
        return jsonify(view(jobs.recover_dispatch(jobs.lookup(job_id, g.ctx))))

    @app.get('/api/v1/requirements/review-jobs/<job_id>/result')
    def get_review_result(job_id):
        return jsonify(jobs.result(job_id, g.ctx))

    @app.get('/api/v1/workspaces/<wid>/review-job')
    def workspace_review_job(wid):
        workspace = service.workspace(wid, g.ctx)
        latest = workspace.get('review_job_id')
        job = jobs.recover_dispatch(jobs.lookup(latest, g.ctx)) if latest else None
        return jsonify({'job': view(job) if job else None})

    @app.post(WORKER_PATH)
    def review_job_dispatch():
        body = request.get_json(silent=True)
        job_id = body.get('job_id') if isinstance(body, dict) else None
        if not isinstance(job_id, str) or not dispatcher.authorized(job_id, request.headers.get('X-JT-Review-Dispatch', '')):
            raise JTError('FORBIDDEN', 'Review dispatch credentials are invalid.', 403)
        return '', jobs.dispatch(job_id)
