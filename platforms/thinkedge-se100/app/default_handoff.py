"""Verified follow-up explicitly approved for every unmatched default hold."""
from copy import deepcopy
from urllib.parse import quote
from core.models import JTError, digest
from recorded_followup import FIELDS, from_rules, linked


def validate(domain, source_check=None):
    item=domain.get('default_handoff')
    if not item:
        return
    ref=item['source_ref']
    if (ref['version_hash']!=domain['source_hashes'].get(ref['source_id']) or
        not any(item.get(k) for k in FIELDS) or any(k in item and not linked(item[k],[ref]) for k in FIELDS)):
        raise JTError('INVALID_INPUT','Default-hold follow-up must be quoted in its own approved source.')
    if source_check:source_check(ref)


def check_original(service, workspace_id, ref):
    src=service.source(workspace_id,ref['source_id'])
    if (not src or src.get('workspace_id')!=workspace_id or src.get('version_hash')!=ref['version_hash'] or
        digest(service.blobs.get(src['blob_id']))!=ref['version_hash']):
        raise JTError('INVALID_EVIDENCE','The source bytes no longer match the approved original.',409)
    service.source_check(workspace_id,ref)


def resolve(decision, domain, source_metadata, approval_id, validate_ref):
    if (decision.get('outcome')!='HOLD' or decision.get('rule_ids')!=[] or
        decision.get('action_id')!=domain['default_action_id'] or not approval_id or not domain.get('default_handoff')):
        return {}
    item=domain['default_handoff']
    ref=item['source_ref']
    if ref not in decision.get('source_refs',[]):return {}
    src=source_metadata.get(ref['source_id'])
    if (not src or src.get('source_id')!=ref['source_id'] or not src.get('name') or
        src['version_hash']!=ref['version_hash'] or domain['source_hashes'].get(ref['source_id'])!=ref['version_hash']):
        return {}
    try:
        validate_ref(ref)
    except JTError:
        return {}
    checked={**ref,'name':src['name'],'role':'approved_default_followup',
             'href':'/api/v1/history/'+quote(approval_id,safe='')+'/sources/'+quote(ref['source_id'],safe='')}
    return from_rules([{**item,'source_refs':[ref]}],[checked])


def prepare(prior, edit, validate_ref):
    domain=deepcopy(prior['domain'])
    before=domain.get('default_handoff') or {}
    ref=edit.get('source_ref')
    ja=edit.get('language')=='ja'
    def reject(en,jp): raise JTError('INVALID_INPUT',jp if ja else en)
    after={k:v.strip() for k,m in zip(FIELDS,(480,160)) if isinstance(v:=edit.get(k),str) and v.strip() and len(v.strip())<=m}
    if any(not isinstance(edit.get(k),str) or len(edit[k].strip())>lim for k,lim in zip(FIELDS,(480,160))):
        reject('Check the handoff values.','引継ぎ内容の文字数を確認してください。')
    if after:
        from core.models import check
        check('SourceRef',ref)
        if edit.get('applies_to_all_default_holds') is not True:
            reject('Confirm that the source applies to every unmatched hold.','すべての既定の保留に適用する手順であることを確認してください。')
        domain['default_handoff']={**after,'source_ref':ref}
        validate(domain,validate_ref)
    else:
        domain.pop('default_handoff',None)
    next_value=domain.get('default_handoff') or {}
    if before==next_value:reject('Change the handoff before saving.','引継ぎ内容を変更してから保存してください。')
    return domain,{'kind':'followup','field_id':'default_handoff','statement':'Default hold / 既定の保留',
                   'before':{k:before.get(k) for k in FIELDS},'after':{k:next_value.get(k) for k in FIELDS},
                   'source_refs':[x['source_ref'] for x in [next_value or before] if x]}
