"""Collect the saved evidence used by the comparison question endpoint."""
from functools import lru_cache
import json
from pathlib import Path
from urllib.parse import quote, urlencode

import comparison
from adapters.citations import resolve_reference
from approved_execution import PROTOCOL
from case_aliases import names as case_names, upload_identity
from default_handoff import check_original, resolve as default_followup
from recorded_followup import from_rules
from comparison_answer import answer as ask, local as localized, render_value
from core.models import JTError, digest
from expense_demo import EXPENSE_RECORD_FIELDS
from expense_demo_replay import FIXTURE, archived_expense, revised_record
from handover import approval_for

EXPENSE_FIELDS = {
    'claimant_name':('Claimant','申請者'), 'receipt_addressed_to':('Receipt addressee','領収書の宛名'),
    'guest_name':('Hotel guest','宿泊者'), 'claimed_amount':('Claimed amount (USD)','申請額（米ドル）'),
    'receipt_employee_paid_amount':('Employee-paid amount (USD)','本人支払額（米ドル）'),
    'receipt_payment_status':('Employee payment status','本人の支払状況'),
    'approved_start_date':('Approved stay start date','承認済みの宿泊開始日'),
    'approved_end_date':('Approved stay end date','承認済みの宿泊終了日'),
    'actual_start_date':('Actual stay start date','実際の宿泊開始日'),
    'actual_end_date':('Actual stay end date','実際の宿泊終了日'),
}
EXPENSE_DOCUMENT_FIELDS = {
    'attachment':('Attachment','添付資料'), 'receipt':('Hotel receipt','宿泊費の領収書'),
    'booking_price':('Booking price (USD)','予約金額（米ドル）'),
}
EXPENSE_PDF_DIR = Path(__file__).parent / 'web' / 'samples' / 'receipts'
EXPENSE_ACTIONS = {
    'ready_for_approval':('Document check complete','書類確認完了'),
    'hold_case':('On hold','保留'), 'return_for_correction':('Returned for correction','修正のため差し戻し'),
}
# Display translations for exact registered labels. Custom fields retain their owner's original label.
JA_LABELS = {'hold case':'保留','route approval':'承認担当へ回す','route high':'優先対応へ',
             'route standard':'通常対応へ','supplier verified':'取引先の確認','delivery verified':'納品の確認',
             'number repeated':'請求書番号の重複','staged agreement':'有効な分割請求の取り決め',
             'distinct delivery':'異なる納品記録','verified':'事実確認済み','interrupted':'業務の中断',
             'affected users':'影響を受けた人数','time critical':'期限のある業務が停止',
             'hours to deadline':'期限までの時間','workaround':'代替手段'}


def public_record(repo, *, on_device=False):
    if on_device:
        return archived_expense()
    record = repo.get('public_demo', 'expense_receipt139')
    if (not record or record.get('scenario_id') != 'PERSONAL_RECEIPT_139'
            or record.get('kind') != 'RECORDED_LIVE_EXECUTION' or record.get('execution_protocol') != PROTOCOL):
        raise JTError('COMPARISON_UNAVAILABLE','The published comparison is unavailable.',409)
    for field in ('source','human_text'):
        expected = record['source_hash' if field=='source' else 'human_hash']
        if digest(record[field].encode()) != expected:
            raise JTError('INVALID_EVIDENCE','The published source version could not be verified.',409)
    return record


def source_href(version, language, line=1):
    return '/api/v1/demo/expense/sources/'+version+'?'+urlencode({'lang':language,'line':line})+'#passage'


