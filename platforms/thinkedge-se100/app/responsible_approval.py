"""A task owner's review and the responsible person's decision on one fixed proposal."""
import copy
import hashlib
import hmac
import re
import time
from datetime import datetime, timezone

from config import secret
from core.models import JTError, digest
from history import actor
from service import ident, now

PROCESS = 'review_then_approve'
KINDS = {'workflow': 'workflow_approval', 'teaching': 'teaching_approval', 'reuse': 'workflow_reuse'}


def conflict():
    return JTError('STALE', 'This review is no longer current. Ask the task owner to review the current proposal.', 409)


def fixed_proposal(service, ws, kind, target):
    wid = ws['workspace_id']
    if kind == 'reuse':
        if type(target) is not int or not 0 <= target <= ws['version'] or ws['status'] == 'STALE':
            raise conflict()
        domain = service.domain(ws, target)
        service.require_approved_materials(ws, domain)
        if service.adapter.mode == 'LOCAL_OV':
            from draft_condition_review import require_review
            require_review(domain)
        return domain
    if not isinstance(target, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,100}', target):
        raise conflict()
    if kind == 'workflow':
        doc = service.repo.get('drafts', target)
        if ws.get('draft_id') != target or not doc or doc['base_version'] != ws['version']:
            raise conflict()
        from action_disposition import verify_approval
        verify_approval(doc)
        service.verify_local_draft_sources(ws, doc)
        return doc['domain']
    doc = service.repo.get('teachings', target)
    if not doc or doc.get('review_withdrawn_at') or doc.get('workspace_id') != wid or target not in ws['teaching_ids'] or ws['status'] == 'STALE':
        raise conflict()
    change = doc['teaching']
    if change['approval_state'] != 'DRAFT' or change['base_domain_version'] != ws['version']:
        raise conflict()
    from contrast_question import saved_evidence
    evidence = saved_evidence(service.repo.get('questions', change['question_id']))
    if evidence:
        service.repo.atomic(evidence.keys, evidence.check)
    domain = copy.deepcopy(service.domain(ws))
    if service.adapter.mode == 'LOCAL_OV':
        from draft_condition_review import require_review
        require_review(domain, change['proposed_rules'])
    replacements = {rule['rule_id'] for rule in change['proposed_rules']}
    domain['rules'] = [rule for rule in domain['rules'] if rule['rule_id'] not in replacements] + change['proposed_rules']
    supplement = service.source(wid, doc['source_id'])
    domain['source_hashes'][supplement['source_id']] = supplement['version_hash']
    return domain


def capability(rid, fingerprint):
    return hmac.new(secret().encode(), ('JT approval v1/' + rid + '/' + fingerprint).encode(), hashlib.sha256).hexdigest()


def issue(service, wid, body, ctx):
    ws = service.workspace(wid, ctx)
    kind, target, base = body.get('kind'), body.get('target'), body.get('base_version')
    if ws.get('approval_process') != PROCESS or ws['frozen'] or type(base) is not int or base != ws['version']:
        raise conflict()
    if not isinstance(kind, str) or kind not in KINDS:
        raise JTError('INVALID_INPUT', 'Select a proposal to review.')
    reviewer = actor(body)
    approver = actor({'reviewer_name': body.get('approver_name')})['reviewer_name']
    domain = fixed_proposal(service, ws, kind, target)
    if kind == 'workflow':
        from baseline_recovery import materials_match
        draft = service.repo.get('drafts', target)
        if not materials_match(ws, domain, draft.get('repair_baseline_run_id')):
            raise conflict()
    proposal_hash = digest(domain)
    rid = ident('approval', ctx, wid)
    wk, rk = ('workspaces', wid), ('approval_requests', rid)
    keys = {('sources', wid+'-'+sid): h for sid, h in domain['source_hashes'].items()}
    signature = digest([kind, target, base, proposal_hash, reviewer, approver])
    form = {'request_id': rid, 'workspace_id': wid, 'kind': kind, 'target': target, 'base_version': base,
            'reviewed_at': now(), 'reviewer_name': reviewer['reviewer_name'], 'review_note': reviewer['memo'],
            'approver_name': approver, 'proposal_hash': proposal_hash, 'signature': signature, 'source_ids':list(ws['source_ids']),
            'expires': int(time.time()) + 86400}
    target_key=('teachings',target) if kind=='teaching' else None
    def save(values):
        w = values[wk]
        if target_key and (not values[target_key] or values[target_key].get('review_withdrawn_at')):
            raise conflict()
        prior = values[rk]
        if prior:
            if prior['signature'] != signature:
                raise JTError('IDEMPOTENCY_CONFLICT', 'This request key belongs to a different review.', 409)
            if w.get('pending_approval_id') != rid:
                raise conflict()
            return prior
        if w['source_ids'] != ws['source_ids'] or w['version'] != base or w['frozen'] or (kind == 'workflow' and w.get('draft_id') != target):
            raise conflict()
        if any(not values[k] or values[k]['version_hash'] != h for k,h in keys.items()):
            raise conflict()
        if w.get('approval_request_count', 0) >= 100:
            raise JTError('INPUT_TOO_LARGE', 'This workspace has reached its limit of 100 approval requests.', 413)
        w['approval_request_count'] = w.get('approval_request_count', 0) + 1
        w['pending_approval_id'] = rid
        values[rk] = form
        return form
    doc = service.repo.atomic([wk, rk, *keys]+([target_key] if target_key else []), save)
    return {'request_id': rid, 'token': capability(rid, doc['signature']),
            'expires_at': datetime.fromtimestamp(doc['expires'], timezone.utc).isoformat()}


