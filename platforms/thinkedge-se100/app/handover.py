"""Read the owner's version-bound approval and the decisions committed in one practice run."""
from approved_execution import PROTOCOL
from core.models import JTError, digest


def unavailable(message):
    return JTError('HANDOVER_UNAVAILABLE', message, 409)


def approval_for(service, run, workspace):
    domain = run['domain']
    version_key = workspace['workspace_id'] + '-v' + str(domain['version'])
    version = service.repo.get('domains', version_key)
    if not version or version.get('record_id') not in workspace.get('history_ids', []):
        raise unavailable('The original approval record is unavailable.')
    record = service.repo.get('history', version['record_id'])
    if (not record or record['workspace_id'] != workspace['workspace_id']
            or record['record_id'] != version['record_id']
            or record['kind'] not in ('workflow_approval', 'teaching_approval', 'workflow_reuse')
            or record['recorded_at'] != version['approved_at']
            or record['reviewer_name'] != version['reviewer_name']
            or not record['reviewer_name'] or not record['recorded_at']):
        raise unavailable('The saved approval does not match this practice run.')
    if (digest({k: v for k, v in record.items() if k != 'record_hash'}) != record['record_hash']
            or digest(domain) != run['domain_hash'] or version['domain'] != domain
            or record['snapshot'].get('domain') != domain
            or record['source_hashes'] != domain['source_hashes']
            or run['source_hashes'] != record['source_hashes']):
        raise unavailable('The approval, original source versions and practice run do not match.')
    return record


def recorded_cases(service, run, actions, rule_ids):
    cases = []
    for task_id in run['task_ids']:
        task = service.repo.get('tasks', task_id)
        if (not task or task.get('workspace_id') != run['workspace_id']
                or task.get('run_id') != run['run_id'] or task.get('task_id') != task_id
                or task['status'] != 'COMPLETED' or not task['receipt_ids']):
            raise unavailable('Each case must have a completed practice result and a saved receipt.')
        steps = []
        previous_state = None
        for receipt_id in task['receipt_ids']:
            receipt = service.repo.get('receipts', receipt_id)
            if (not receipt or receipt['receipt_id'] != receipt_id or receipt['task_id'] != task_id
                    or receipt['run_id'] != run['run_id'] or receipt['case_id'] != task['case_id']
                    or receipt['domain_hash'] != run['domain_hash'] or receipt['action_id'] not in actions
                    or not set(receipt['rule_ids']).issubset(rule_ids)
                    or (steps and receipt['before_state'] != previous_state)):
                raise unavailable('A practice receipt does not match its case and workflow version.')
            previous_state = receipt['after_state']
            steps.append({'action_id': receipt['action_id'], 'action_label': actions[receipt['action_id']]['label'],
                          'rule_ids': receipt['rule_ids'], 'receipt_id': receipt_id})
        final = steps[-1]
        if (task['decision']['action_id'] != final['action_id'] or task['decision']['rule_ids'] != final['rule_ids']
                or task['state'] != previous_state):
            raise unavailable('A saved case result does not match its final practice receipt.')
        cases.append({'case_id': task['case_id'], 'task_id': task_id, 'repeat': task['repeat'],
                      'steps': steps, **final})
    return cases


def reference(service, run_id, ctx):
    run = service.owned('runs', run_id, ctx)
    workspace = service.workspace(run['workspace_id'], ctx)
    if (run.get('execution_protocol') != PROTOCOL or run['arm'] != 'C_JT_RULES'
            or run['split'] != 'dev' or run['cancelled'] or not run['task_ids']):
        raise unavailable('Open a completed practice run made with approved conditions.')
    approval = approval_for(service, run, workspace)
    domain = run['domain']
    sources = []
    for source in approval['source_metadata']:
        sid = source['source_id']
        if (source.get('workspace_id') != run['workspace_id']
                or source['version_hash'] != domain['source_hashes'].get(sid)):
            raise unavailable('One of the original source references does not match this approval.')
        current = service.repo.get('sources', run['workspace_id'] + '-' + sid)
        sources.append({'source_id': sid, 'name': source['name'], 'version_hash': source['version_hash'],
                        'current_matches': bool(current and current['version_hash'] == source['version_hash'])})
    if {s['source_id'] for s in sources} != set(domain['source_hashes']):
        raise unavailable('The source list for this approval is incomplete.')
    currency = 'current' if workspace['version'] == domain['version'] else 'superseded'
    if (workspace['status'] == 'STALE' or not service.matches_approved_materials(
            workspace, domain['source_hashes'], allow_earlier_notes=currency == 'superseded')):
        currency = 'source_changed'

    actions = {a['action_id']: {k:a[k] for k in ('action_id','label','description','disposition') if k in a} for a in domain['actions']}
    rules = []
    for rule in sorted(domain['rules'], key=lambda r: r['priority']):
        refs = rule['source_refs']
        if not refs or any(domain['source_hashes'].get(r['source_id']) != r['version_hash'] for r in refs):
            raise unavailable('A cited rule cannot be tied to its approved source version.')
        rules.append({**{k: rule[k] for k in ('rule_id', 'priority', 'statement', 'when', 'action_id')},
                      'action_label': actions[rule['action_id']]['label'],
                      'source_refs': [{k: r[k] for k in ('source_id', 'version_hash', 'locator', 'quote')} for r in refs]})

    cases = recorded_cases(service, run, actions, {r['rule_id'] for r in rules})
    return {'run_id': run_id, 'workspace_id': run['workspace_id'], 'mode': run['mode'],
            'title': domain['title'], 'goal': domain['goal'], 'version': domain['version'], 'currency': currency,
            'approval': {'reviewer_name': approval['reviewer_name'], 'approved_at': approval['recorded_at'],
                         'record_id': approval['record_id']},
            'fields': [{k: f[k] for k in ('field_id', 'label')} for f in domain['input_fields'] + domain['state_fields']],
            'sources': sources, 'rules': rules, 'actions': list(actions.values()),
            'default_action_id': domain['default_action_id'], 'cases': cases,
            'limitations': ['Case results show the final recorded action in this practice run.',
                            'A handover to a new person requires a separate independent trial.']}
