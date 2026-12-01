"""Resume accepted SE100 case reads from the saved workspace and its original files."""
import threading
import time
from uuid import uuid4

from flask import g, jsonify, request

from case_intake import (READ_LEASE, editable, fail_read, prepare_case_read,
                         read_response, run_prepared_read, saved_sources)
from core.models import JTError, digest, validate_case
from request_language import clear_language, language, select_language
from service import now


def status_of(draft):
    return {key: draft[key] for key in ('case_draft_id', 'status', 'case_id', 'created_at',
                                         'started_at', 'read_ms', 'error_code') if key in draft}


def dispatchable(draft, clock):
    return (draft.get('async_read') and draft.get('blob_ready')
            and (draft['status'] == 'QUEUED' and draft.get('read_after', 0) <= clock
                 or draft['status'] == 'READING' and draft.get('read_until', 0) <= clock))


class CaseReads:
    def __init__(self, service, executor, logger):
        self.service = service
        self.executor = executor
        self.logger = logger
        self.lock = threading.Lock()
        self.scheduled = set()

    def lookup(self, wid, did, ctx):
        draft = self.service.owned('case_drafts', did, ctx)
        if draft['workspace_id'] != wid or not draft.get('blob_ready'):
            raise JTError('NOT_FOUND', 'This case read was not found.', 404)
        if draft['split'] == 'holdout' and not ctx['admin']:
            raise JTError('ADMIN_REQUIRED', 'Evaluation cases require administrator access.', 403)
        return draft

    def schedule(self, draft, ctx):
        if not dispatchable(draft, time.time()):
            return
        did = draft['case_draft_id']
        with self.lock:
            if did in self.scheduled or len(self.scheduled) >= 12:
                return
            self.scheduled.add(did)
            try:
                self.executor.submit(self.work, draft['workspace_id'], did,
                                     {**ctx, 'operation': 'case-read-' + uuid4().hex})
            except RuntimeError:
                self.scheduled.discard(did)

    def work(self, wid, did, ctx):
        wk, dk = ('workspaces', wid), ('case_drafts', did)

        def claim(values):
            ws, draft = values[wk], values[dk]
            clock = time.time()
            if (not ws or ws['owner'] != ctx['owner'] or not draft or draft['workspace_id'] != wid
                    or not dispatchable(draft, clock)):
                return None
            if draft['domain_version'] != ws['version']:
                draft.update(status='READ_FAILED', error_code='STALE')
                return None
            try:
                editable(ws)
            except JTError as error:
                draft.update(status='READ_FAILED', error_code=error.code)
                return None
            draft.pop('read_after', None)
            draft.update(status='READING', read_owner=ctx['operation'],
                         read_until=clock+READ_LEASE, started_at=now())
            return ws, draft

        try:
            claimed = self.service.repo.atomic([wk, dk], claim)
            if claimed:
                ws, draft = claimed
                token = select_language(draft['read_language'])
                try:
                    domain = self.service.domain(ws)
                    if draft['domain_hash'] != digest(domain):
                        raise JTError('STALE', 'The approved conditions changed.', 409)
                    run_prepared_read(self.service, ws, domain, draft, ctx)
                finally:
                    clear_language(token)
        except Exception as error:
            fail_read(self.service, dk, ctx, 'READING', error)
            if not isinstance(error, JTError):
                self.logger.error('case read %s stopped: %s', did, type(error).__name__)
        finally:
            with self.lock:
                self.scheduled.discard(did)
            pending = self.service.repo.get(*dk)
            if pending and pending['status'] == 'QUEUED' and pending.get('read_after'):
                timer = threading.Timer(max(.1, pending['read_after']-time.time()), self.schedule,
                                        args=(pending, ctx))
                timer.daemon = True
                timer.start()

    def retry(self, wid, did, ctx):
        self.lookup(wid, did, ctx)
        wk, dk = ('workspaces', wid), ('case_drafts', did)

        def reset(values):
            editable(values[wk])
            draft = values[dk]
            if draft['domain_version'] != values[wk]['version']:
                raise JTError('STALE', 'Reopen this case under the current approved conditions.', 409)
            interrupted = draft['status'] == 'READING' and draft.get('read_until', 0) <= time.time()
            if (draft['status'] == 'READ_FAILED' or interrupted) and draft['blob_ready']:
                for key in ('error_code', 'started_at', 'read_after', 'read_until', 'read_owner'):
                    draft.pop(key, None)
                draft.update(status='QUEUED', async_read=True, read_language=language())
            return draft

        draft = self.service.repo.atomic([wk, dk], reset)
        self.schedule(draft, ctx)
        return status_of(draft)

    def save_review(self, wid, did, ctx, submitted):
        draft = self.lookup(wid, did, ctx)
        ws = self.service.workspace(wid, ctx)
        editable(ws)
        if draft['status'] != 'DRAFT' or draft['domain_version'] != ws['version']:
            raise JTError('STALE', 'Reopen the current case before saving your entries.', 409)
        edits, revision = submitted.get('input'), submitted.get('revision')
        if (not isinstance(edits, dict) or set(edits) != {'title', 'raw_text', 'stratum', 'facts', 'initial_state'}
                or type(revision) is not int or revision < 0 or not isinstance(edits['raw_text'], str)
                or len(edits['raw_text']) > 4000 or not isinstance(edits['title'], str)):
            raise JTError('INVALID_INPUT', 'Enter valid case details before saving the review.')
        case = {**draft['case'], **edits, 'raw_text': edits['raw_text'] or ' '}
        if not edits['title']:
            case.pop('title', None)
        validate_case(case, self.service.domain(ws))
        wk, dk = ('workspaces', wid), ('case_drafts', did)

        def save(values):
            current, workspace = values[dk], values[wk]
            editable(workspace)
            if (current['status'] != 'DRAFT' or current['domain_hash'] != draft['domain_hash']
                    or workspace['version'] != draft['domain_version']):
                raise JTError('STALE', 'This case or its conditions changed before saving.', 409)
            latest = current.get('review_revision', 0)
            if current.get('review_input') == edits:
                return latest
            if revision != latest:
                raise JTError('VERSION_CONFLICT', 'Another tab has saved this case review.', 409)
            current.update(review_input=edits, review_revision=latest+1)
            return latest+1

        return self.service.repo.atomic([wk, dk], save)

    def list(self, wid, ctx):
        with self.service.repo.read_snapshot():
            ws = self.service.workspace(wid, ctx)
            fixed = ws['frozen'] or ws['run_ids']
            rows = [self.service.repo.get('case_drafts', did) for did in ws.get('case_draft_ids', [])]
            drafts = [d for d in rows if d and d.get('blob_ready')
                      and d['status'] != 'CONFIRMED' and (ctx['admin'] or d['split'] != 'holdout')]
            reports = []
            for draft in reversed(drafts):
                sources = saved_sources(self.service, draft)
                row = {**status_of(draft), 'files': [s['name'] for s in sources]}
                if draft['domain_version'] != ws['version']:
                    row['status'] = 'STALE'
                elif fixed:
                    row['status'] = 'LOCKED'
                elif (not draft.get('async_read') and draft['status'] == 'READING'
                      and draft.get('read_until', 0) <= time.time()):
                    row['status'] = 'READ_FAILED'
                if row['status'] in ('STALE', 'LOCKED'):
                    row['sources'] = [{k: s[k] for k in ('name', 'source_id', 'mime')} for s in sources]
                reports.append(row)
        # A running thread survives a browser disconnect. Renew an expired lease if
        # a process stopped and the owner has reopened their work.
        if not fixed:
            for draft in drafts:
                self.schedule(draft, ctx)
        return reports


