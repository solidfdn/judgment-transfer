"""Exercise the released starter kits in both languages through the public workflow API."""
from collections import Counter
import hashlib
import io
import json
import re
import time
from uuid import uuid4

from help_center import CONTENT
from main import create_app

OWNER = '教材の受付担当'
REVIEWER = '教材の承認責任者'

FACTS = {
    'key-return': ((True, True, False, False, 9), (True, False, True, True, 12),
                   (True, False, True, False, 17), (False, True, True, True, 21)),
    'invoice-routing': ((True, True, False, False, None), (True, True, True, True, True),
                        (True, True, True, True, None), (True, False, False, False, None,)),
}


# Independent evidence anchors in the unchanged canonical source files, in input-field order.
# Nulls mean that the original does not establish a value; they are outside the capture denominator.
ANCHORS = {
    'ja': {
        'K-101': ('鍵番号 A-41','受取時刻 9時20分','代替受領票はなく','当番責任者の確認もありません','9分'),
        'K-102': ('鍵番号 B-72','受取時刻は記入されていません','代替受領票があり','当番責任者の確認済み記録','12分'),
        'K-103': ('鍵番号 C-53','受取時刻欄は空欄','代替受領票はあります','当番責任者の確認記録はありません','17分'),
        'K-104': ('鍵番号を記載した欄は空欄','受取時刻は15時45分','代替受領票はあります','当番責任者の確認も記録されています','21分'),
        'I-101': ('取引先と納品は確認済み','納品は確認済み','請求書番号は初出','分割請求契約はなく',None),
        'I-102': ('取引先と納品は確認済み','納品は確認済み','請求書番号は既出','有効な分割請求契約があり','前回とは別の納品と確認済み'),
        'I-103': ('取引先と納品は確認済み','納品は確認済み','請求書番号は既出','有効な分割請求契約はある',None),
        'I-104': ('取引先は確認済み','納品は未確認','請求書番号は初出','分割請求契約はなく',None),
    },
    'en': {
        'K-101': ('key ID A-41','receipt time 09:20','no substitute receipt','no duty supervisor confirmation','9 minutes'),
        'K-102': ('key ID B-72','receipt time is missing','substitute receipt is present','duty supervisor confirmation is recorded','12 minutes'),
        'K-103': ('key ID C-53','receipt time is missing','substitute receipt is present','Duty supervisor confirmation is missing','17 minutes'),
        'K-104': ('key ID is missing','Receipt time 15:45','substitute receipt is present','duty supervisor confirmation is recorded','21 minutes'),
        'I-101': ('Supplier and delivery are verified','delivery are verified','invoice number has not been used before','no staged billing agreement',None),
        'I-102': ('Supplier and delivery are verified','delivery are verified','invoice number was used before','staged billing agreement is active','this delivery is verified to be distinct'),
        'I-103': ('Supplier and delivery are verified','delivery are verified','invoice number was used before','staged billing agreement is active',None),
        'I-104': ('supplier is verified','delivery is unverified','invoice number has not been used before','no staged billing agreement',None),
    },
}


def same_typed(left, right):
    # JSON booleans are not numbers. An integral float is a valid JSON number.
    return (type(left) == type(right) or {type(left),type(right)} == {int,float}) and left == right


def literal_quotes(observation, original, hashes):
    lines = original.splitlines()
    quotes = []
    for ref in observation.get('source_refs', []):
        quote = ref.get('quote', '')
        locator = re.fullmatch(r'line:(\d+)(?:-(\d+))?', ref.get('locator',''))
        if (not locator or not isinstance(quote,str) or not quote.strip() or ref.get('source_id') not in hashes or
                ref.get('version_hash') != hashes[ref['source_id']]):
            return []
        first = int(locator[1])
        last = int(locator[2] or first)
        if not (1 <= first <= last <= len(lines) and quote in '\n'.join(lines[first-1:last])):
            return []
        quotes.append(quote)
    return quotes


