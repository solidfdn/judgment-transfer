"""Owner-entered progress after a recorded case attempt. Kept outside all run snapshots."""
from core.models import JTError, digest
from service import now

LIMIT = 20
FINAL = {'COMPLETED', 'CANCELLED', 'FAILED'}


def target(service, rid, tid, ctx):
    run = service.owned('runs', rid, ctx)
    if tid not in run['task_ids']:
        raise JTError('NOT_FOUND', 'Case attempt not found.', 404)
    task = service.repo.get('tasks', tid)
    if not task or task['run_id'] != rid or task['workspace_id'] != run['workspace_id']:
        raise JTError('NOT_FOUND', 'Case attempt not found.', 404)
    return run, task


def public(record):
    return [{key: value for key, value in item.items() if key != 'request_id'}
            for item in record.get('entries', [])]


def read(service, rid, tid, ctx):
    _, task = target(service, rid, tid, ctx)
    record = service.repo.get('case_followups', tid) or {}
    return {'entries': public(record), 'limit': LIMIT, 'case_id': task['case_id']}


def append(service, rid, tid, body, ctx):
    run, task = target(service, rid, tid, ctx)
    if task['status'] not in FINAL:
        raise JTError('RESULT_PENDING', 'A final case result is required before adding a follow-up.', 409)
    if set(body) != {'author', 'note', 'next_owner'}:
        raise JTError('INVALID_INPUT', 'Enter the author, note and next owner fields.')
    fields = {}
    for name, limit in [('author', 120), ('note', 2000), ('next_owner', 120)]:
        value = body[name]
        if not isinstance(value, str) or len(value.strip()) > limit or (name != 'next_owner' and not value.strip()):
            raise JTError('INVALID_INPUT', 'Check the name, follow-up note and next owner.')
        fields[name] = value.strip()
    request_id = digest([ctx['owner'], ctx['operation']])
    entry = {**fields, 'request_id': request_id, 'recorded_at': now()}
    key = ('case_followups', tid)

    def commit(values):
        record = values[key] or {'workspace_id': run['workspace_id'], 'run_id': rid,
                                 'task_id': tid, 'case_id': task['case_id'], 'entries': []}
        for previous in record['entries']:
            if previous['request_id'] == request_id:
                if any(previous[name] != value for name, value in fields.items()):
                    raise JTError('IDEMPOTENCY_CONFLICT', 'This request key was used for different content.', 409)
                return {'entries': public(record), 'limit': LIMIT, 'case_id': record['case_id']}
        if len(record['entries']) >= LIMIT:
            raise JTError('FOLLOWUP_LIMIT', 'This case attempt already has 20 follow-up entries.', 409)
        record['entries'].append(entry)
        values[key] = record
        return {'entries': public(record), 'limit': LIMIT, 'case_id': record['case_id']}

    return service.repo.atomic([key], commit)
