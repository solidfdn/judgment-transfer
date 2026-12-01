"""Review where a practice case ends, independent of its business disposition."""
from copy import deepcopy
from core.models import JTError,check
from action_disposition import declared_action


def nonprogress(domain):
    """If selected, the action must repeat: no effect can change the evaluated decision.

    Rules at a lower priority cannot change a previously selected action while
    all same-or-higher-priority conditions retain their truth values.
    """
    problems=[]
    rules=domain['rules']
    for a in domain['actions']:
        if a['terminal'] or declared_action(a,domain['default_action_id'])=='HOLD':
            continue
        ranks=[r['priority'] for r in rules if r['action_id']==a['action_id']]
        if not ranks:
            continue
        changed={e['field_id'] for e in a['effects']}
        tested={operand for r in rules if r['priority']<=max(ranks)
                for c in r['when']['all']+r['when']['any']
                for operand in (c['field_id'],c.get('rhs_field_id')) if operand}
        if changed.isdisjoint(tested):
            problems.append(a['action_id'])
    return problems


def verify(draft):
    if draft.get('check_action_completion') and nonprogress(draft['domain']):
        raise JTError('ACTION_CANNOT_ADVANCE',
            'Review whether this practice action ends the case. Its recorded changes cannot lead to a different decision. / この対応を続けても同じ判定が繰り返されます。案件の試行を終える箇所か、次に使う判断条件を確認してください。',422)


def prepare(prior, edit, validate):
    ja=edit.get('language')=='ja'
    def reject(en,jp):raise JTError('INVALID_INPUT',jp if ja else en)
    domain=deepcopy(prior['domain']);aid=edit.get('action_id');terminal=edit.get('terminal')
    a=next((a for a in domain['actions'] if a['action_id']==aid),None)
    if not a or type(terminal) is not bool:
        reject('Choose an action and whether its trial ends here.','対応と、そこで案件の試行を終えるかを選んでください。')
    if declared_action(a,domain['default_action_id'])=='HOLD':
        reject('A practice case already stops when it waits for a person.','人の確認を待つ対応では、その時点で案件の試行が終了します。')
    ref=edit.get('source_ref')
    check('SourceRef',ref)
    if (not ref['quote'].strip() or ref['version_hash']!=domain['source_hashes'].get(ref['source_id'])):
        reject('Choose a quoted original passage for this decision.', '試行を終える箇所または次の判断を示す原文を指定してください。')
    validate(ref)
    before=a['terminal'];a['terminal']=terminal
    return domain,{'kind':'action_completion','field_id':'action_completion:'+aid,'label':a['label'],
                   'before':before,'after':terminal,'source_refs':[deepcopy(ref)]}
