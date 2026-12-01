"""Private owner-issued cases that another browser can answer without workspace access."""
import hmac
import json
import re
import secrets

from approved_execution import validate_approved
from core.models import JTError, digest
from fresh_check import (LIMIT, MAX_RECORD_BYTES, available, case_input, check_id,
                         create, evidence_for, fingerprint, pending_requests, text_field)
from service import now


REQUEST_FORMAT = 'JT_HANDOFF_REQUEST_V1'
ANSWER_FORMAT = 'JT_HANDOFF_ANSWER_V1'


def invalid_file():
    return JTError('INVALID_HANDOFF', 'The file could not be matched to an original request in this workspace.', 409)


def signed_hash(secret, checksum):
    return hmac.digest(bytes.fromhex(secret), (REQUEST_FORMAT + ':' + checksum).encode(), 'sha256').hex()


def stored_packet(service, wid, pid):
    record = service.repo.get('handoff_packets', pid)
    if not record or record['workspace_id'] != wid:
        raise invalid_file()
    packet = record['envelope']
    checksum = digest(packet['payload'].encode('utf-8'))
    if (packet['format'] != REQUEST_FORMAT or packet['sha256'] != checksum or
            not hmac.compare_digest(packet['signature'], signed_hash(record['seal_key'], checksum))):
        raise invalid_file()
    return record


def materials(domain, sources):
    actions = [{k: action[k] for k in ('action_id', 'label', 'description')} for action in domain['actions']]
    labels = {a['action_id']: a['label'] for a in actions}
    rules = []
    for rule in sorted(domain['rules'], key=lambda r: r['priority']):
        refs = [{'name': sources[ref['source_id']]['name'], 'locator': ref['locator'], 'quote': ref['quote']}
                for ref in rule['source_refs']]
        rules.append({'priority': rule['priority'], 'statement': rule['statement'],
                      'when': rule['when'], 'action_label': labels[rule['action_id']], 'source_refs': refs})
    return {'workflow_title': domain['title'], 'actions': actions, 'rules': rules,
            'default_action_label': labels[domain['default_action_id']]}


