"""Persist each completed on-device draft step and commit drafts against unchanged inputs."""
import threading
import time
from uuid import uuid4

from flask import g, jsonify, request

import config
from core.models import JTError, digest
from request_language import clear_language, language, select_language
from service import ident

ACTIVE = {'queued', 'running'}
LEASE_SECONDS = 210
PREVIOUS_CATALOG_VERSION = 'b9dde7dbb1a7db2ad342ac214d8115dbee8efd4a575d996c08074aa691326c35'
SECTIONAL_TRACE_VERSION = '709152c30203008c4f3585390b2001188f24f8a5707a8e238d3055fb367eaea5'
TYPED_RULE_PREVIOUS_VERSION = 'd0efdfa852c6b637e50e1c5a32ef53cdfff0c25331d66a2bc8f20455727e52b6'
TYPED_RULE_VERSION = 'faf465a760a2ee8b20be2261afbf55727c61b617d1808ba44ea09d430ee77421'
MERGED_RULE_VERSION = '73a7cd19d61099b9c1bd69cb2acd5c7e580d4b8f79481d30283da9d3c3215da2'
PREVIOUS_BATCH_VERSION = 'c2326ff01d19ea13fb5a6c3f29df577635f9b99301e469f706d8d740b5e5936a'
PREVIOUS_SINGLE_VERSION = '563e1f5dd6f384c98667c0cc84740570f9e076310c846e9a1f4439efd97a3446'


PREVIOUS_PACKED_VERSION = '854403b7468862776de7cb336ca613cb4c6f2a138c961c5f562c8c9e7f21d1e5'


class StepSaved(Exception):
    """Return the local worker to the queue after one inference."""


def token(workspace):
    return [workspace['version'], workspace['goal'], workspace.get('draft_id'),
            workspace['source_ids'], (workspace.get('extraction') or {}).get('trace_id')]


def reusable_prefix(steps):
    # The catalog and traversal are unchanged. Regenerate nonempty rules using current checks.
    for index, step in enumerate(steps[1:], 1):
        if step['raw'] not in ({'split':True}, {'retry':True}, {'r':[]}):
            return steps[:index]
    return steps[:]


def failure_details(error, last_step):
    trace = getattr(error, 'trace', None) or {}
    diagnostic = trace.get('output_diagnostics') or {}
    stage = diagnostic.get('stage') or getattr(error, 'stage', None)
    if not stage:
        stage = 'rule_merge' if error.code == 'MODEL_DRAFT_RULE_INVALID' else 'generation'
    # Schema exception strings can include raw model output. Only send their constraint name.
    if stage == 'json_schema':
        issues = diagnostic.get('validation_errors') or []
        message = 'The generated values did not match the required structure.'
        if issues and issues[0].get('constraint'):
            message += ' (' + str(issues[0]['constraint'])[:32] + ')'
    elif stage == 'json_parse':
        message = 'The generated JSON could not be read.'
        if isinstance(diagnostic.get('error_position'), int):
            message += ' Character ' + str(diagnostic['error_position']) + '.'
    elif stage == 'domain_validation':
        message = 'The saved materials and proposed workflow could not be validated together.'
    else:
        message = diagnostic.get('message') or error.message
    details = {'code':error.code, 'status':error.status, 'trace_id':trace.get('trace_id'),
               'stage':stage, 'message':' '.join(str(message).split())[:240]}
    index = getattr(error, 'checkpoint_index', last_step)
    if index is not None:
        details['step'] = index + 1
    passages = getattr(error, 'passage_range', None)
    if passages:
        details['passage_range'] = list(passages)
    return details


