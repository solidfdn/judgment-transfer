"""Human correction of a supplemental rule's handoff, bound to its own saved explanation."""
from copy import deepcopy

from core.models import JTError, check, digest
from recorded_followup import FIELDS
from service import ident, now
from teaching_revision import stale


def occurrences(text, part):
    start = 0
    while True:
        index = text.find(part, start)
        if index < 0:
            return
        yield index
        start = index + 1


def checked_passage(text, rules, selected, ref, passage, actions):
    anchor = ref['quote']
    if (not isinstance(passage,str) or not passage.strip() or len(passage)>4000 or not anchor.strip()
            or anchor not in text or passage.splitlines()!=[passage] or not any(passage in line for line in text.splitlines())
            or anchor not in passage and passage not in anchor):
        raise JTError('INVALID_INPUT','Select one exact passage from the same explanation line and rule citation. / この条件の引用に対応する同じ説明行の原文を選んでください。')
    def ambiguous():
        return JTError('INVALID_INPUT','The quotation does not distinguish this condition’s action. Choose its specific passage. / 別の条件と区別できるよう、この対応と引継ぎが分かる箇所を選んでください。')
    labels = {a['action_id']:a['label'] for a in actions}
    action_name = labels[selected['action_id']]
    narrower = passage != anchor and passage in anchor
    extension = passage != anchor and anchor in passage
    if narrower:
        # A model may cite the entire multi-branch answer. A person may narrow
        # it only to an original passage explicitly naming this action or condition.
        if action_name not in passage and selected['statement'] not in passage:
            raise ambiguous()
        if text.count(passage)!=1:
            raise ambiguous()
    if extension and text.count(anchor)!=1:
        raise ambiguous()
    left = text.index(passage)
    right = left + len(passage)
    anchor_left = text.index(anchor)
    anchor_right = anchor_left + len(anchor)
    for other in rules:
        if other['rule_id']==selected['rule_id']:
            continue
        other_label = labels[other['action_id']]
        if other_label!=action_name and other_label in passage and other_label not in action_name:
            raise ambiguous()
        for cited in other['source_refs']:
            if not all(cited.get(k)==ref.get(k) for k in ('source_id','version_hash','locator')):
                continue
            other_text = cited.get('quote')
            if not other_text:
                continue
            # A citation covering several lines does not exclusively identify
            # one of them. For shared-action branches, require the actual rule's
            # wording when both broad citations cover the same selected passage.
            if passage in other_text:
                if other['action_id']==selected['action_id'] and other['when']!=selected['when'] and selected['statement'] not in passage:
                    raise ambiguous()
                continue
            for start in occurrences(text, other_text):
                end = start + len(other_text)
                overlaps = max(left,start)<min(right,end)
                extends_other = max(left,start)<min(anchor_left,end) or max(anchor_right,start)<min(right,end)
                if overlaps and (not extension or extends_other):
                    raise ambiguous()


