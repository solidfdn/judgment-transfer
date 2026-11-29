"""Recover an approved practice test that cannot reach its handoff or completion."""
from copy import deepcopy

from core.models import JTError, digest


def materials_match(ws, domain, repair):
    current = set(ws['source_ids'])
    approved = set(domain['source_hashes'])
    if not repair:
        return current == approved
    return current <= approved and (approved - current).issubset(ws['human_source_ids'])


def materials(service, ws, domain):
    if (not materials_match(ws, domain, True)
            or service.domain(ws)['source_hashes'] != domain['source_hashes']):
        raise JTError('STALE', 'The evidence for the approved conditions has changed.', 409)
    return [service.source(ws['workspace_id'], sid) for sid in domain['source_hashes']]


def failed_baseline(service, ws, run_id, ctx):
    if not isinstance(run_id, str) or not run_id:
        raise JTError('INVALID_INPUT', 'Choose a saved practice test.')
    view = service.run_view(run_id, ctx)
    run = view['run']
    if (run['workspace_id'] != ws['workspace_id'] or ws['status'] != 'READY' or ws['frozen']
            or run['arm'] != 'C_JT_RULES' or run['split'] != 'dev' or run['repeats'] != 1
            or not (run.get('baseline_run_id') or run['domain']['version'] == 0
                    or run.get('restart_of_run_id') or run.get('practice_role') == 'baseline')
            or view['metrics']['stale'] or not any(
                 t['status'] == 'FAILED' and t.get('error', {}).get('code') in ('DECISION_CYCLE', 'STEP_LIMIT') for t in view['tasks'])):
        raise JTError('INVALID_INPUT', 'Choose a stopped practice test in this editable workspace.')
    return run


def draft(service, ws, body, ctx):
    previous = failed_baseline(service, ws, body['repair_baseline_run_id'], ctx)
    if (set(body) != {'workspace_id', 'repair_baseline_run_id'} or ws['version'] != previous['domain']['version']
            or digest(service.domain(ws)) != previous['domain_hash']):
        raise JTError('VERSION_CONFLICT', 'The starting approval has changed. Open its current record.', 409)
    current = service.repo.get('drafts', ws['draft_id']) if ws.get('draft_id') else None
    if current and current['base_version'] == ws['version']:
        raise JTError('VERSION_CONFLICT', 'A draft is already under review. Open the current draft.', 409)
    return deepcopy(previous['domain'])


def cases(service, body, ctx, ws, domain, arm, split):
    previous = failed_baseline(service, ws, body['restart_of_run_id'], ctx)
    repair = ws.get('baseline_repair') or {}
    if (previous.get('baseline_run_id') or arm != 'C_JT_RULES' or split != 'dev' or body.get('repeats', 1) != 1 or 'baseline_run_id' in body
            or repair.get('run_id') != previous['run_id'] or repair.get('version') != ws['version']
            or domain['version'] != ws['version'] or domain['version'] <= previous['domain']['version']):
        raise JTError('APPROVAL_REQUIRED', 'Approve the correction for this starting test before restarting.', 409)
    ids = previous['case_ids']
    if 'case_ids' in body and body['case_ids'] != ids:
        raise JTError('INVALID_INPUT', 'Use the same cases in their original order.')
    if digest([service.case(ws['workspace_id'], cid) for cid in ids]) != previous['dataset_hash']:
        raise JTError('STALE', 'The saved cases or starting states have changed.', 409)
    return ids