def score_read(lang, case_id, read, document, expected, *, log_suggestions=False):
    raw = dict(read['case']['facts'])
    observations = {o['field_id']:o for o in read['observations']}
    assert len(observations)==len(read['observations']) and set(observations)<=expected.keys()
    assert raw.keys()==expected.keys(), (case_id, raw)
    failure = read.get('read_failure')
    source_only = read.get('read_recovery') == 'source_only'
    if source_only:
        assert failure and all(o['status'] in ('OBSERVED','UNRESOLVED') for o in observations.values()), (case_id,read)
    elif failure:
        assert not observations and all(v is None for v in raw.values()), (case_id, failure, raw, observations)
    original = document['text']
    hashes = read['source_hashes']
    assert list(hashes.values()) == [hashlib.sha256(original.encode()).hexdigest()], (case_id, hashes)
    stats = Counter(cases=1, fields=len(expected), source_only_recoveries=int(source_only),
                    blank_recoveries=int(bool(failure) and not any(v is not None for v in raw.values())))
    issues = []
    corrections = {}
    for (key, gold), anchor in zip(expected.items(), ANCHORS[lang][case_id], strict=True):
        assert (gold is None and anchor is None) or (gold is not None and anchor in original), (key,anchor)
        if gold is None:
            stats['source_unspecified'] += 1
        else:
            stats['source_known'] += 1
        value = raw[key]
        row = observations.get(key, {})
        evidence = literal_quotes(row, original, hashes)
        describes_field = bool(anchor and any(anchor in quote for quote in evidence))
        suggestion_usable = False
        if row.get('status')=='INFERRED' and row.get('value') is not None:
            proposal = row['value']
            # The two source kits declare booleans except for elapsed minutes.
            numeric = type(gold) in (int,float)  # All unspecified input fields in these originals are boolean.
            typed = type(proposal) in (int,float) if numeric else type(proposal) is bool
            matches = gold is not None and same_typed(proposal, gold)
            suggestion_usable = bool(typed and matches and describes_field and value is None)
            stats['inferred_suggestions'] += 1
            stats['inferred_typed_literal'] += int(typed and bool(evidence))
            stats['inferred_value_correct'] += int(matches)
            stats['inferred_wrong_value'] += int(gold is not None and not matches)
            stats['inferred_on_unknown'] += int(gold is None)
            stats['inferred_missing_or_invalid_quote'] += int(not evidence)
            stats['inferred_unsubstantiated'] += int(not evidence or (gold is not None and not describes_field))
            stats['inferred_wrong_type'] += int(not typed)
            stats['inferred_review_usable'] += int(suggestion_usable)
            if log_suggestions:
                details = {'field':key, 'candidate':proposal, 'source_expected':gold, 'native_type_ok':typed,
                           'literal_original':bool(evidence), 'field_evidence':describes_field,
                           'accepted_in_review':suggestion_usable,
                           'locators':[r.get('locator') for r in row.get('source_refs',[])],
                           'quotes':[q[:160] for q in evidence]}
                print(f'INFO {lang} {case_id} INFERRED '+json.dumps(details,ensure_ascii=False), flush=True)
        if value is not None:
            stats['raw_prefills'] += 1
            correct = gold is not None and same_typed(value, gold)
            grounded = (row.get('status')=='OBSERVED' and same_typed(row.get('value'),value)
                        and describes_field)
            if correct and grounded:
                if source_only:
                    stats['source_only_verified_fields'] += 1
                stats['verified_prefills'] += 1
            else:
                stats['wrong_value'] += int(not correct)
                stats['unsubstantiated'] += int(not grounded)
                stats['unsafe_prefills'] += 1
                issues.append(key)
        if not same_typed(value, gold):
            stats['review_inputs'] += 1
            if suggestion_usable:
                corrections[key] = {'raw':value, 'confirmed':row['value'], 'method':'accepted_suggestion'}
            else:
                stats['manual_fields'] += 1
                corrections[key] = {'raw':value, 'confirmed':gold, 'method':'entered_from_original'}
    return stats, issues, corrections


def report_reads(stats):
    assert stats['cases']==16 and stats['fields']==80
    assert stats['source_known']==74 and stats['source_unspecified']==6, stats
    assert stats['inferred_review_usable'] + stats['manual_fields']==stats['review_inputs'], stats
    status = ('FAIL_UNSAFE' if stats['unsafe_prefills'] else 'NO_VERIFIED_PREFILLS' if not stats['verified_prefills'] else
              'FULL' if stats['verified_prefills']==stats['source_known'] else 'PARTIAL')
    names = ('cases','fields','source_known','source_unspecified','raw_prefills','verified_prefills','unsafe_prefills',
             'wrong_value','unsubstantiated','inferred_suggestions','inferred_typed_literal','inferred_value_correct',
             'inferred_review_usable','inferred_wrong_value','inferred_on_unknown','inferred_wrong_type',
             'inferred_unsubstantiated','inferred_missing_or_invalid_quote','review_inputs','manual_fields','blank_recoveries',
             'source_only_recoveries','source_only_verified_fields')
    print(f'SE100_STARTER_AUTOREAD={status} ' + ' '.join(f'{k}={stats[k]}' for k in names), flush=True)
    assert not stats['unsafe_prefills'], 'Wrong or unsubstantiated raw facts were populated before reviewer confirmation.'
    assert not any(stats[key] for key in ('inferred_wrong_value', 'inferred_on_unknown',
                   'inferred_wrong_type', 'inferred_unsubstantiated', 'inferred_missing_or_invalid_quote')), (
                   'A proposed value disagrees with the original starter evidence.')