def public_approval(repo, record, language, *, on_device=False):
    if on_device:
        # The public walkthrough records the signed approval to the minute.
        return {'name':record['reviewer_name'], 'version':record['approval_version'],
                'at':'2026-10-16T06:20+00:00', 'href':source_href(record['human_hash'],language)}
    run = repo.get('runs',record['after_run_id']) or {}
    wid = run.get('workspace_id')
    if not wid or run.get('domain',{}).get('version') != record['approval_version']:
        return {}
    ver = repo.get('domains',wid+'-v'+str(record['approval_version'])) or {}
    rec = repo.get('history',ver['record_id']) if ver.get('record_id') else None
    if (not rec or rec.get('workspace_id') != wid or rec.get('record_id') != ver['record_id']
            or rec.get('kind') not in ('teaching_approval','workflow_approval','workflow_reuse')
            or digest({k:v for k,v in rec.items() if k!='record_hash'}) != rec.get('record_hash')
            or rec.get('snapshot',{}).get('domain') != run['domain'] or ver.get('domain') != run['domain']
            or digest(run['domain']) != run.get('domain_hash')
            or record['human_hash'] not in rec.get('source_hashes',{}).values()
            or ver.get('approved_at') != rec.get('recorded_at')
            or not rec.get('reviewer_name') or ver.get('reviewer_name') != rec['reviewer_name']
            or rec['reviewer_name'] != record['reviewer_name']):
        return {}
    return {'name':rec['reviewer_name'], 'version':record['approval_version'], 'at':rec['recorded_at'],
            'href':source_href(record['human_hash'],language)}


@lru_cache(maxsize=1)
def public_receipt_documents():
    records = json.loads((FIXTURE / 'case_documents.json').read_text())['documents']
    return {record['case_id']: record for record in records}


@lru_cache(maxsize=8)
def matches_published_pdf(filename, version_hash):
    path = EXPENSE_PDF_DIR / filename
    return path.is_file() and digest(path.read_bytes()) == version_hash


def document_citation(filename, version_hash, locator, original, name):
    return {'name':name, 'role':'case_document', 'version_hash':version_hash, 'locator':locator,
            'quote':original, 'href':'/assets/samples/receipts/'+quote(filename,safe='')+'#page='+locator.split(':',1)[1]}


