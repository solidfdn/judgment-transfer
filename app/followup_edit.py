"""Correct a proposed handoff using the pending rule and its cited source."""
from copy import deepcopy
from core.models import JTError
from recorded_followup import FIELDS, linked


def prepare(prior, edit, validate_ref):
    ja = edit.get('language') == 'ja'
    def reject(en, jp):
        raise JTError('INVALID_INPUT', jp if ja else en)
    domain = deepcopy(prior['domain'])
    rule = next((r for r in domain['rules'] if r['rule_id']==edit.get('rule_id')), None)
    if rule is None:
        reject('Reopen the selected condition.', '対象の条件を開き直してください。')
    refs = rule['source_refs']
    before = {k:rule.get(k) for k in FIELDS}
    ordinal = edit.get('source_index')
    if type(ordinal) is not int or not 0 <= ordinal < len(refs):
        reject('Choose a cited passage.', 'この条件が引用した原文を選んでください。')
    ref = refs[ordinal]
    passage = edit.get('quote')
    if (not isinstance(passage, str) or not ref['quote'].strip() or len(passage)>4000 or
        ref['quote'] not in passage or domain['source_hashes'].get(ref['source_id'])!=ref['version_hash']):
        reject('Keep the cited wording when extending this passage.', '元の引用を含めて、同じ記載箇所の原文を入力してください。')
    ref['quote'] = passage
    validate_ref(ref)
    for key,limit in zip(FIELDS,(480,160)):
        raw=edit.get(key)
        if not isinstance(raw,str) or len(raw)>limit:
            reject('Check the length of the handoff fields.', '次の対応と担当欄の文字数を確認してください。')
        value=raw.strip()
        if value:
            if not linked(value, refs):
                reject('Copy the step or responsible party from a passage cited by this condition.',
                       '次の対応・担当は、この条件が引用した原文からそのまま入力してください。')
            rule[key]=value
        else:
            rule.pop(key,None)
    after={k:rule.get(k) for k in FIELDS}
    if before == after:
        reject('Change the proposed handoff before saving.', '次の対応または担当を修正してから保存してください。')
    return domain, {'kind':'followup','field_id':'followup/'+rule['rule_id'],'statement':rule['statement'],
                    'before':before,'after':after,'source_refs':deepcopy(refs)}
