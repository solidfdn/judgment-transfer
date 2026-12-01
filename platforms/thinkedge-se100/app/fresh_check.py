"""Record the first stated expectation for a new fact pattern, apart from training and formal runs."""
import json

from default_handoff import check_original
from approved_execution import PROTOCOL, decision_from_approved, validate_approved
from decision_progress import decision_fields, state_key
from core.models import JTError, digest, execute, validate_case
from handover import approval_for
from service import now


LIMIT = 20
MAX_RECORD_BYTES = 200_000


def text_field(body, name, limit):
    value = body.get(name)
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > limit:
        raise JTError('INVALID_INPUT', f'Enter {name} using 1 to {limit} characters.')
    return value.strip()


def fingerprint(facts):
    # Missing optional fields and explicit null carry the same information. JSON
    # numbers 2 and 2.0 also represent the same value to the rule evaluator.
    values = {key: int(value) if type(value) is float and value.is_integer() else value
              for key, value in facts.items() if value is not None}
    return digest(values)


def available(ws, version):
    if ws.get('frozen') or ws.get('recovery_study'):
        raise JTError('FROZEN', 'This workspace is reserved for a frozen evaluation.', 409)
    if ws['version'] < 0:
        raise JTError('APPROVAL_REQUIRED', 'Approve the workflow before checking a new case.', 409)
    if ws['version'] != version:
        raise JTError('VERSION_CONFLICT', 'The approved version changed. Review it before submitting.', 409)
    if ws['status'] != 'READY':
        raise JTError('STALE', 'Review the current materials and approve the conditions before checking a case.', 409)


def evidence_for(service, ws, domain):
    service.require_approved_materials(ws, domain, allow_earlier_notes=domain['version']!=ws['version'])
    approval = approval_for(service, {'domain': domain, 'domain_hash': digest(domain),
                                      'source_hashes': domain['source_hashes']}, ws)
    sources = {s['source_id']: s for s in approval['source_metadata']}
    if (set(sources) != set(domain['source_hashes']) or any(
            s['workspace_id'] != ws['workspace_id'] or s['version_hash'] != domain['source_hashes'][sid]
            for sid, s in sources.items())):
        raise JTError('STALE', 'The approved source records could not be verified.', 409)
    return approval, sources


def decision_record(domain, result, approval, sources, source_check):
    action = next(a for a in domain['actions'] if a['action_id'] == result['action_id'])
    from action_disposition import declared_action
    from recorded_followup import from_rules
    matched_rules = [rule for rule in domain['rules'] if rule['rule_id'] in result['rule_ids']]
    source_refs = [{**ref, 'name': sources[ref['source_id']]['name']} for ref in result['source_refs']]
    followup=from_rules(matched_rules, source_refs)
    if not matched_rules and source_check:
        from default_handoff import resolve
        followup=resolve(result,domain,sources,approval['record_id'],source_check)
        if domain.get('default_handoff') and not followup:
            source_refs=[]
    return {
        'disposition_source':'default' if action['action_id']==domain['default_action_id'] else
            'approved' if declared_action(action,domain['default_action_id']) else 'legacy',
        'followup': followup,
        'version': domain['version'], 'domain_hash': digest(domain),
        'action_id': action['action_id'], 'action_label': action['label'],
        'action_description': action['description'], 'terminal': action['terminal'],
        'outcome': result['outcome'], 'explanation': result['explanation'],
        'rule_ids': result['rule_ids'], 'missing_fields': result['missing_fields'],
        'rule_statements': [{'rule_id': r['rule_id'], 'statement': r['statement']}
                            for r in domain['rules'] if r['rule_id'] in result['rule_ids']],
        'source_scope': 'matched_rules' if result['rule_ids'] else 'approval_context',
        'source_refs': source_refs,
        'approval': {'record_id': approval['record_id'], 'approved_at': approval['recorded_at'],
                     'reviewer_name': approval['reviewer_name'], 'record_hash': approval['record_hash']}
    }


def assessment(domain, case, approval, sources, source_check=None):
    """Keep the predicted next action and independently establish where the case ends."""
    validate_approved(domain)
    fields = decision_fields(domain)
    state = case['initial_state']
    # Values are step numbers at which each projected state was first read.
    seen = {state_key(fields, case, state): 1}
    first = None
    while True:
        step = len(seen)
        proposed = decision_from_approved(domain, case, state)
        result, after, terminal = execute(domain, case, state, proposed)
        if first is None:
            first = decision_record(domain, result, approval, sources, source_check)
        next_key = None if terminal else state_key(fields, case, after)
        if terminal or next_key in seen:
            completion = {'status': 'completed' if terminal else 'stopped', 'steps': step if terminal else step - 1}
            if step > 1:
                completion['decision'] = decision_record(domain, result, approval, sources, source_check)
            if not terminal:
                completion.update(code='DECISION_CYCLE', attempted_step=step, returns_to_step=seen[next_key])
            first['completion'] = completion
            return first
        seen[next_key] = step + 1
        state = after


