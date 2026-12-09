"""Read case evidence separately from shared work instructions and teaching."""
import copy
import re
import config
import time
from adapters.evidence import inspect_file
from core.models import JTError, check, digest, scalar_ok, validate_case
from requirements_review import expanded, obj
from service import ident, now, required
from request_language import language, localized

EXTRACT = obj({'observations': {'type': 'array', 'maxItems': 60, 'items': expanded('Observation')}})

def editable(ws):
    if ws['frozen'] or ws['run_ids']:
        raise JTError('FROZEN', 'Add case files before the first test. Start a new check for another dataset.', 409)
    if ws['status'] == 'STALE': raise JTError('STALE', 'Review the changed instructions before adding cases.', 409)

MAX_CASE_FILES = 10
CASE_BATCH_BYTES = 20 * 1024 * 1024
READ_LEASE = 360
ACTIVE_READS = {'STORING', 'QUEUED', 'READING'}


def source_key(wid, sid):
    return 'sources', wid + '-' + sid


def read_description(form):
    return str(form.get('description') or '')[:4000]


def case_read_scope(form, uploads, ctx, wid, version):
    key = form.get('read_key')
    if key is not None:
        if not re.fullmatch(r'[a-zA-Z0-9_-]{16,80}', key):
            raise JTError('INVALID_INPUT', 'Invalid case read identifier.')
        return {**ctx, 'operation': digest([wid, key])}
    if form.get('case_id') and uploads:
        files = [(name, digest(data)) for name, data, _ in uploads]
        fingerprint = ['case-file', wid, version, form['case_id'], form.get('split', 'dev'),
                       form.get('stratum', 'normal'), form.get('description', '')]
        # Preserve the single-file identity used by already saved drafts.
        fingerprint.extend(files[0] if len(files) == 1 else [files])
        return {**ctx, 'operation': digest(fingerprint)}
    return ctx


def uploaded_sources(uploads, wid, cid, split, scope, *, pdf_pages=10):
    sources = {}
    for i, (name, data, mime) in enumerate(uploads):
        sid = ident('case_source', scope, str(i) if i else '')
        metadata, _ = inspect_file(name, data, mime, pdf_pages=pdf_pages)
        sources[source_key(wid, sid)] = {
            **metadata, 'source_id': sid, 'workspace_id': wid, 'case_id': cid,
            'split': split, 'human': False, 'blob_id': digest([wid, sid, metadata['version_hash']]),
        }
    return sources


def read_response(draft, sources):
    internal = {'read_owner', 'read_until', 'blob_ready', 'description', 'stratum',
                'async_read', 'read_language', 'read_after'}
    return {**{key: value for key, value in draft.items() if key not in internal},
            'sources': [{key: value for key, value in src.items() if key != 'blob_id'} for src in sources]}


def check_read_owner(draft, ctx, state):
    if not draft or draft.get('read_owner') != ctx['operation'] or draft['status'] != state:
        raise JTError('LEASE_LOST', 'A newer attempt owns these case materials.', 409, True)


def fail_read(service, dk, ctx, expected_state, error):
    code = error.code if isinstance(error, JTError) else 'INTERNAL_ERROR'
    try_again = expected_state == 'READING' and code in ('MODEL_BUSY', 'EDGE_MEDIA_BUSY')

    def failed(values):
        draft = values[dk]
        if not draft or draft.get('read_owner') != ctx['operation'] or draft['status'] != expected_state:
            return
        if draft.get('async_read') and try_again:
            draft.update(status='QUEUED', read_after=time.time()+2)
        else:
            draft.update(status='READ_FAILED', error_code=code)
        draft.pop('read_owner', None)
        draft.pop('read_until', None)

    service.repo.atomic([dk], failed)