def register(app, service):
    if service.adapter.mode != 'LOCAL_OV':
        return
    dispatcher = app.extensions['jt_review_jobs'].dispatcher
    jobs = CaseReads(service, dispatcher.executor, app.logger)
    app.extensions['jt_case_reads'] = jobs

    @app.post('/api/v1/case-reads')
    def queue_case_read():
        files = request.files.getlist('file')
        uploads = [(part.filename, part.read(), part.mimetype) for part in files if part.filename]
        _, _, draft, _ = prepare_case_read(service, request.form, uploads, g.ctx, asynchronous=True)
        jobs.schedule(draft, g.ctx)
        return jsonify(status_of(draft)), 202

    @app.get('/api/v1/workspaces/<wid>/case-reads')
    def workspace_case_reads(wid):
        return jsonify(reads=jobs.list(wid, g.ctx))

    @app.get('/api/v1/workspaces/<wid>/case-reads/<did>')
    def case_read_result(wid, did):
        draft = jobs.lookup(wid, did, g.ctx)
        if draft['status'] != 'DRAFT':
            jobs.schedule(draft, g.ctx)
            return jsonify(status_of(draft))
        return jsonify(read_response(draft, saved_sources(service, draft)))

    @app.post('/api/v1/workspaces/<wid>/case-reads/<did>/retry')
    def retry_case_read(wid, did):
        return jsonify(jobs.retry(wid, did, g.ctx)), 202

    @app.post('/api/v1/workspaces/<wid>/case-reads/<did>/review')
    def save_case_read_review(wid, did):
        body = request.get_json(silent=True)
        if not isinstance(body, dict):
            raise JTError('INVALID_INPUT', 'Submit case review details as JSON.')
        revision = jobs.save_review(wid, did, g.ctx, body)
        return jsonify(review_revision=revision)