def same_inputs(original, current):
    def fields(domain, name):
        return {f['field_id']: (f['type'], f['required'], f['label'], f['description'])
                for f in domain[name]}
    return (original['domain_id'] == current['domain_id'] and
            all(fields(original, k) == fields(current, k) for k in ('input_fields', 'state_fields')) and
            all(current['source_hashes'].get(k) == v for k, v in original['source_hashes'].items()))


def classify(expected, current, hold_action, expected_disposition=None):
    if current.get('completion', {}).get('status') == 'stopped':
        return 'incomplete'
    if current['action_id'] == expected:
        return 'matched'
    expects_hold=expected==hold_action or expected_disposition=='HOLD'
    if expects_hold:
        return 'different_action' if current['outcome']=='HOLD' else 'unexpected_proceed'
    if current['outcome'] == 'HOLD':
        return 'unnecessary_hold'
    return 'different_action'


def previous_request(index, operation, request_hash):
    prior = index.get('requests', {}).get(operation)
    if prior and prior['request_hash'] != request_hash:
        raise JTError('IDEMPOTENCY_CONFLICT', 'This request key was used for different content.', 409)
    return prior['check_id'] if prior else None


def checked_record(record, wid, rid):
    if (not record or record.get('workspace_id') != wid or record.get('check_id') != rid or
            record.get('record_hash') != digest({k: v for k, v in record.items() if k != 'record_hash'})):
        raise JTError('FRESH_CHECK_UNAVAILABLE', 'A saved check could not be verified.', 409)
    return record


def case_input(domain, body, title):
    case = {'case_id': 'fresh', 'domain_id': domain['domain_id'], 'split': 'dev',
            'stratum': 'normal', 'raw_text': title}
    field_labels = {}
    for part, definitions in [('facts', domain['input_fields']), ('initial_state', domain['state_fields'])]:
        values = body.get(part)
        labels = {f['field_id']: f['label'] for f in definitions}
        if not isinstance(values, dict) or set(values) != set(labels):
            raise JTError('INVALID_INPUT', 'Provide each declared field, using null for unknown information.')
        for value in values.values():
            if isinstance(value, str) and len(value) > 4000:
                raise JTError('INPUT_TOO_LARGE', 'Each case value may contain up to 4000 characters.', 413)
            if type(value) is int and value.bit_length() > 1023:
                raise JTError('INVALID_INPUT', 'The number exceeds the supported range.')
        field_labels.update(labels)
        case[part] = values
    validate_case(case, domain)
    return case, field_labels


def check_id(wid, key):
    return 'fresh_' + digest([wid, key])[:40]


def pending_requests(index, version):
    return sum(1 for item in (index or {}).get('facts', {}).values()
               if item['version'] == version and not item.get('completed'))


