"""Revise one input on the current unapproved draft, retaining its evidence."""
import copy
from core.models import JTError, check, digest


def prepare(prior, edit, validate_ref, allow_split):
    domain = copy.deepcopy(prior['domain'])
    ja = edit.get('language') == 'ja'

    def reject(en, jp):
        raise JTError('INVALID_INPUT', jp if ja else en)

    def words(key, limit):
        value = edit.get(key)
        if not isinstance(value, str) or not 0 < len(value.strip()) <= limit:
            reject('Check the input name and description.', '項目名と読み取る内容を確認してください。')
        return value.strip()

    if edit.get('kind') == 'action_completion':
        from action_completion import prepare as edit_action_completion
        return edit_action_completion(prior,edit,validate_ref)
    if edit.get('kind') == 'action_dispositions':
        from action_disposition import edit as prepare_dispositions
        return prepare_dispositions(prior,edit)
    if edit.get('kind') == 'default_handoff':
        from default_handoff import prepare as prepare_default_handoff
        return prepare_default_handoff(prior,edit,validate_ref)
    if edit.get('kind') == 'followup':
        from followup_edit import prepare as prepare_handoff
        return prepare_handoff(prior, edit, validate_ref)
    if edit.get('kind') == 'add':
        import unicodedata
        if prior['base_version'] != -1 or not allow_split:
            reject('Inputs can be added only to the first unapproved draft, before cases are saved.', '入力項目を追加できるのは、案件を保存する前の最初の未承認の条件案です。')
        label = words('label',180)
        desc = words('description',1200)
        kind = edit.get('type')
        if kind not in ('boolean', 'number', 'string'):
            reject('Choose a value type for the new input.', '追加する項目の値の種類を選択してください。')
        refs = edit.get('source_refs')
        if not isinstance(refs,list) or len(refs) != 1:
            reject('Choose the recorded field’s source passage.', '入力項目の記載がある箇所を指定してください。')
        ref = refs[0]
        check('SourceRef',ref)
        if domain['source_hashes'].get(ref['source_id']) != ref['version_hash'] or label not in ref['quote']:
            reject('Use the field name as written in the original source passage.', '元資料の項目名を、引用箇所に書かれたとおりに入力してください。')
        validate_ref(ref)
        def canonical(name):
            return ''.join(unicodedata.normalize('NFKC',name).casefold().split())
        key = 'input_'+digest([domain['domain_id'],canonical(label)])[:20]
        all_fields = domain['input_fields'] + domain['state_fields']
        if any(f['field_id']==key or canonical(label)==canonical(f['label']) for f in all_fields):
            reject('This input is already listed.', '同じ項目名が既に登録されています。')
        field = {'field_id':key,'label':label,'description':desc,'type':kind,'required':False}
        domain['input_fields'].append(field)
        return domain, {'kind':'add','field_id':key,'before':None,'after':[copy.deepcopy(field)],'source_refs':[copy.deepcopy(ref)]}
    fid = edit.get('field_id')
    old = next((f for f in domain['input_fields'] if f['field_id'] == fid), None)
    if old is None:
        reject('This input is missing from the draft.', 'この条件案には該当する入力項目がありません。')
    refs = edit.get('source_refs')
    if not isinstance(refs, list) or not 1 <= len(refs) <= 2:
        reject('Select the original source passage.', '修正の根拠になる原文を選んでください。')
    for ref in refs:
        check('SourceRef', ref)
        if domain['source_hashes'].get(ref['source_id']) != ref['version_hash']:
            reject('The cited material changed. Reopen the current draft.', '引用元が更新されました。現在の条件案を開き直してください。')
        validate_ref(ref)
    record = {'kind': edit.get('kind'), 'field_id': fid, 'before': copy.deepcopy(old), 'source_refs': refs}
    if edit.get('kind') == 'describe':
        old.update(label=words('label', 180), description=words('description', 1200))
        if old == record['before']:
            reject('Change the input name or description first.', '項目名または読み取る内容を修正してください。')
        record['after'] = [copy.deepcopy(old)]
        return domain, record
    if edit.get('kind') != 'compare' or old['type'] != 'boolean' or not allow_split:
        reject('A saved case or an incompatible input prevents this change. Edit the description or start a new workflow.', '既存案件がある場合、または真偽値以外の項目は分割できません。説明を直すか、新しい業務で試してください。')
    if edit.get('true_means') not in ('equal','different'):
        reject('Specify when the original input is yes.', '元の項目が「はい」になるのは一致時か不一致時かを指定してください。')
    record['true_means'] = edit['true_means']
    labels = [words('left_label', 180), words('right_label', 180)]
    if labels[0] == labels[1] or any(not any(x in r['quote'] for r in refs) for x in labels):
        reject('Use two distinct names quoted in the evidence.', '元資料にある異なる二つの項目名を、そのまま入力してください。')
    conditions = [c for rule in domain['rules'] for group in ('all','any') for c in rule['when'][group]
                  if c['field_id'] == fid or c.get('rhs_field_id') == fid]
    if not conditions or any(c['field_id'] != fid or c['operator'] not in ('eq','ne') or type(c.get('value')) is not bool for c in conditions):
        reject('This rule uses the input in a different way. Add the clarification to the materials and draft the conditions again.', 'この条件では単純な一致・不一致以外にも項目を使っています。「資料と担当者の説明」に補足を加え、条件案を作り直してください。')
    prefix = 'read_' + digest([domain['domain_id'],fid])[:16]
    ids = [prefix+'_a', prefix+'_b']
    if any(f['field_id'] in ids for f in domain['input_fields'] + domain['state_fields']):
        reject('Two separate inputs already exist. Reopen the draft.', '分割後の項目が既に存在します。条件案を開き直してください。')
    fields = [{**old,'field_id':key,'label':label,'description':label,'type':'string'} for key,label in zip(ids,labels)]
    i = domain['input_fields'].index(old)
    domain['input_fields'][i:i+1] = fields
    for c in conditions:
        outcome = (c['operator'] == 'eq') == c.pop('value')
        equal = outcome == (edit['true_means'] == 'equal')
        c.update(field_id=ids[0], operator='eq' if equal else 'ne', rhs_field_id=ids[1])
    record['after'] = fields
    return domain, record
