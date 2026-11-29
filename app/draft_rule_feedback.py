"""Carry a generated proposal's exact structural failure into one user-requested retry."""
import copy
from core.models import digest


def context(workspace, goal, sources):
    return digest([workspace['workspace_id'],workspace['version'],goal,workspace.get('draft_id'),
                   workspace.get('extraction',{}).get('trace_id'),
                   sorted((item['source_id'],item['version_hash']) for item in sources)])


def read(workspace, key):
    prior=workspace.get('model_rule_retry',{})
    return copy.deepcopy(prior['feedback']) if prior.get('context')==key else None


def record(service, ws, key, trace, issue, rule_id, action_id, domain):
    wk=('workspaces',ws['workspace_id'])
    feedback={'reason':issue,'rejected_rule_id':rule_id,'proposed_action_id':action_id,
              'declared_action_ids':[a['action_id'] for a in domain['actions']],
              'declared_input_ids':[f['field_id'] for f in domain['input_fields']]}
    def save(values):
        current=values[wk]
        if (current['version']==ws['version'] and not current['frozen'] and current['source_ids']==ws['source_ids']
                and current.get('draft_id')==ws.get('draft_id') and current.get('extraction')==ws.get('extraction')):
            current['model_rule_retry']={'context':key,'trace_id':trace['trace_id'],'feedback':feedback}
    service.repo.atomic([wk],save)