class DraftJobs:
    def __init__(self, service, executor, logger):
        self.service, self.repo, self.executor, self.logger = service, service.repo, executor, logger
        self.pending, self.lock = set(), threading.Lock()

    def accept(self, wid, body, ctx):
        ws = self.service.workspace(wid, ctx)
        if ws['frozen']:
            raise JTError('FROZEN', 'The workspace is frozen.', 409)
        sources = self.service.sources(ws)
        hashes = {source['source_id']:source['version_hash'] for source in sources}
        if not hashes or (ws.get('extraction') or {}).get('source_hashes') != hashes:
            raise JTError('EXTRACTION_REQUIRED', 'Organize the current materials first.', 409)
        revision = body.get('revise_draft_id')
        if revision is not None and (not isinstance(revision, str) or revision != ws.get('draft_id')):
            raise JTError('STALE', 'Open the current draft before revising it.', 409)
        source_ids = body.get('instruction_source_ids', list(hashes) if len(hashes) == 1 else None)
        if (not isinstance(source_ids, list) or not source_ids
                or any(not isinstance(sid, str) or sid not in hashes for sid in source_ids)
                or len(source_ids) != len(set(source_ids))):
            raise JTError('INVALID_INPUT', 'Select the instruction materials from the current workspace.')
        selected = set(source_ids)
        instruction_ids = [sid for sid in hashes if sid in selected]
        if revision is not None:
            prior = self.service.owned('drafts', revision, ctx)
            if prior.get('instruction_source_ids', list(hashes)) != instruction_ids:
                # A different set of instructions requires a fresh draft without prior draft findings.
                revision = None
        lang = language() or 'en'
        snapshot = token(ws)
        job_id = 'dj_' + digest([wid, snapshot, hashes, instruction_ids, revision, lang, config.CODE_HASH])[:32]
        wk, jk = ('workspaces', wid), ('draft_jobs', job_id)
        previous_id = ws.get('draft_job_id')
        previous_key = ('draft_jobs', previous_id) if previous_id and previous_id != job_id else None
        source_keys = [('sources', wid + '-' + sid) for sid in hashes]
        worker_ctx = {**ctx, 'operation':job_id}
        draft_id = ident('draft', worker_ctx)

        def enqueue(values):
            live = values[wk]
            if live['frozen'] or token(live) != snapshot or any(
                not values[key] or values[key]['version_hash'] != hashes[values[key]['source_id']] for key in source_keys
            ):
                raise JTError('STALE', 'The draft inputs changed. Reopen the workspace.', 409)
            job = values[jk]
            if not job:
                job = {'id':job_id, 'workspace_id':wid, 'owner':ctx['owner'], 'admin':ctx['admin'], 'lang':lang,
                       'snapshot':snapshot, 'hashes':hashes, 'revision':revision, 'code_hash':config.CODE_HASH,
                       'instruction_source_ids':instruction_ids, 'checkpoints':[], 'status':'queued', 'draft_id':draft_id}
                previous = values.get(previous_key)
                if (previous and previous['status'] == 'failed'
                        and live.get('draft_job_id') == previous_id and previous['workspace_id'] == wid
                        and previous['owner'] == ctx['owner'] and previous['admin'] == ctx['admin']
                        and previous['snapshot'] == snapshot and previous['hashes'] == hashes
                        and previous.get('instruction_source_ids', list(hashes)) == instruction_ids
                        and previous['revision'] == revision and previous['lang'] == lang):
                    if previous['code_hash'] in (PREVIOUS_BATCH_VERSION, PREVIOUS_SINGLE_VERSION, PREVIOUS_PACKED_VERSION) and previous['checkpoints']:
                        # The new vocabulary can add facts and routes before rule traversal.
                        job.update(checkpoints=previous['checkpoints'][:1], resumed_from=previous_id, per_passage_progress=True)
                    elif previous['code_hash'] in (TYPED_RULE_PREVIOUS_VERSION, TYPED_RULE_VERSION, MERGED_RULE_VERSION) and previous['checkpoints']:
                        prefix = reusable_prefix(previous['checkpoints'])
                        catalog = prefix[0]['raw']
                        if not any(not action['h'] for action in catalog.get('a', [])) or any(
                                field['k'].endswith('_dates') for field in catalog.get('f', [])):
                            prefix = prefix[:1]
                        job.update(checkpoints=prefix, resumed_from=previous_id, retained_rule_traversal=len(prefix)>1)
                        if len(prefix) == len(previous['checkpoints']):
                            job['total'] = previous.get('total')
                    elif previous['code_hash'] == PREVIOUS_CATALOG_VERSION and previous['checkpoints']:
                        # The first vocabulary step has the same request and schema in both versions.
                        job['checkpoints'] = previous['checkpoints'][:1]
                        job['resumed_from'] = previous_id
                        job['total'] = previous.get('total')
                    elif previous['code_hash'] == SECTIONAL_TRACE_VERSION:
                        trace_id = (previous.get('error') or {}).get('trace_id')
                        if trace_id:
                            job.update(resume_trace_id=trace_id, resumed_from=previous_id)
                values[jk] = job
            elif job['status'] == 'failed':
                job.update(status='queued')
                job.pop('error', None)
                job.pop('started_at', None)
                job.pop('finished_at', None)
            live['draft_job_id'] = job_id
            return job

        keys = [wk, jk, *source_keys]
        if previous_key:
            keys.append(previous_key)
        job = self.repo.atomic(keys, enqueue)
        self.schedule(job)
        return self.view(job)

    def current(self, wid, ctx):
        ws = self.service.workspace(wid, ctx)
        job_id = ws.get('draft_job_id')
        if not job_id:
            return None
        job = self.repo.get('draft_jobs', job_id)
        if not job or job['owner'] != ctx['owner'] or job['code_hash'] != config.CODE_HASH:
            return None
        visible_draft = job['draft_id'] if job['status'] == 'completed' else job['snapshot'][2]
        if ws.get('draft_id') != visible_draft or ws['version'] != job['snapshot'][0]:
            return None
        self.schedule(job)
        return self.view(job)

    @staticmethod
    def view(job):
        result = {'id':job['id'], 'status':job['status'], 'completed':len(job['checkpoints']),
                'total':job.get('total'), 'error':job.get('error'), 'draft_id':job['draft_id'],
                'instruction_source_ids':job['instruction_source_ids']}
        if job.get('started_at') is not None:
            result['started_at'] = job['started_at']
            result['elapsed_seconds'] = max(0, int(job.get('finished_at', time.time()) - job['started_at']))
        # Older releases do not record which individual passages each checkpoint finished.
        if job.get('per_passage_progress') or not (job.get('resumed_from') or job.get('resume_trace_id')):
            credited = set()
            for part in job['checkpoints']:
                progress = part.get('draft_progress')
                if progress:
                    credited.update(progress['passages'])
                    result['total_passages'] = progress['total_passages']
            if 'total_passages' in result:
                result['reviewed_passages'] = len(credited)
        return result

    def schedule(self, job):
        if job['status'] not in ACTIVE or job.get('until', 0) > time.time():
            return
        with self.lock:
            if job['id'] in self.pending or len(self.pending) >= 12:
                return
            self.pending.add(job['id'])
            self.executor.submit(self.work, job['id'])

    def work(self, job_id):
        jk = ('draft_jobs', job_id)
        last_step = None
        lease = uuid4().hex
        job = self.repo.get(*jk)
        wk = ('workspaces', job['workspace_id'])
        source_keys = [('sources', job['workspace_id'] + '-' + sid) for sid in job['hashes']]
        keys = [wk, jk, *source_keys]

        def guard(values):
            live, current = values[wk], values[jk]
            if (not live or live['owner'] != current['owner'] or live['frozen']
                    or live.get('draft_job_id') != job_id or token(live) != current['snapshot']
                    or any(not values[key] or values[key]['version_hash'] != current['hashes'][values[key]['source_id']]
                           for key in source_keys)):
                raise JTError('STALE', 'The draft inputs changed. Reopen the workspace.', 409)
            if current.get('lease') != lease:
                raise JTError('WORKER_LEASE_LOST', 'Another worker owns this request.', 409)
            return current

        def claim(values):
            current = values[jk]
            if current['status'] not in ACTIVE or current.get('until', 0) > time.time():
                return None
            current.update(status='running', lease=lease, until=time.time()+LEASE_SECONDS)
            current.setdefault('started_at', int(time.time()))
            return values

        def step(index, total, generate):
            nonlocal last_step
            last_step = index
            if index < len(saved_parts):
                finished = saved_parts[index]
                return finished['raw'], {'trace_id':finished['trace_id']}
            def start(values):
                current = guard(values)
                current.update(total=max(total, len(current['checkpoints']), current.get('total') or 0),
                               until=time.time()+LEASE_SECONDS)
            self.repo.atomic(keys, start)
            raw, trace = generate()
            def save(values):
                current = guard(values)
                assert len(current['checkpoints']) == index
                part = {'raw':raw, 'trace_id':trace['trace_id']}
                if trace.get('draft_progress'):
                    part['draft_progress'] = trace['draft_progress']
                current['checkpoints'].append(part)
                current.update(status='queued')
                current.pop('lease', None)
                current.pop('until', None)
            self.repo.atomic(keys, save)
            raise StepSaved

        def publish(values):
            current = guard(values)
            current.update(status='completed', total=len(current['checkpoints']), finished_at=int(time.time()))
            current.pop('lease', None)
            current.pop('until', None)

        lang = select_language(job['lang'])
        more = False
        try:
            claimed = self.repo.atomic(keys, claim)
            if claimed is None:
                return
            # The claim returns a detached snapshot. Replaying completed steps
            # from it is read-only; new inference, saves and publication recheck the lease.
            saved_parts = guard(claimed)['checkpoints']
            step.retained_rule_traversal = job.get('retained_rule_traversal',False)
            ctx = {'owner':job['owner'], 'admin':job['admin'], 'operation':job_id}
            body = {'workspace_id':job['workspace_id'], 'goal':job['snapshot'][1]}
            if job['revision']:
                body['revise_draft_id'] = job['revision']
            self.service.draft_domain(body, ctx, checkpoint=step, job_commit=(keys, publish),
                                      resume_trace_id=job.get('resume_trace_id'),
                                      instruction_source_ids=job['instruction_source_ids'])
        except StepSaved:
            more = True
        except Exception as error:
            if not isinstance(error, JTError):
                self.logger.error('Local draft %s stopped: %s', job_id, type(error).__name__)
                error = JTError('INTERNAL_ERROR', 'The draft stopped. The originals are saved.', 500, True)
            def fail(values):
                current = values[jk]
                if current.get('lease') == lease:
                    current.update(status='stale' if error.code == 'STALE' else 'failed', finished_at=int(time.time()),
                                   error=failure_details(error, last_step))
                    current.pop('lease', None)
                    current.pop('until', None)
                    invalid = getattr(error, 'checkpoint_index', None)
                    if invalid is not None:
                        del current['checkpoints'][invalid:]
            self.repo.atomic([jk], fail)
        finally:
            clear_language(lang)
            with self.lock:
                self.pending.discard(job_id)
            if more:
                self.schedule(self.repo.get(*jk))


def register(app, service):
    if service.adapter.mode != 'LOCAL_OV':
        return
    jobs = DraftJobs(service, app.extensions['jt_review_jobs'].dispatcher.executor, app.logger)
    app.extensions['jt_local_draft_jobs'] = jobs

    @app.post('/api/v1/workspaces/<wid>/draft-job')
    def start_local_draft_job(wid):
        body = request.get_json(silent=True)
        if not isinstance(body, dict) or set(body) - {'revise_draft_id', 'instruction_source_ids'}:
            raise JTError('INVALID_INPUT', 'Submit a draft request as JSON.')
        return jsonify(jobs.accept(wid, body, g.ctx)), 202

    @app.get('/api/v1/workspaces/<wid>/draft-job')
    def get_local_draft_job(wid):
        return jsonify(job=jobs.current(wid, g.ctx))