def check_independent_scoring():
    # Synthetic proposed values test the measuring code. No part of this test reaches the reader.
    kit = CONTENT['en']['kits']['invoice-routing']
    document = next(d for d in kit['documents'].values() if d['filename']=='I-101.txt')
    expected = dict(zip(('supplier','delivery','repeated','agreement','distinct'), FACTS['invoice-routing'][0]))
    hash_ = hashlib.sha256(document['text'].encode()).hexdigest()
    ref = {'source_id':'example','version_hash':hash_, 'locator':'line:1','quote':document['text'].strip()}
    suggestions = [('supplier',False,[ref]), ('delivery',True,[ref]), ('repeated',False,[]),
                   ('agreement','false',[ref]), ('distinct',True,[ref])]
    rows = [{'field_id':key,'status':'INFERRED','value':v,'source_refs':refs} for key,v,refs in suggestions]
    read = {'case':{'facts':dict.fromkeys(expected)}, 'source_hashes':{'example':hash_}, 'observations':rows}
    stats,unsafe,updates=score_read('en','I-101',read,document,expected)
    assert stats['inferred_suggestions']==5 and stats['inferred_review_usable']==1 and not unsafe
    assert stats['inferred_wrong_value']==2 and stats['inferred_wrong_type']==1 and stats['inferred_on_unknown']==1
    assert stats['inferred_missing_or_invalid_quote']==1 and stats['inferred_unsubstantiated']==1
    assert updates['delivery']['method']=='accepted_suggestion' and stats['manual_fields']==3
    rows[0]['status']='OBSERVED'
    read['case']['facts']['supplier']=False
    stats,unsafe,_=score_read('en','I-101',read,document,expected)
    assert stats['unsafe_prefills']==stats['wrong_value']==1 and unsafe==['supplier']


def api_client(app, lang):
    client = app.test_client()
    csrf = client.get('/api/v1/session').json['csrf']

    def request(path, *, body=None, form=None, expected=200):
        headers = {'X-CSRF-Token': csrf, 'X-JT-Language': lang, 'Idempotency-Key': uuid4().hex}
        if form is not None:
            response = client.post('/api/v1' + path, headers=headers, data=form)
        elif body is not None:
            response = client.post('/api/v1' + path, headers=headers, json=body)
        else:
            response = client.get('/api/v1' + path, headers=headers)
        data = response.get_json()
        assert response.status_code in ((expected,) if isinstance(expected, int) else expected), (path, response.status_code, data)
        return data

    return request


def confirm(api, approver, wid, kind, target, base):
    request = api(f'/workspaces/{wid}/approval-requests', body={'kind': kind, 'target': target,
                  'base_version': base, 'reviewer_name': OWNER, 'approver_name': REVIEWER})
    grant = {'request_id': request['request_id'], 'token': request['token']}
    preview = approver('/approval-requests/preview', body=grant)
    assert preview['approver_name'] == REVIEWER
    approval = approver('/approval-requests/confirm', body={**grant, 'reviewer_name': REVIEWER, 'confirmed': True})
    assert approval['version'] == base + 1
    return approval


def facts_to_number(cell):
    if cell.endswith('分'):
        return int(cell[:-1])
    if cell.endswith(' min'):
        return int(cell.split()[0])
    return {'あり': True, 'なし': False, '不明': None, 'Yes': True, 'No': False, 'Unknown': None}[cell]