def create(service, wid, body, ctx, handoff=None):
    ws = service.workspace(wid, ctx)
    if set(body) - {'version', 'title', 'facts', 'initial_state', 'expected_action_id', 'basis'}:
        raise JTError('INVALID_INPUT', 'Only the case, its starting state and your expectation may be submitted.')
    operation = digest(['handoff', handoff['packet_id']]) if handoff else digest(ctx['operation'])
    try:
        request_hash = digest(body)
    except (ValueError, OverflowError):
        raise JTError('INVALID_INPUT', 'Provide finite scalar values for the case.')
    existing = service.repo.get('fresh_check_indexes', wid) or {}
    def prior_check(index):
        prior = index.get('requests', {}).get(operation)
        if handoff and prior and prior['request_hash'] != request_hash:
            raise JTError('HANDOFF_ANSWER_CONFLICT', 'A different first answer is already recorded for this request.', 409)
        return previous_request(index, operation, request_hash)

    prior_id = prior_check(existing)
    if prior_id:
        return checked_record(service.repo.get('fresh_checks', prior_id), wid, prior_id)
    version = body.get('version')
    if type(version) is not int:
        raise JTError('INVALID_INPUT', 'Supply the approved version you reviewed.')
    available(ws, version)
    title = text_field(body, 'title', 160)
    basis = text_field(body, 'basis', 2000)
    domain = service.domain(ws)
    expected = body.get('expected_action_id')
    actions = {a['action_id']: a for a in domain['actions']}
    if not isinstance(expected, str) or expected not in actions:
        raise JTError('INVALID_INPUT', 'Choose your expected next action before submitting.')
    case, field_labels = case_input(domain, body, title)
    key = fingerprint(case['facts'])
    approval, sources = evidence_for(service, ws, domain)
    if handoff and (handoff['domain_hash'] != digest(domain) or handoff['approval_hash'] != approval['record_hash']):
        raise JTError('STALE', 'The approved instructions differ from those in the request.', 409)
    current = assessment(domain, case, approval, sources,lambda ref:check_original(service,wid,ref))
    approvals = [approval]
    baseline = None
    baseline_note = 'Version 0 is the current version.'
    if version > 0:
        stored_original = service.repo.get('domains', wid+'-v0')
        original = stored_original.get('domain') if stored_original else None
        baseline_note = ('The original input definitions or source versions differ.' if original
                         else 'The original version is unavailable.')
        if (original and same_inputs(original, domain) and service.matches_approved_materials(
                ws, original['source_hashes'], allow_earlier_notes=True)):
            try:
                old_approval, old_sources = evidence_for(service, ws, original)
            except JTError as err:
                if err.code not in ('HANDOVER_UNAVAILABLE', 'STALE'):
                    raise
                baseline_note = 'The approval and source record for version 0 is unavailable.'
            else:
                baseline = assessment(original, case, old_approval, old_sources,lambda ref:check_original(service,wid,ref))
                approvals.append(old_approval)
                baseline_note = 'Version 0 used the same facts and starting state.'
    rid = check_id(wid, key)
    record = {'check_id': rid, 'workspace_id': wid, 'protocol': PROTOCOL, 'version': version,
              'title': title, 'facts': case['facts'], 'field_labels': field_labels,
              'initial_state': case['initial_state'], 'expected_action_id': expected,
              'expected_action_label': actions[expected]['label'], 'basis': basis, 'created_at': now(),
              'comparison_scope': 'first_action',
              'comparison': classify(expected, current, domain['default_action_id'],actions[expected].get('disposition')),
              'current': current, 'baseline': baseline, 'baseline_note': baseline_note}
    if handoff:
        record['handoff'] = handoff
    record['record_hash'] = digest(record)
    if len(json.dumps(record, ensure_ascii=False).encode()) > MAX_RECORD_BYTES:
        raise JTError('INPUT_TOO_LARGE', 'The full source-backed record exceeds this check’s size limit.', 413)

    wk, ik, rk = ('workspaces', wid), ('fresh_check_indexes', wid), ('fresh_checks', rid)
    hk = ('handoff_indexes', wid)
    case_keys = [('cases', wid+'-'+cid) for cid in ws['case_ids']]
    source_keys = {('sources', wid+'-'+sid): value for sid, value in domain['source_hashes'].items()}
    approved = {('history', a['record_id']): a['record_hash'] for a in approvals}
    def commit(values):
        live = values[wk]
        if not live or live['owner'] != ctx['owner']:
            raise JTError('NOT_FOUND', 'Workspace not found.', 404)
        index = values[ik] or {'ids': [], 'requests': {}}
        if prior_check(index):
            return checked_record(values[rk], wid, rid)
        available(live, version)
        if live['case_ids'] != ws['case_ids']:
            raise JTError('VERSION_CONFLICT', 'The set of workspace cases changed. Refresh before submitting.', 409)
        if any(not values[k] or values[k]['version_hash'] != h for k, h in source_keys.items()):
            raise JTError('STALE', 'An approved source changed before this check was saved.', 409)
        if any(not values[k] or values[k]['record_hash'] != h or k[1] not in live.get('history_ids', [])
               for k, h in approved.items()):
            raise JTError('STALE', 'An approval changed before this check was saved.', 409)
        if any(values[k] is None for k in case_keys):
            raise JTError('STALE', 'Workspace case records are incomplete.', 409)
        reservations = values[hk] or {}
        reserved = reservations.get('facts', {}).get(key)
        if (handoff and (not reserved or reserved['packet_id'] != handoff['packet_id'])) or (
                reserved and reserved['version'] == version and not handoff):
            raise JTError('HANDOFF_RESERVED', 'These facts belong to a handoff request. Import its answer to record this case.', 409)
        if values[rk] or any(fingerprint(values[k]['facts']) == key for k in case_keys):
            raise JTError('FRESH_CASE_DUPLICATE', 'These facts already occur in this workspace. Use a different case.', 409)
        if len(index['ids']) + (0 if handoff else pending_requests(reservations, version)) >= LIMIT:
            raise JTError('FRESH_CHECK_LIMIT', 'The 20 check slots are saved or reserved for outstanding requests.', 409)
        if handoff:
            reserved['completed'] = True
            values[hk] = reservations
        index['ids'].append(rid)
        index.setdefault('requests', {})[operation] = {'check_id': rid, 'request_hash': request_hash}
        values[ik], values[rk] = index, record
        return record
    return service.repo.atomic([wk, ik, rk, hk, *case_keys, *source_keys, *approved], commit)


def history(service, wid, ctx):
    service.workspace(wid, ctx)
    index = service.repo.get('fresh_check_indexes', wid) or {'ids': []}
    records = []
    for rid in reversed(index['ids']):
        record = service.repo.get('fresh_checks', rid)
        records.append(checked_record(record, wid, rid))
    return {'checks': records, 'limit': LIMIT}