def revise(service, tid, body, ctx):
    expected = {'question_id','rule_id','source_index','quote',*FIELDS}
    if not isinstance(body,dict) or set(body)-{'language'}!=expected or body.get('language','en') not in ('en','ja'):
        raise JTError('INVALID_INPUT','Select one rule citation and enter both handoff fields. / 一つの条件の引用を選び、次の対応と担当を入力してください。')
    parent = service.owned('teachings',tid,ctx)
    wid, old = parent['workspace_id'], parent['teaching']
    ws = service.workspace(wid,ctx)
    if (parent.get('review_withdrawn_at') or parent.get('superseded_by') or old['approval_state']!='DRAFT'
            or body['question_id']!=old['question_id'] or old['base_domain_version']!=ws['version']
            or ws['status']!='READY' or ws['frozen'] or tid not in ws['teaching_ids']):
        raise stale()
    question = service.owned('questions',old['question_id'],ctx)
    affected = question['question']['affected_dev_case_ids']
    if (question['workspace_id']!=wid or question['base_version']!=ws['version'] or not affected or
            old['question_id'] not in ws['question_ids'] or not set(affected).issubset(ws['case_ids'])):
        raise stale()
    source = service.source(wid,parent['source_id'])
    text = old['human_text']
    if (source.get('workspace_id')!=wid or not source.get('human') or source.get('mime')!='text/plain'
            or source['version_hash']!=digest(text.encode()) or service.blobs.get(source['blob_id'])!=text.encode()):
        raise stale()
    new = deepcopy(old)
    rules = new['proposed_rules']
    rule = next((r for r in rules if r['rule_id']==body['rule_id']),None)
    i = body['source_index']
    if not rule or type(i) is not int or not 0<=i<len(rule['source_refs']):
        raise JTError('INVALID_INPUT','Choose an existing condition and citation. / この条件案の条件と引用を選んでください。')
    ref = rule['source_refs'][i]
    if (ref.get('source_id')!=source['source_id'] or ref.get('version_hash')!=source['version_hash']
            or ref.get('locator')!='human:1'):
        raise JTError('INVALID_INPUT','Choose a citation from the explanation saved for this question. / この質問に保存された担当者説明の引用を選んでください。')
    passage = body['quote']
    checked_passage(text,rules,rule,ref,passage,service.domain(ws)['actions'])
    before = {field:rule.get(field) for field in FIELDS}
    for field,limit in zip(FIELDS,(480,160)):
        raw = body[field]
        if not isinstance(raw,str) or len(raw)>limit or raw.strip() and raw.strip() not in passage:
            raise JTError('INVALID_INPUT','Copy each value from the selected passage, or leave it empty. / 次の対応・担当は選んだ原文からそのまま入力するか空欄にしてください。')
        if raw.strip():
            rule[field]=raw.strip()
        else:
            rule.pop(field,None)
    after = {field:rule.get(field) for field in FIELDS}
    if before==after and passage==ref['quote']:
        raise JTError('INVALID_INPUT','Change the handoff or its quotation before saving. / 次の対応・担当または引用を修正してください。')
    ref['quote']=passage
    check('SourceRef',ref)
    new_id = ident('teaching',ctx,'handoff/'+tid)
    new['teaching_id']=new_id
    check('Teaching',new)
    stamp=now()
    correction={'kind':'followup','field_id':'followup/'+rule['rule_id'],'statement':rule['statement'],
                'before':before,'after':after,'source_refs':[deepcopy(ref)],'question_id':old['question_id'],
                'affected_dev_case_ids':deepcopy(affected)}
    child={k:deepcopy(v) for k,v in parent.items() if k not in ('created_at','teaching','guided_corrections')}
    child.update(teaching=new,created_at=stamp,replaces_teaching_id=tid,
                 guided_corrections={**deepcopy(parent.get('guided_corrections',{})),correction['field_id']:correction})
    wk,pk,ck=('workspaces',wid),('teachings',tid),('teachings',new_id)
    sk,qk=('sources',wid+'-'+source['source_id']),('questions',old['question_id'])
    pending=ws.get('pending_approval_id')
    rk=('approval_requests',pending) if pending else None
    def commit(values):
        live,p=values[wk],values[pk]
        if (not live or live['owner']!=ctx['owner'] or live['status']!='READY' or live['frozen'] or live['version']!=ws['version']
                or tid not in live['teaching_ids'] or live.get('pending_approval_id')!=pending or p!=parent
                or values[ck] or values[qk]!=question or values[sk]!=source or not set(affected).issubset(live['case_ids'])):
            raise stale()
        p.update(review_withdrawn_at=stamp,superseded_by=new_id)
        if rk and (values[rk] or {}).get('kind')=='teaching' and values[rk]['target']==tid:
            live.pop('pending_approval_id',None)
        live['teaching_ids'].append(new_id)
        values[ck]=child
        return child
    return service.repo.atomic([wk,pk,ck,sk,qk]+([rk] if rk else []),commit)
