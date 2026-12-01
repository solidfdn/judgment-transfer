"""Resolve the owner's exact current or finalized media bytes."""
import re
from adapters.evidence import validate_ref
from core.models import JTError, digest


def resolve_source(service, wid, sid, version_hash, record_id, approval_version, ctx):
    ws = service.workspace(wid, ctx)
    if not re.fullmatch(r'[0-9a-f]{64}', version_hash or ''):
        raise JTError('INVALID_INPUT', 'The source needs its recorded file version.')
    if record_id and approval_version is not None:
        raise JTError('INVALID_INPUT', 'Select one final record or approval version.')
    if approval_version is not None:
        if not re.fullmatch(r'\d{1,9}', approval_version):
            raise JTError('INVALID_INPUT', 'Select a saved approval version.')
        stored = service.repo.get('domains', wid + '-v' + str(int(approval_version)))
        record_id = stored.get('record_id') if stored else None
        if not record_id:
            raise JTError('NOT_FOUND', 'The saved approval version is unavailable.', 404)
    if record_id:
        if record_id not in ws.get('history_ids', []):
            raise JTError('NOT_FOUND', 'The finalized recording is unavailable in this workspace.', 404)
        record = service.repo.get('history', record_id)
        if (not record or record['workspace_id'] != wid or record['record_id'] != record_id or
                record['record_hash'] != digest({k: v for k, v in record.items() if k != 'record_hash'}) or
                record['source_hashes'].get(sid) != version_hash):
            raise JTError('STALE', 'The recording is unavailable in this finalized version.', 409)
        source = next((s for s in record['source_metadata'] if s['source_id'] == sid), None)
    else:
        if sid not in ws['source_ids'] and sid not in ws.get('case_source_ids', []):
            raise JTError('NOT_FOUND', 'The recording is unavailable in this workspace.', 404)
        source = service.source(wid, sid)
        if source.get('split') == 'holdout' and not ctx['admin']:
            raise JTError('NOT_FOUND', 'The recording is unavailable in this workspace.', 404)
    if not source or source.get('workspace_id') != wid or source['version_hash'] != version_hash:
        raise JTError('STALE', 'The cited recording version is unavailable.', 409)
    return source


def read_content(service, source):
    content = service.blobs.get(source['blob_id'])
    if digest(content) != source['version_hash']:
        raise JTError('STALE', 'The source no longer matches its recorded fingerprint.', 409)
    return content


def read(service, wid, sid, version_hash, locator, record_id=None, approval_version=None, ctx=None):
    source = resolve_source(service, wid, sid, version_hash, record_id, approval_version, ctx)
    if source['mime'] != 'video/mp4' or not str(locator or '').startswith('seconds:'):
        raise JTError('INVALID_INPUT', 'Select an MP4 recording and a cited time range.')
    validate_ref({'version_hash': version_hash, 'locator': locator, 'quote': ''}, source, service.blobs)
    return read_content(service, source), source['name']