def open_request(service, body):
    rid, token = body.get('request_id'), body.get('token')
    deny = JTError('NOT_FOUND', 'The approval link is unavailable.', 404)
    if not isinstance(rid, str) or not re.fullmatch(r'approval_[a-f0-9]{32}',rid) or not isinstance(token,str) or not re.fullmatch(r'[a-f0-9]{64}',token):
        raise deny
    request = service.repo.get('approval_requests', rid)
    if not request or not hmac.compare_digest(token, capability(rid,request['signature'])):
        raise deny
    if request['expires'] <= time.time():
        raise JTError('EXPIRED','This approval link expired. Ask the task owner for a new one.', 410)
    ws = service.repo.get('workspaces', request['workspace_id'])
    if not ws: raise deny
    return request, ws


def proposal(service, r, ws):
    if (ws.get('pending_approval_id') != r['request_id'] or ws['version'] != r['base_version'] or ws['source_ids'] != r['source_ids'] or ws['frozen']):
        raise conflict()
    domain = fixed_proposal(service, ws, r['kind'], r['target'])
    if digest(domain) != r['proposal_hash']:
        raise conflict()
    saved = {sid: service.source(ws['workspace_id'],sid) for sid in domain['source_hashes']}
    if any(saved[sid]['version_hash'] != h for sid,h in domain['source_hashes'].items()):
        raise conflict()
    return domain, saved


def preview(service, body):
    r, ws = open_request(service, body)
    d, saved = proposal(service, r, ws)
    corrections = service.repo.get('drafts', r['target']).get('guided_corrections',{}) if r['kind']=='workflow' else {}
    if r['kind']=='teaching':
        corrections=service.repo.get('teachings',r['target']).get('guided_corrections',{})
    return {'guided_corrections':corrections,'reviewer_name': r['reviewer_name'], 'reviewed_at': r['reviewed_at'], 'review_note': r['review_note'],
            'approver_name': r['approver_name'], 'version': r['base_version']+1,
            'title': d['title'], 'goal':d['goal'], 'default_handoff':d.get('default_handoff'), 'rules':d['rules'], 'actions':d['actions'],
            'input_fields':d['input_fields'], 'state_fields':d['state_fields'], 'fallback':d['default_action_id'],
            'sources':{sid:s['name'] for sid,s in saved.items()}}


def finish(service, body, ctx):
    r, ws = open_request(service, body)
    person = actor(body)
    if service.adapter.mode == 'LOCAL_OV' and ctx['owner'] == ws['owner']:
        raise JTError('SEPARATE_APPROVER_REQUIRED',
                      '指名された責任者のセッションで承認してください。 / Open the link in the designated approver’s session.',403)
    if person['reviewer_name'] != r['approver_name'] or body.get('confirmed') is not True:
        raise JTError('CONFIRMATION_REQUIRED','Confirm the conditions using the designated approver name.', 403)
    delegated = {**ctx, 'owner':ws['owner'], 'operation':r['request_id'],
                 'signing_session':ctx['owner'], 'approval_review':r}
    kind = r['kind']
    record_id = ident('record', delegated, KINDS[kind])
    prior = service.repo.get('history',record_id)
    if prior:
        return {'record_id':record_id,'version':r['base_version']+1,'approved_at':prior['recorded_at']}
    proposal(service, r, ws)
    b = {**person, 'workspace_id':ws['workspace_id'], 'base_version':r['base_version']}
    if kind == 'workflow':
        service.approve_domain({**b,'draft_id':r['target']}, delegated)
    elif kind == 'teaching':
        service.approve_teaching(r['target'],b,delegated)
    else:
        service.rollback({**b,'target_version':r['target']},delegated)
    record = service.repo.get('history',record_id)
    return {'record_id':record_id,'version':r['base_version']+1,'approved_at':record['recorded_at']}


def register(app, service, body, g, jsonify):
    @app.post('/api/v1/workspaces/<wid>/approval-requests')
    def create_approval_request(wid):
        return jsonify(issue(service,wid,body(),g.ctx))

    @app.post('/api/v1/approval-requests/preview')
    def review_approval_request():
        return jsonify(preview(service,body()))

    @app.post('/api/v1/approval-requests/confirm')
    def confirm_approval_request():
        return jsonify(finish(service,body(),g.ctx))