def public_comparison(repo, language, *, on_device=False):
    record=public_record(repo, on_device=on_device)
    items=[c for c in record['cases'] if c['split']=='dev' and c['before'] is not None
           and c['run_id']==record['after_run_id']]
    if len(items)!=4 or len({c['id'] for c in items})!=4:
        raise JTError('INVALID_EVIDENCE','Four matched published claims are required.',409)
    approval=public_approval(repo,record,language,on_device=on_device)
    def citation(human, line, role):
        field,hash_field=('human_text','human_hash') if human else ('source','source_hash')
        name=localized(language,'Approved explanation','承認された担当者の説明') if human else localized(language,'Initial procedure','当初の手順')
        return {'name':name,'role':role,'locator':f'line:{line}','quote':record[field].splitlines()[line-1],
                'version_hash':record[hash_field],'href':source_href(record[hash_field],language,line)}

    actions={k:localized(language,*v) for k,v in EXPENSE_ACTIONS.items()}
    fields={k:localized(language,*v) for k,v in EXPENSE_FIELDS.items()}
    document_fields={k:localized(language,*v) for k,v in EXPENSE_DOCUMENT_FIELDS.items()}
    revised={c['id']:c for c in revised_record(record)['cases'] if c.get('replay')}
    cards=[]
    for item in items:
        replay=revised.get(item['id'])
        if replay:
            facts=replay['facts']
            doc=replay['replay']['document']
            name=facts['claimant_name']
            reason=localized(language,
                f'{name} attached only a hotel booking confirmation. The claim remains on hold until {name} submits the hotel receipt.',
                f'{name} が添付したのはホテルの予約確認メールです。宿泊費の領収書が提出されるまで、申請は保留です。')
            record_fields={**{key:facts[key] for key in (
                'claimant_name','claimed_amount','receipt_employee_paid_amount','receipt_payment_status')},
                'attachment':localized(language,'Hotel booking confirmation email','ホテルの予約確認メール'),
                'booking_price':doc['booking_price_usd'],
                'receipt':localized(language,'Not attached','未添付'),
            }
            labels={**fields,**document_fields}
            sources=[citation(False,11,'context'),citation(True,4,'context')]
            if matches_published_pdf(doc['pdf'],doc['version_hash']):
                sources.append(document_citation(doc['pdf'],doc['version_hash'],'page:2',doc['message']['en'],
                    localized(language,'Hotel booking confirmation','ホテルの予約確認書')))
            cards.append({'id':replay['id'],'case_id':replay['id'],'repeat':1,'name':name,
                          'before_id':replay['before'],'after_id':replay['after'],'before':actions[replay['before']],
                          'after':actions[replay['after']],'actions':actions,'changed':False,'reason':reason,
                          'sources':sources,
                          'approval':approval,'approval_version':record['approval_version'],'trace_id':None,
                          'rule_ids':[],'facts':record_fields,'field_labels':{key:labels[key] for key in record_fields},
                          'facts_verified':True,
                          'paired_reason_verified':any(ref['role']=='case_document' for ref in sources),
                          'condition_verified':False})
            continue
        facts=item['facts']
        trace=repo.get('traces',item['trace_id']) or {}
        payload,result=trace.get('payload',{}),trace.get('result',{})
        original_facts=payload.get('case',{}).get('facts',{})
        same_facts=all(original in original_facts and key in facts and original_facts[original]==facts[key]
                       for key,original in EXPENSE_RECORD_FIELDS.items())
        verified=(trace.get('mode')=='RULE_ENGINE' and trace.get('purpose')=='approved_rule_execution'
                  and trace.get('settings',{}).get('code_hash')==record['after_code_hash']
                  and payload.get('approved_version')==record['approval_version']
                  and same_facts and ('rule_ids' not in item or result.get('rule_ids')==item['rule_ids'])
                  and payload.get('case',{}).get('case_id')==item['id'] and result.get('action_id')==item['after'])
        rules=result.get('rule_ids',[]) if verified else []
        def matches(source):
            return any(ref.get('version_hash')==source['version_hash'] and ref.get('quote','').strip()
                       and ref['quote'].strip() in record['human_text' if source['version_hash']==record['human_hash'] else 'source']
                       and source['quote'] in ref['quote'] for ref in result.get('source_refs',[]))
        personal=facts['claimant_name']==facts['receipt_addressed_to']
        dates=all(facts[f'actual_{s}_date'] and facts[f'actual_{s}_date']==facts[f'approved_{s}_date'] for s in ('start','end'))
        changed=item['before']!=item['after']
        reason=localized(language,'The next action was recorded. Its deciding condition could not be verified.',
                         '前後の対応は記録されています。判断に使われた条件は確認できません。')
        sources=[]
        human=citation(True,1,'added_match')
        if (changed and (on_device or (rules==['expense_employee_complete'] and matches(human))) and personal and dates
                and facts['guest_name']==facts['claimant_name'] and facts['receipt_payment_status']=='PAID'
                and facts['claimed_amount'] is not None and facts['claimed_amount']==facts['receipt_employee_paid_amount']
                and item['before']=='hold_case' and item['after']=='ready_for_approval'):
            amount=facts['receipt_employee_paid_amount']
            reason=localized(language,
                f'The initial procedure left employee-addressed receipts unresolved. The added explanation accepts them when the addressee and guest match the claimant, the employee-paid amount is stated and marked PAID, and both approved stay dates match. The USD {amount:g} employee payment also matched the claim, so the documents could go to the manager.',
                f'当初は本人宛ての領収書を受け付ける条件がなく、保留でした。担当者がその条件を補い、宛名・宿泊者が本人、本人支払額{amount:g}米ドルが支払済みで申請額と一致、宿泊日程も承認どおりと確認できたため、書類を上長に回せました。')
            sources=[human,citation(False,10,'before')]
            if on_device:
                # The published exhibit preserves the explanation and outcome, but omits the raw trace.
                sources[0] = {**human, 'role':'context'}
        elif (verified and not rules and item['decision_origin']=='APPROVED_RULE_DEFAULT' and personal
              and facts['receipt_employee_paid_amount'] is None and facts['receipt_payment_status'] is None):
            reason=localized(language,'The employee’s payment amount and whether it was paid are both missing. The claim stayed on hold pending evidence of both.',
                             '本人支払額と支払状況の両方が記載されていません。本人にこの二点が分かる資料を依頼するため、保留が続きました。')
            sources=[citation(True,4,'context')]
        elif (not dates and item['after']=='hold_case' and
              (on_device or (rules==['expense_changed_stay'] and matches(citation(False,5,'matched'))))):
            reason=localized(language,'The stay extended beyond the approved dates. The manager must decide whether to approve the extension.',
                             '宿泊が承認済みの日程を超えています。延泊を認めるか上長が判断するため、保留が続きました。')
            sources=[citation(False,5,'context' if on_device else 'matched')]
        elif (not personal and not changed and item['after']=='ready_for_approval' and
              (on_device or (rules==['expense_company_complete'] and matches(citation(False,7,'matched'))))):
            reason=localized(language,'The original procedure already accepted the company-addressed receipt. The document check was complete both times.',
                             '会社宛ての領収書は当初の手順で確認できたため、前後とも書類確認は完了しました。')
            sources=[citation(False,7,'context' if on_device else 'matched')]
        has_procedure_reason = bool(sources)
        receipt = public_receipt_documents().get(item['id'])
        labels = fields
        if (verified or on_device) and receipt and matches_published_pdf(receipt['filename'],receipt['version_hash']):
            addressee = receipt['field_evidence']['receipt_addressee_name']
            ref = addressee['source_refs'][0]
            if addressee['status']=='OBSERVED' and addressee['value']==facts['receipt_addressed_to']:
                facts = {**facts,
                         'attachment':localized(language,'Hotel receipt','ホテルの領収書'),
                         'receipt':localized(language,'Attached','添付済み')}
                labels = {**fields, **{key:document_fields[key] for key in ('attachment','receipt')}}
                sources.append(document_citation(receipt['filename'],receipt['version_hash'],ref['locator'],ref['quote'],
                    localized(language,'Hotel receipt','ホテルの領収書')))
        cards.append({'id':item['id'],'case_id':item['id'],'repeat':1,'name':facts['claimant_name'],
                      'before_id':item['before'],'after_id':item['after'],'before':actions[item['before']],
                      'after':actions[item['after']],'actions':actions,'changed':changed,'reason':reason,'sources':sources,
                      'approval':approval,'approval_version':record['approval_version'],'trace_id':item['trace_id'],
                      'rule_ids':rules,'facts':facts,'field_labels':labels,'facts_verified':verified or on_device,
                      'paired_reason_verified':has_procedure_reason and any(s['role']=='case_document' for s in sources),
                      'condition_verified':any(s['role'] in ('matched','added_match') for s in sources)})
    return cards,4,record['baseline_run_id'],record['after_run_id']