def prepare_case_read(service, form, uploads, ctx, *, asynchronous=False):
    wid = required(form, 'workspace_id')
    ws = service.workspace(wid, ctx)
    editable(ws)
    domain = service.domain(ws)
    local = service.adapter.mode == 'LOCAL_OV'
    files_limit = MAX_CASE_FILES if local else 1
    case_limit = config.case_limit(service.adapter.mode)
    workspace_mib = 100 if local else 20
    if len(uploads) > files_limit:
        raise JTError('INPUT_TOO_LARGE', f'Select at most {files_limit} files for one case.', 413)
    total = sum(len(data) for _, data, _ in uploads)
    if total > CASE_BATCH_BYTES:
        raise JTError('INPUT_TOO_LARGE', 'Case materials exceed 20 MiB.', 413)
    scope = case_read_scope(form, uploads, ctx, wid, ws['version'])
    did = ident('case_draft', scope)
    dk, wk = ('case_drafts', did), ('workspaces', wid)
    split, stratum = form.get('split', 'dev'), form.get('stratum', 'normal')
    cid = form.get('case_id') or ident('case', scope)
    if uploads:
        if split not in ('dev', 'holdout') or stratum not in ('normal', 'transfer', 'must_hold'):
            raise JTError('INVALID_INPUT', 'Choose a valid case kind.')
        if not isinstance(cid, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,64}', cid):
            raise JTError('INVALID_INPUT', 'Invalid case ID.')
        if split == 'holdout' and not ctx['admin']:
            raise JTError('ADMIN_REQUIRED', 'Evaluation cases require administrator access.', 403)
    supplied = uploaded_sources(uploads, wid, cid, split, scope, pdf_pages=100 if local else 10)
    previous = service.repo.get(*dk)
    ids = [src['source_id'] for src in supplied.values()] if supplied else previous['source_ids'] if previous else []
    skeys = [source_key(wid, sid) for sid in ids]
    version_hash = digest(domain)

    def reserve(values):
        w, draft = values[wk], values[dk]
        editable(w)
        if w['version'] != ws['version']:
            raise JTError('STALE', 'The conditions changed. Read the case again.', 409)
        if draft:
            if draft['domain_hash'] != version_hash:
                raise JTError('STALE', 'The conditions changed. Read the case again.', 409)
            if draft['split'] == 'holdout' and not ctx['admin']:
                raise JTError('ADMIN_REQUIRED', 'Evaluation cases require administrator access.', 403)
            if draft['source_ids'] != ids:
                raise JTError('IDEMPOTENCY_CONFLICT' if supplied else 'BUSY',
                              'This read belongs to different case materials.', 409, not supplied)
            if supplied and (draft['stratum'] != stratum or draft['description'] != read_description(form) or
                any(source != {k: v for k, v in (values[key] or {}).items() if k != 'local_media'}
                    for key, source in supplied.items())):
                raise JTError('IDEMPOTENCY_CONFLICT', 'This read belongs to different case materials.', 409)
            if draft['status'] == 'CONFIRMED':
                raise JTError('CASE_ALREADY_CONFIRMED', 'This case has already been saved.', 409)
            if draft['status'] == 'DRAFT':
                return draft, False
            if asynchronous and draft.get('async_read') and draft['blob_ready']:
                return draft, False
            if draft['status'] in ('STORING', 'READING') and draft.get('read_until', 0) > time.time():
                raise JTError('BUSY', 'This case is still being accepted or read.', 409, True)
            if not supplied and not draft.get('blob_ready'):
                raise JTError('CASE_FILE_REQUIRED', 'Select the original case materials again.', 409)
        else:
            if not supplied:
                raise JTError('CASE_FILE_REQUIRED', 'Choose the original case materials.', 409)
            if cid in w['case_ids']:
                raise JTError('INVALID_INPUT', 'This case ID is already saved.')
            if (len(w.get('case_draft_ids', [])) >= case_limit or len(w['case_ids']) >= case_limit
                    or w.get('case_source_bytes', 0) + total > workspace_mib * 1024 * 1024):
                raise JTError('INPUT_TOO_LARGE', f'Maximum {case_limit} cases and {workspace_mib} MiB of original files per workspace.', 413)
            w.setdefault('case_source_ids', []).extend(ids)
            w.setdefault('case_draft_ids', []).append(did)
            w['case_source_bytes'] = w.get('case_source_bytes', 0) + total
            for key, value in supplied.items():
                values[key] = value
            draft = {'case_draft_id': did, 'workspace_id': wid, 'case_id': cid, 'split': split,
                     'stratum': stratum, 'description': read_description(form), 'domain_hash': version_hash,
                     'domain_version': w['version'], 'source_ids': ids, 'created_at': now(), 'blob_ready': False,
                     'source_hashes': {src['source_id']: src['version_hash'] for src in supplied.values()}}
        draft.pop('error_code', None)
        draft['async_read'] = asynchronous
        if asynchronous:
            draft['read_language'] = language()
        draft.update(status='STORING' if not draft['blob_ready'] else 'QUEUED' if asynchronous else 'READING',
                     read_owner=ctx['operation'], read_until=time.time()+READ_LEASE)
        values[dk] = draft
        return draft, True

    draft, claimed = service.repo.atomic([wk, dk, *skeys], reserve)
    if claimed and draft['status'] == 'STORING':
        try:
            for (source, (_, data, _)) in zip(supplied.values(), uploads, strict=True):
                service.blobs.put(source['blob_id'], data, source['mime'])

            def stored(values):
                current = values[dk]
                check_read_owner(current, ctx, 'STORING')
                current.update(blob_ready=True, status='QUEUED' if asynchronous else 'READING')
                return current

            draft = service.repo.atomic([dk], stored)
        except Exception as error:
            fail_read(service, dk, ctx, 'STORING', error)
            raise
    return ws, domain, draft, claimed


