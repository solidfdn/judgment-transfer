"""An approved action can wait for a person without becoming the default action."""
from copy import deepcopy


def declared_action(action, fallback_id):
    if action['action_id']==fallback_id:
        return 'HOLD'
    return action.get('disposition')


def disposition(domain, action_id):
    action=next(a for a in domain['actions'] if a['action_id']==action_id)
    return declared_action(action,domain['default_action_id'])


def verify_approval(draft):
    from action_completion import verify
    verify(draft)
    if draft.get('review_dispositions') and any(
            declared_action(a,draft['domain']['default_action_id']) is None for a in draft['domain']['actions']):
        from core.models import JTError
        raise JTError('DISPOSITION_REQUIRED',
            'Choose whether each action waits for a person or can proceed. / 各対応について「人の確認を待つ」か「次へ進める」を選んでください。',422)


def edit(prior, body):
    from core.models import JTError
    domain=deepcopy(prior['domain'])
    expected={a['action_id'] for a in domain['actions']}
    mapping=body.get('dispositions')
    ja=body.get('language')=='ja'
    if (not isinstance(mapping, dict) or set(mapping)!=expected or mapping.get(domain['default_action_id'])!='HOLD' or
        any(v not in ('HOLD','PROPOSE') for v in mapping.values())):
        raise JTError('INVALID_INPUT','すべての対応を分類してください。既定の保留は「人の確認を待つ」です。' if ja
                      else 'Classify every action. The default always waits for a person.')
    before={a['action_id']:a.get('disposition') for a in domain['actions']}
    for action in domain['actions']:
        action['disposition']=mapping[action['action_id']]
    return domain,{'kind':'action_dispositions','field_id':'action_dispositions',
                   'before':before,'after':mapping.copy(),'source_refs':[]}