def final_receipt(service, run, task):
    decision = task.get('decision') or {}
    ids = task.get('receipt_ids') or []
    if task['status'] != 'COMPLETED' or not decision or not ids:
        return None
    saved = service.repo.get('receipts', ids[-1])
    expected = {'receipt_id': ids[-1], 'task_id': task['task_id'], 'case_id': task['case_id'],
                'run_id': run['run_id'], 'domain_hash': run['domain_hash'],
                'action_id': decision['action_id'], 'rule_ids': decision['rule_ids'],
                'after_state': task['state']}
    if saved and isinstance(saved.get('case_hash'),str) and len(saved['case_hash']) == 64 and all(saved.get(key) == value for key, value in expected.items()):
        return saved
    return None


def owned_comparison(service, before_id, after_id, ctx, language):
    left, right = [service.run_view(rid, ctx) for rid in (before_id, after_id)]
    if not comparison.compare_views(left, right, before_id, after_id)['comparable']:
        raise JTError('COMPARISON_UNAVAILABLE', 'Select two comparable saved runs with their original evidence.', 409)
    before, after = left['run'], right['run']
    workspace = service.workspace(after['workspace_id'], ctx)
    if any(digest(run['domain'])!=run['domain_hash'] for run in (before,after)):
        raise JTError('INVALID_EVIDENCE','The saved workflow versions could not be verified.',409)
    version = service.repo.get('domains',workspace['workspace_id']+'-v'+str(after['domain']['version'])) or {}
    # Early evaluations have completed action receipts but no signed history document.
    approval = approval_for(service, after, workspace) if version.get('record_id') else {}
    metadata = {source['source_id']: source for source in approval.get('source_metadata',[])}
    approval_info = ({'name':approval['reviewer_name'],'at':approval['recorded_at'],
                      'version':after['domain']['version'],'href':'/api/v1/history/'+quote(approval['record_id'],safe='')}
                     if approval else {})
    old_rules, rules = ({r['rule_id']: r for r in run['domain']['rules']} for run in (before, after))
    def label(original):
        return JA_LABELS.get(original, original) if language == 'ja' else original
    before_actions, actions = ({a['action_id']: label(a['label']) for a in run['domain']['actions']} for run in (before, after))
    previous = {(t['case_id'], t['repeat']): t for t in left['tasks']}
    fields = {f['field_id']: label(f['label']) for f in after['domain']['input_fields']}
    cards = []
    exact_sources = {}
    confirmed_case_names = {}
    for current in right['tasks']:
        case_key = current['case_id'], current['repeat']
        prior = previous.get(case_key)
        if not prior:
            continue
        prior_receipt = final_receipt(service, before, prior)
        receipt = final_receipt(service, after, current)
        if not receipt or not prior_receipt or receipt.get('case_hash') != prior_receipt.get('case_hash'):
            continue
        decision = current['decision']
        rule_ids = receipt['rule_ids']
        trace_id = (current.get('trace_ids') or [''])[-1]
        trace = (service.repo.get('traces', trace_id) or {}) if trace_id else {}
        saved_case = trace.get('payload',{}).get('case') or {}
        facts_ok = saved_case.get('case_id') == case_key[0] and digest(saved_case) == receipt['case_hash']
        verified_trace = (facts_ok and trace.get('mode') == 'RULE_ENGINE'
                          and trace.get('purpose') == 'approved_rule_execution'
                          and trace.get('settings',{}).get('code_hash') == after['code_hash']
                          and trace.get('payload',{}).get('approved_version') == after['domain']['version']
                          and trace.get('result',{}).get('action_id') == receipt['action_id']
                          and trace.get('result',{}).get('rule_ids') == rule_ids)
        matched = verified_trace and after.get('execution_protocol') == PROTOCOL and current.get('decision_origin') == 'APPROVED_RULE'
        sources = []
        new_guidance = False
        for rule_id in rule_ids:
            rule = rules.get(rule_id)
            if not rule or not matched:
                continue
            for ref in rule['source_refs']:
                if ref not in trace['result'].get('source_refs', []):
                    continue
                source = metadata.get(ref['source_id'])
                key = digest(ref)
                if key not in exact_sources:
                    try:
                        exact_sources[key] = resolve_reference(ref, source, service.blobs)[0]
                    except JTError:
                        exact_sources[key] = None
                checked = exact_sources[key]
                if not checked or not checked['quote'].strip():
                    continue
                added = bool(source.get('human') and rule != old_rules.get(rule_id)
                             and source['source_id'] not in before['source_hashes'])
                new_guidance |= added
                entry = {'name': source['name'], 'role': 'added_match' if added else 'matched',
                         **checked, 'href': '/api/v1/history/' + quote(approval['record_id'], safe='')
                         + '/sources/' + quote(source['source_id'], safe='')}
                # The name is an attribution supplied for this exact human source.
                # Metadata here comes from the hash-verified approval snapshot.
                if source.get('human') and source.get('explanation_author_name'):
                    entry['explanation_author_name'] = source['explanation_author_name']
                if entry not in sources:
                    sources.append(entry)
        before_outcome=prior['decision'].get('outcome')
        after_outcome=decision.get('outcome')
        changed = prior_receipt['action_id'] != receipt['action_id'] or before_outcome!=after_outcome
        facts = saved_case.get('facts', {}) if facts_ok else {}
        if matched and sources:
            reason = localized(language, 'The recorded decision matched the approved condition.', '承認済みの条件に一致しました。')
            if new_guidance:
                reason = localized(language, 'The recorded decision matched a condition from the added explanation.',
                                   '追加した説明に基づく条件に一致しました。')
            elif changed:
                reason += localized(language,' Which addition caused the change is unverified.', ' 変化をもたらした補足の特定には至っていません。')
            relevant = []
            for rid in rule_ids:
                rule = rules.get(rid, {})
                for tests in rule.get('when', {}).values():
                    for condition in tests:
                        for fid in (condition.get('field_id'),condition.get('rhs_field_id')):
                            if fid in facts and fid in fields and fid not in relevant:
                                relevant.append(fid)
            if relevant:
                reason += ' ' + ('、' if language=='ja' else ', ').join(fields[f]+('：' if language=='ja' else ': ')+render_value(facts[f],language) for f in relevant)+('。' if language=='ja' else '.')
        else:
            reason = localized(language,'The saved records do not establish a specific matched condition for this decision.',
                               'この対応を決めた個別の条件は、判定記録から特定できません。')
        missing = [fields.get(f, f) for f in decision.get('missing_fields', [])] if verified_trace else []
        if missing:
            reason += localized(language,' Missing evidence: ',' 確認できなかった項目は、') + ', '.join(missing)
        display_name = next((facts.get(f) for f in ('title','name','claimant_name','request_subject')
                             if isinstance(facts.get(f),str) and facts[f].strip()), saved_case.get('title') or case_key[0])
        followup=from_rules([rules[rid] for rid in rule_ids if rid in rules],sources) if matched else {}
        if (verified_trace and not matched and current.get('decision_origin')=='APPROVED_RULE_DEFAULT' and approval_info
                and not rule_ids and trace['result'].get('outcome')==decision.get('outcome')=='HOLD'):
            followup=default_followup(trace['result'],after['domain'],metadata,approval['record_id'],
                lambda ref:check_original(service,after['workspace_id'],ref))
        if followup and not matched:
            reason=localized(language,'No individual condition matched. The approved default hold applies.','個別の条件に一致せず、承認済みの既定の保留が適用されました。')
            if missing:
                reason+=localized(language,' Missing evidence: ',' 未確認の項目：')+', '.join(missing)
        identity, aliases = None, []
        if facts_ok:
            name_key=(case_key[0],receipt['case_hash'])
            if name_key not in confirmed_case_names:
                confirmed_case_names[name_key] = upload_identity(service, after['workspace_id'], saved_case, receipt['case_hash'])
            identity = confirmed_case_names[name_key]
            aliases, stem = case_names(saved_case, identity)
            display_name = saved_case.get('title') or (stem if display_name==case_key[0] and stem else display_name)
        cards.append({'id': f'{case_key[0]}:{case_key[1]}', 'case_id': case_key[0], 'repeat': case_key[1],
                      'before_outcome':before_outcome,'after_outcome':after_outcome,
                      'name': display_name, 'aliases':aliases, 'upload_identity':identity,
                      'before': before_actions[prior_receipt['action_id']], 'after': actions[receipt['action_id']],
                      'changed': changed, 'reason': reason, 'sources': sources,
                      'before_id':prior_receipt['action_id'], 'after_id':receipt['action_id'],
                      'actions':{**before_actions, **actions},'field_labels':fields,'facts':facts,'facts_verified':facts_ok,
                      'condition_verified':bool(matched and sources),
                      'followup':followup,
                      'approval':approval_info,
                      'approval_version': after['domain']['version'], 'trace_id': trace_id,
                      'rule_ids': rule_ids})
    if not cards:
        raise JTError('COMPARISON_UNAVAILABLE', 'No matching completed cases have verifiable saved decisions.', 409)
    return cards, len(right['tasks']), before_id, after_id