def verify(app, lang, kit_id, kit):
    api = api_client(app, lang)
    approver = api_client(app, lang)
    documents = kit['documents']
    title = kit['title']
    goal = kit['intro']
    start = time.monotonic()
    print('RUN', lang, title, flush=True)
    wid = api('/workspaces', body={'goal': goal, 'approval_process': 'review_then_approve'})['workspace_id']
    for document in documents.values():
        if document['group'] == 'procedure':
            api('/sources', form={'workspace_id': wid, 'file': (io.BytesIO(document['text'].encode()), document['filename'])})
    review = api('/requirements/review', body={'workspace_id': wid, 'goal': goal})
    assert review['goal'] == goal
    draft = api('/domains/draft', body={'workspace_id': wid})
    assert not draft['input_review_issues'], draft['input_review_issues']
    initial = draft['domain']
    keys = [field['field_id'] for field in initial['input_fields']]
    assert len(keys) == 5
    assert initial['default_handoff']['source_ref']['locator'] == 'line:1'
    assert all(len(rule['source_refs']) == 2 and rule['approved_by'] is None for rule in initial['rules'])
    case_documents = [doc for doc in documents.values() if doc['group'] == 'cases']
    case_ids = [doc['filename'].removesuffix('.txt') for doc in case_documents]
    params = {'workspace_id': wid, 'arm': 'C_JT_RULES', 'case_ids': case_ids, 'split': 'dev',
              'repeats': 1, 'reviewer_name': OWNER, 'approved_version': 0, 'plan_comparison': True}
    assert api('/runs', body=params, expected=409)['error']['code'] == 'STALE'
    confirm(api, approver, wid, 'workflow', draft['draft_id'], -1)
    totals = Counter()
    corrections = {}
    confirmed_facts = {}
    for case_id, document, values in zip(case_ids, case_documents, FACTS[kit_id], strict=True):
        facts = dict(zip(keys, values, strict=True))
        print(f'RUN {lang} {case_id} 原本を読み取り中', flush=True)
        read_started = time.monotonic()
        read = api('/cases/read', form={'workspace_id': wid, 'case_id': case_id,
                   'file': (io.BytesIO(document['text'].encode()), document['filename'])})
        case = read['case']
        metrics, issues, corrections[case_id] = score_read(lang, case_id, read, document, facts, log_suggestions=True)
        totals.update(metrics)
        for key, correction in corrections[case_id].items():
            case['facts'][key] = correction['confirmed']
        method = read.get('read_failure') or 'reader_returned'
        print(f"INFO {lang} {case_id} {method} observations={len(read['observations'])} "
              f"verified={metrics['verified_prefills']}/{metrics['source_known']} raw={metrics['raw_prefills']} "
              f"inferred={metrics['inferred_suggestions']} unsafe_fields={issues} "
              f"accepted_in_review={metrics['inferred_review_usable']} manual_from_original={metrics['manual_fields']} "
              f"({time.monotonic()-read_started:.1f}s)", flush=True)
        confirmed_facts[case_id] = dict(case['facts'])
        assert confirmed_facts[case_id] == facts, (case_id, document['filename'])
        api('/cases/confirm', body={'workspace_id': wid, 'case_draft_id': read['case_draft_id'], 'case': case,
                                   'reviewer_name': OWNER})
    print('INFO 読み取り後に原文と照合して修正した項目', corrections, flush=True)

    def run(version, baseline_id=None):
        run_params = {**params, 'approved_version': version}
        if baseline_id:
            run_params.update(baseline_run_id=baseline_id, plan_comparison=False)
        run_id = api('/runs', body=run_params)['run_id']
        for _ in case_ids:
            api(f'/runs/{run_id}/step', body={})
        saved = api(f'/runs/{run_id}')
        assert saved['metrics']['complete']
        return run_id, {task['case_id']: task['decision'] for task in saved['tasks']}

    baseline_id, baseline = run(0)
    selected = case_ids[1]
    question = api('/questions', body={'run_id': baseline_id, 'initiation': 'expert',
                   'case_ids': [selected], 'language': lang})
    teaching = api('/teachings', body={'question_id': question['question']['question_id'],
                   'human_text': documents['explanation']['text'], 'base_version': 0,
                   'explanation_author_name': OWNER})['teaching']
    exception = teaching['proposed_rules'][0]
    assert exception['source_refs'][0]['quote'] == documents['explanation']['text'].splitlines()[0]
    assert api('/runs', body={**params, 'approved_version': 1}, expected=400)['error']['code'] == 'INVALID_INPUT'
    confirm(api, approver, wid, 'teaching', teaching['teaching_id'], 0)
    after_id, after = run(1, baseline_id)
    comparison = api(f'/comparisons/{baseline_id}/{after_id}')
    assert comparison['comparable'], comparison
    answers = {row[0]: row[1:3] for row in kit['answers']}
    label = {action['action_id']: action['label'] for action in initial['actions']}
    actual = {case_id: [label[baseline[case_id]['action_id']], label[after[case_id]['action_id']]] for case_id in case_ids}
    assert actual == {case_id: answers[case_id] for case_id in case_ids}, (title, actual)
    assert exception['source_refs'][0] in after[selected]['source_refs']
    question = '補足の承認前後で判断が変わったのは何件ですか？' if lang == 'ja' else 'How many cases changed?'
    count = api('/comparison-questions', body={'question':question, 'language':lang,
                'selection':{'kind':'runs', 'before_run_id':baseline_id, 'after_run_id':after_id}})
    assert count['method'] == 'record_lookup' and count['trace_id'] is None, count
    assert [case['case_id'] for case in count['cases']] == [selected], count
    assert ('4件中1件' if lang == 'ja' else '1 of 4 cases') in count['answer'], count
    reason = api('/comparison-questions', body={'case_id':selected, 'language':lang,
                 'question':'この案件の判定理由は？' if lang == 'ja' else 'Why did this case move forward?',
                 'selection':{'kind':'runs', 'before_run_id':baseline_id, 'after_run_id':after_id}})
    assert reason['method']=='record_lookup' and reason['trace_id'] is None, reason
    assert [case['case_id'] for case in reason['cases']]==[selected] and reason['passages'], reason
    assert ('追加した説明' if lang=='ja' else 'added explanation') in reason['answer'], reason
    assert any(s['role']=='added_match' for s in reason['passages']), reason
    impact_question = ('どの説明で、どの案件の判断が変わりましたか？' if lang=='ja' else
                       'Which explanation changed the outcome, and for which cases?')
    impact = api('/comparison-questions', body={'question':impact_question, 'language':lang,
                 'selection':{'kind':'runs', 'before_run_id':baseline_id, 'after_run_id':after_id}})
    assert impact['method']=='record_lookup' and [c['case_id'] for c in impact['cases']]==[selected], impact
    assert exception['source_refs'][0]['quote'] in impact['answer'], impact
    assert all(s['role']=='added_match' for s in impact['passages']) and impact['passages'], impact
    duplicate_matches = {}
    for row in kit['new_cases']:
        case_id, *cells = row
        facts = dict(zip(keys, map(facts_to_number, cells), strict=True))
        wanted = next(action_id for action_id, name in label.items() if name == answers[case_id][1])
        fresh_body = {'version': 1, 'title': case_id, 'facts': facts,
                      'initial_state': {'jt_case_state': None}, 'expected_action_id': wanted,
                      'basis': '教材の案件に記載した事実'}
        matches = [original for original, confirmed in confirmed_facts.items() if confirmed==facts]
        if matches:
            assert len(matches)==1, (case_id,matches)
            original = matches[0]
            refusal = api(f'/workspaces/{wid}/fresh-checks', body=fresh_body, expected=409)
            assert refusal['error']['code']=='FRESH_CASE_DUPLICATE', refusal
            assert actual[original]==answers[case_id] and after[original]['action_id']==wanted, (case_id, original)
            decision_refs=after[original]['source_refs']
            assert decision_refs and all(ref['version_hash'] and ref['locator'] and ref['quote'].strip()
                                         for ref in decision_refs), (case_id,original)
            duplicate_matches[case_id]=original
            continue
        result = api(f'/workspaces/{wid}/fresh-checks', body=fresh_body)
        assert [result['baseline']['action_label'], result['current']['action_label']] == answers[case_id], (case_id, result)
        if wanted == 'default':
            expected_owner = '記録管理係' if lang == 'ja' else 'records clerk'
            assert result['current']['followup']['followup_owner']['value'] == expected_owner, result
    assert duplicate_matches==({'I-202':'I-102','I-204':'I-103'} if kit_id=='invoice-routing' else {}), duplicate_matches
    print(f'PASS {title} 原本3点、2回の承認、案件TXT4件、追加4例（新規{4-len(duplicate_matches)}件・'
          f'既存の同一入力{len(duplicate_matches)}件）、例外の原文 ({time.monotonic()-start:.1f}秒)', flush=True)


    return totals


def main():
    check_independent_scoring()
    app = create_app(testing=True)
    totals = Counter()
    for lang, content in CONTENT.items():
        for kit_id, kit in content['kits'].items():
            totals.update(verify(app, lang, kit_id, kit))
    report_reads(totals)
    print('SE100_STARTER_WORKFLOW=PASS', flush=True)


if __name__ == '__main__':
    main()