def saved_sources(service, draft):
    return [service.source(draft['workspace_id'], sid) for sid in draft['source_ids']]


def prepare_read_media(service, draft, sources, ctx):
    """Extract OCR/video only after the original files have been durably received."""
    wid = draft['workspace_id']
    dk = 'case_drafts', draft['case_draft_id']
    unreadable = []
    for source in sources:
        if (service.adapter.mode != 'LOCAL_OV' or source['mime'] in ('text/plain', 'application/pdf')
                or source.get('local_media')):
            continue
        try:
            service.prepare_source_media(wid, source['source_id'], source['blob_id'], source,
                                         service.blobs.get(source['blob_id']))
        except JTError as error:
            if error.code not in ('EDGE_MEDIA_UNAVAILABLE', 'EDGE_MEDIA_UNREADABLE'):
                raise
            unreadable.append(source['source_id'])
            continue
        sk = source_key(wid, source['source_id'])

        def save(values):
            check_read_owner(values[dk], ctx, 'READING')
            if values[sk]['version_hash'] != source['version_hash']:
                raise JTError('STALE', 'A case original changed during reading.', 409)
            values[sk] = source

        service.repo.atomic([dk, sk], save)
    return unreadable


def run_prepared_read(service, ws, domain, draft, ctx):
    wid = draft['workspace_id']
    wk, dk = ('workspaces', wid), ('case_drafts', draft['case_draft_id'])
    skeys = [source_key(wid, sid) for sid in draft['source_ids']]
    started = time.monotonic()
    try:
        sources = saved_sources(service, draft)
        unreadable = prepare_read_media(service, draft, sources, ctx)
        if unreadable:
            draft['unreadable_sources'] = unreadable
        readable = [source for source in sources if source['source_id'] not in unreadable]
        if not hasattr(service.adapter, 'invoke'):
            raise JTError('LIVE_REQUIRED', 'Document reading requires LIVE mode.', 409)
        payload = {'instruction': localized(
            'Read the original materials of this one case using only the listed input fields. '
            'Return exactly one observation per field. Cite the exact recorded location and source. '
            'A value must describe the requested field, entity and stage. '
            'Do not calculate a missing value, use a different entity, or assume an initial workflow state. '
            'Missing or contradictory values are UNRESOLVED/null. Interpretations are INFERRED. '
            'Do not perform the workflow decision.', default='en'),
            'fields': domain['input_fields'], 'case_id': draft['case_id']}
        try:
            if readable:
                result, trace = service.adapter.invoke('extract', payload, EXTRACT, readable, ctx['owner'], ctx['admin'])
            else:
                result = {'observations': []}
                trace = {'trace_id': ident('trace', ctx), 'mode': service.adapter.mode, 'purpose': 'extract',
                         'error': 'EDGE_MEDIA_UNREADABLE', 'attempts': []}
                service.repo.put('traces', trace['trace_id'], trace)
        except JTError as error:
            trace = getattr(error, 'trace', None)
            failure = trace.get('error') if trace else None
            if (service.adapter.mode != 'LOCAL_OV' or error.code != 'MODEL_FAILED' or not error.retryable
                    or not trace or not trace.get('trace_id') or trace.get('purpose') != 'extract'
                    or (failure, error.status) not in {('MODEL_FAILED', 503), ('MODEL_FAILED', 504),
                                                      ('MODEL_UNVERIFIED', 422)}):
                raise
            recovered = getattr(error, 'source_observations', [])
            draft['read_failure'] = failure
            if recovered:
                draft['read_recovery'] = 'source_only'
            result = {'observations': recovered}
        facts = {f['field_id']: None for f in domain['input_fields']}
        definitions = {f['field_id']: f for f in domain['input_fields']}
        seen = set()
        observations = result.get('observations')
        if not isinstance(observations, list) or len(observations) > 60:
            raise JTError('INVALID_INPUT', 'Invalid case observations.')
        if unreadable:
            # An unread original may disagree with a value in another file.
            observations = [{**item, 'status': 'INFERRED'} if item['status'] == 'OBSERVED' else item
                            for item in observations]
        for observation in observations:
            check('Observation', observation)
            fid = observation['field_id']
            if fid not in definitions or fid in seen:
                raise JTError('INVALID_INPUT', 'Case fields must be declared and appear at most once.')
            seen.add(fid)
            if not scalar_ok(observation['value'], definitions[fid]['type']):
                raise JTError('INVALID_INPUT', 'A case observation has an incorrect type.')
            for ref in observation['source_refs']:
                if draft['source_hashes'].get(ref['source_id']) != ref['version_hash']:
                    raise JTError('INVALID_EVIDENCE', 'Cite an original file saved in this case.')
                service.source_check(wid, ref)
            if observation['status'] == 'OBSERVED':
                facts[fid] = observation['value']
        names = ', '.join(source['name'] for source in sources)
        case = {'case_id': draft['case_id'], 'domain_id': domain['domain_id'], 'split': draft['split'],
                'stratum': draft['stratum'], 'facts': facts,
                'raw_text': str(draft.get('description') or 'Case from ' + names)[:4000],
                'initial_state': {f['field_id']: None for f in domain['state_fields']}}
        validate_case(case, domain)
        draft.update(status='DRAFT', case=case, observations=observations, trace_id=trace['trace_id'],
                     read_ms=round((time.monotonic()-started)*1000))

        def save(values):
            w = values[wk]
            editable(w)
            if w['version'] != ws['version']:
                raise JTError('STALE', 'The conditions changed during reading.', 409)
            if any(not values[key] or values[key]['version_hash'] != draft['source_hashes'][sid]
                   for key, sid in zip(skeys, draft['source_ids'], strict=True)):
                raise JTError('STALE', 'A case original changed during reading.', 409)
            check_read_owner(values[dk], ctx, 'READING')
            for field in ('read_until', 'read_owner', 'read_after', 'error_code'):
                draft.pop(field, None)
            values[dk] = draft

        service.repo.atomic([wk, dk, *skeys], save)
        return read_response(draft, sources)
    except Exception as error:
        fail_read(service, dk, ctx, 'READING', error)
        if isinstance(error, JTError) and error.code in ('INVALID_INPUT', 'INVALID_EVIDENCE'):
            raise JTError('CASE_EXTRACTION_UNVERIFIED', 'The reading could not be verified against its originals.',
                          422, True) from error
        raise


