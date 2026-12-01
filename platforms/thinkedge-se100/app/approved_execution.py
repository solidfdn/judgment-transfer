"""Execute only approved declarative conditions; no model or scoring labels."""
import copy
from core.models import JTError, digest, permitted, validate_domain

PROTOCOL = 'APPROVED_RULE_ENGINE_V1'


def validate_approved(domain):
    validate_domain(domain)
    if not domain['rules'] or any(not str(r.get('approved_by') or '').startswith('human:') or not r['source_refs'] for r in domain['rules']):
        raise JTError('APPROVAL_REQUIRED', 'Only conditions with recorded human approval and evidence can execute.', 409)


def decision(domain, case, state):
    validate_approved(domain)
    return decision_from_approved(domain, case, state)


def decision_from_approved(domain, case, state):
    """Evaluate a domain already validated for this immutable execution."""
    action, ids, reason = permitted(domain, {**case['facts'], **state})
    matched = [r for r in domain['rules'] if r['rule_id'] in ids]
    # Default holds cite the approved policy without claiming that a rule matched.
    refs = []; seen = set()
    default_handoff=domain.get('default_handoff')
    context = [{'source_refs':[default_handoff['source_ref']]}] if default_handoff and not matched else domain['rules']
    for rule in matched or context:
        for ref in rule['source_refs']:
            key = digest(ref)
            if key not in seen: refs.append(copy.deepcopy(ref)); seen.add(key)
    from action_disposition import disposition
    hold = disposition(domain,action)=='HOLD'
    return {'case_id': case['case_id'], 'outcome': 'HOLD' if hold else 'PROPOSE',
        'action_id': action, 'rule_ids': ids, 'source_refs': refs,
        'missing_fields': [f['field_id'] for f in domain['input_fields'] if case['facts'].get(f['field_id']) is None],
        'explanation': ' '.join(r['statement'] for r in matched) if matched else reason + ' The approved default is to hold for review.'}