def prepare(service, data, ctx):
    question = data.get('question')
    language = data.get('language')
    selection = data.get('selection')
    if (set(data) - {'question', 'language', 'selection', 'case_id'} or not isinstance(question, str)
            or not 1 <= len(question.strip()) <= 800 or language not in ('en', 'ja')
            or not isinstance(selection, dict)):
        raise JTError('INVALID_INPUT', 'Choose a comparison and enter a question of 1–800 characters.')
    kind = selection.get('kind')
    if kind == 'expense_demo' and set(selection) == {'kind'}:
        comparison_data = public_comparison(service.repo, language, on_device=service.adapter.mode == 'LOCAL_OV')
        if service.adapter.mode == 'LOCAL_OV':
            cards, count, before, after = comparison_data
            cards = [{**card, 'aliases':[card['name'], card['name'].split()[0]]} for card in cards]
            comparison_data = cards, count, before, after
    elif (kind == 'runs' and set(selection) == {'kind', 'before_run_id', 'after_run_id'}
          and all(isinstance(selection[k], str) and 1 <= len(selection[k]) <= 120
                  for k in ('before_run_id', 'after_run_id'))):
        comparison_data = owned_comparison(service, selection['before_run_id'], selection['after_run_id'], ctx, language)
    else:
        raise JTError('INVALID_INPUT', 'Choose a published example or two saved runs.')
    cards, _, _, _ = comparison_data
    if data.get('case_id') is not None and not any(data['case_id'] == c['case_id'] for c in cards):
        raise JTError('INVALID_INPUT', 'The selected case does not belong to this comparison.')
    return comparison_data