def read_case(service, form, name, data, mime, ctx):
    ws, domain, draft, claimed = prepare_case_read(
        service, form, [(name, data, mime)] if data is not None else [], ctx)
    if not claimed:
        return read_response(draft, saved_sources(service, draft))
    return run_prepared_read(service, ws, domain, draft, ctx)


def confirm_case(service, body, ctx):
    wid = required(body, 'workspace_id'); ws = service.workspace(wid, ctx); editable(ws)
    draft = service.owned('case_drafts', required(body, 'case_draft_id'), ctx)
    if draft['workspace_id'] != wid or draft['status'] != 'DRAFT': raise JTError('INVALID_INPUT', 'Open an unconfirmed draft from this workspace.')
    if draft['split'] == 'holdout' and not ctx['admin']: raise JTError('ADMIN_REQUIRED', 'Evaluation cases require administrator access.', 403)
    domain = service.domain(ws)
    if digest(domain) != draft['domain_hash']: raise JTError('STALE', 'The conditions changed. Read the case again.', 409)
    case = copy.deepcopy(required(body, 'case')); validate_case(case, domain)
    if case['case_id'] != draft['case_id'] or case['split'] != draft['split']:
        raise JTError('INVALID_INPUT', 'A reviewed case must retain its original identity and split.')
    saved = {key: value for key, value in draft.items() if key not in ('review_input', 'review_revision')}
    evidence = {**copy.deepcopy(saved), 'status': 'CONFIRMED', 'confirmed_at': now(),
                'confirmed_by': 'human:'+digest(ctx['owner'])[:12], 'reviewed_case': case, 'case_hash': digest(case)}
    wk, dk, ck, ek = ('workspaces', wid), ('case_drafts', draft['case_draft_id']), ('cases', wid+'-'+case['case_id']), ('case_evidence', wid+'-'+case['case_id'])
    source_keys = [('sources', wid+'-'+sid) for sid in draft['source_ids']]
    from history import prepared
    hk, record, fix = prepared(service, ws, ctx, body, 'case_confirmation',
        {'case': case, 'input_fields': domain['input_fields'], 'observations': draft['observations'], 'trace_id': draft['trace_id'],
         **{key: draft[key] for key in ('read_failure','read_recovery','unreadable_sources') if key in draft}},
        [service.source(wid, sid) for sid in draft['source_ids']])
    evidence.update(reviewer_name=record['reviewer_name'], memo=record['memo'], recorded_at=record['recorded_at'], record_id=record['record_id'])
    def commit(values):
        w = values[wk]; editable(w)
        if w['version'] != draft['domain_version']: raise JTError('STALE', 'The conditions changed.', 409)
        if values[dk]['status'] != 'DRAFT': raise JTError('VERSION_CONFLICT', 'This case was already confirmed.', 409)
        if case['case_id'] in w['case_ids'] or values[ck]: raise JTError('INVALID_INPUT', 'This case ID is already saved.')
        if len(w['case_ids']) >= config.case_limit(service.adapter.mode):
            raise JTError('INPUT_TOO_LARGE', 'The case limit for this workspace has been reached.', 413)
        for key in source_keys:
            src = values[key]
            if not src or draft['source_hashes'].get(src['source_id']) != src['version_hash']:
                raise JTError('STALE', 'The case evidence changed.', 409)
        values[ck], values[ek] = case, evidence
        fix(values)
        current = values[dk]
        current.pop('review_input', None)
        current.pop('review_revision', None)
        current.update(status='CONFIRMED', confirmed_at=evidence['confirmed_at'])
        w['case_ids'].append(case['case_id'])
        return {'case_id': case['case_id'], 'count': len(w['case_ids']), 'status': 'CONFIRMED'}
    return service.repo.atomic([wk, dk, ck, ek, hk] + source_keys, commit)

def case_evidence(service, wid, case_ids):
    records = []
    for cid in case_ids:
        item = service.repo.get('case_evidence', wid+'-'+cid)
        if item and item['case_hash'] == digest(service.case(wid, cid)):
            records.append({**item, 'sources': [service.source(wid, sid) for sid in item['source_ids']],
                            'extraction_trace': service.repo.get('traces', item['trace_id'])})
    return records