def issue(service, wid, body, ctx):
    ws = service.workspace(wid, ctx)
    if set(body) != {'version', 'title', 'facts', 'initial_state'} or type(body['version']) is not int:
        raise JTError('INVALID_INPUT', 'Send the approved version, case title, facts and starting state.')
    version = body['version']
    available(ws, version)
    domain = service.domain(ws)
    validate_approved(domain)
    title = text_field(body, 'title', 160)
    case, labels = case_input(domain, body, title)
    approval, sources = evidence_for(service, ws, domain)
    pid = 'handoff_' + secrets.token_hex(20)
    seal_key = secrets.token_hex(32)
    data = {'packet_id': pid, 'version': version, 'title': title, 'field_labels': labels,
            'facts': case['facts'], 'initial_state': case['initial_state'], **materials(domain, sources)}
    payload = json.dumps(data, ensure_ascii=False, separators=(',', ':'), allow_nan=False)
    try:
        encoded = payload.encode('utf-8')
    except UnicodeEncodeError:
        raise JTError('INVALID_INPUT', 'Use valid Unicode text for the case.')
    if len(encoded) > MAX_RECORD_BYTES:
        raise JTError('INPUT_TOO_LARGE', 'The selected case and its cited instructions exceed the file limit.', 413)
    checksum = digest(encoded)
    envelope = {'format': REQUEST_FORMAT, 'payload': payload, 'sha256': checksum,
                'signature': signed_hash(seal_key, checksum)}
    record = {'workspace_id': wid, 'envelope': envelope, 'seal_key': seal_key,
              'domain_hash': digest(domain), 'approval_hash': approval['record_hash'], 'created_at': now()}
    key = fingerprint(case['facts'])
    wk, ik, pk = ('workspaces', wid), ('handoff_indexes', wid), ('handoff_packets', pid)
    fresh_key = ('fresh_checks', check_id(wid, key))
    fresh_index = ('fresh_check_indexes', wid)
    ak = ('history', approval['record_id'])
    source_keys = {('sources', wid+'-'+sid): h for sid, h in domain['source_hashes'].items()}
    case_keys = [('cases', wid+'-'+cid) for cid in ws['case_ids']]
    operation, request_hash = digest(ctx['operation']), digest(body)

    def reserve(values):
        current = values[wk]
        if not current or current['owner'] != ctx['owner']:
            raise JTError('NOT_FOUND', 'Workspace not found.', 404)
        available(current, version)
        if (current['case_ids'] != ws['case_ids'] or any(not values[k] for k in case_keys) or
                ak[1] not in current['history_ids'] or not values[ak] or
                values[ak]['record_hash'] != record['approval_hash'] or
                any(not values[k] or values[k]['version_hash'] != h for k, h in source_keys.items())):
            raise JTError('STALE', 'The approved instructions or cases changed. Review the workspace again.', 409)
        index = values[ik] or {'facts': {}, 'requests': {}}
        prior = index['requests'].get(operation)
        if prior:
            if prior['request_hash'] != request_hash:
                raise JTError('IDEMPOTENCY_CONFLICT', 'This request key was used for different content.', 409)
            return prior['packet_id']
        if values[fresh_key] or any(fingerprint(values[k]['facts']) == key for k in case_keys):
            raise JTError('FRESH_CASE_DUPLICATE', 'These facts already occur in this workspace. Use a different case.', 409)
        reserved = index['facts'].get(key)
        if reserved and reserved['version'] == version:
            if reserved['request_hash'] == request_hash:
                return reserved['packet_id']
            raise JTError('HANDOFF_RESERVED', 'A request already uses these facts in this version.', 409)
        if len(index['requests']) >= LIMIT:
            raise JTError('HANDOFF_LIMIT', 'This workspace has reached its limit of 20 issued requests.', 409)
        occupied = len((values[fresh_index] or {}).get('ids', [])) + pending_requests(index, version)
        if occupied >= LIMIT:
            raise JTError('FRESH_CHECK_LIMIT', 'The 20 check slots are saved or reserved for outstanding requests.', 409)
        if values[pk]:
            raise JTError('BUSY', 'Retry creating the request.', 409, True)
        entry = {'packet_id': pid, 'request_hash': request_hash, 'version': version}
        index['facts'][key] = entry
        index['requests'][operation] = entry
        values[pk], values[ik] = record, index
        return pid

    saved = service.repo.atomic([wk, ik, pk, fresh_key, fresh_index, ak, *source_keys, *case_keys], reserve)
    return envelope if saved == pid else stored_packet(service, wid, saved)['envelope']


def receive(service, wid, answer, ctx):
    service.workspace(wid, ctx)
    signed_fields = ('format', 'packet_id', 'request_sha256', 'signature', 'expected_action_id', 'basis')
    keys = {*signed_fields, 'answer_sha256'}
    if (set(answer) != keys or answer['format'] != ANSWER_FORMAT or
            any(not isinstance(answer[k], str) for k in keys) or
            not re.fullmatch(r'handoff_[0-9a-f]{40}', answer['packet_id']) or
            any(not re.fullmatch(r'[0-9a-f]{64}', answer[k]) for k in ('request_sha256', 'signature', 'answer_sha256'))):
        raise invalid_file()
    try:
        answer_digest = digest([answer[k] for k in signed_fields])
    except UnicodeEncodeError:
        raise invalid_file()
    if not hmac.compare_digest(answer['answer_sha256'], answer_digest):
        raise invalid_file()
    record = stored_packet(service, wid, answer['packet_id'])
    packet = record['envelope']
    if (not hmac.compare_digest(packet['sha256'], answer['request_sha256']) or
            not hmac.compare_digest(packet['signature'], answer['signature'])):
        raise invalid_file()
    data = json.loads(packet['payload'])
    if data['packet_id'] != answer['packet_id']:
        raise invalid_file()
    case = {k: data[k] for k in ('version', 'title', 'facts', 'initial_state')}
    case.update(expected_action_id=answer['expected_action_id'], basis=answer['basis'])
    handoff = {'packet_id': data['packet_id'], 'request_sha256': packet['sha256'],
               'answer_sha256': answer_digest, 'issued_at': record['created_at'], 'domain_hash': record['domain_hash'],
               'approval_hash': record['approval_hash'], 'identity_verified': False}
    return create(service, wid, case, ctx, handoff=handoff)
