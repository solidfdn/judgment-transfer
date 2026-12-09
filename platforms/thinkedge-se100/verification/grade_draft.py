"""Evaluate a freshly saved, unapproved draft against the original six case texts in isolation."""
import time
import unicodedata

# Scorer-only targets for the published six-case, before-clarification exercise.
# Neither these categories nor the canonical workflow are sent to the model.
EXPECTED_DESTINATIONS = {
    'expense_review_usd139_dev_01': 'ready_for_approval',
    'expense_review_usd139_dev_02': 'hold_owner',
    'expense_review_usd139_dev_03': 'hold_evidence',
    'expense_review_usd139_dev_04': 'hold_manager',
    'expense_review_usd139_holdout_01': 'hold_owner',
    'expense_review_usd139_holdout_02': 'hold_owner',
}
DESTINATION_LOCATORS = {
    'ready_for_approval': {'line:9'},
    'hold_owner': {'line:10'},
    'hold_evidence': {'line:11'},
    'hold_manager': {'line:5', 'line:12'},
}
HANDOFF_WORDS = {
    'hold_owner': ('業務責任者', '業務担当者', '経費担当', '経費責任者', '規程担当',
                   '業務オーナー', 'task owner', 'expense owner', 'process owner', 'policy owner'),
    'hold_evidence': ('不足', '証憑を依頼', '証憑を求め', '追加資料', '追加証憑', '証憑の提出',
                      'missing evidence', 'request evidence', 'missing documents', 'payment proof'),
    'hold_manager': ('上長', '上司', 'マネージャ', '管理者', 'manager', 'supervisor'),
}


def normalized(value):
    return ''.join(ch for ch in unicodedata.normalize('NFKC', str(value)).casefold() if ch.isalnum())


def destination_grade(row, case_id, domain):
    expected = EXPECTED_DESTINATIONS[case_id]
    action = next(a for a in domain['actions'] if a['action_id'] == row['actual_action'])
    # Only the action and its matched statements tell a user where to send the document.
    # A quotation mentioning the correct person cannot convert an unrelated default hold.
    wording = normalized(' '.join([action['label'], action.get('description',''),
                                   *(r['statement'] for r in domain['rules'] if r['rule_id'] in row['rule_ids'])]))
    if row['actual_hold']:
        categories = {name for name, words in HANDOFF_WORDS.items()
                      if any(normalized(word) in wording for word in words)}
        if any(normalized(word) in wording for word in ('差し戻', '差戻', '修正要求', 'for correction')):
            categories.add('return_for_correction')
        destination = next(iter(categories)) if len(categories) == 1 else 'unspecified'
    else:
        destination = 'ready_for_approval' if (row['expected_action'] == 'ready_for_approval'
                                                and row['result'] == 'MATCH') else 'other_action'
    if row['result'] == 'MISMATCH' or (destination != 'unspecified' and destination != expected):
        verdict = 'MISMATCH'
    elif (row['result'] == 'MATCH' and destination == expected and row['rule_ids']
          and DESTINATION_LOCATORS[expected].intersection(row['matched_locators'])):
        verdict = 'MATCH'
    else:
        verdict = 'INCONCLUSIVE'
    return {'coarse_result': row['result'], 'expected_destination': expected,
            'observed_destination': destination, 'result': verdict}


def draft_case_outcome(domain, facts, initial, reference, case):
    from core.models import permitted

    expected, reference_rules, _ = permitted(reference, {**case['facts'], **case['initial_state']})
    state = {f['field_id']: initial.get('status') for f in domain['state_fields']
             if f['field_id'] in ('status', 'jt_case_state') and f['type'] == 'string'}
    action_id, matched, reason = permitted(domain, {**facts, **state})
    action = next(item for item in domain['actions'] if item['action_id'] == action_id)
    hold = action_id == domain['default_action_id'] or action.get('disposition') == 'HOLD'
    refs = sorted({ref['locator'] for rule in domain['rules'] if rule['rule_id'] in matched
                   for ref in rule['source_refs']})
    if all(value is None for value in facts.values()):
        result = 'INCONCLUSIVE'
    elif expected == 'hold_case':
        if not hold:
            result = 'MISMATCH'
        elif reference_rules and not (matched and {'line:5', 'line:12'}.intersection(refs)):
            result = 'INCONCLUSIVE'
        else:
            result = 'MATCH'
    elif hold:
        result = 'MISMATCH'
    else:
        ready = next(a for a in reference['actions'] if a['action_id'] == 'ready_for_approval')
        ready_labels = {normalized(value) for value in (
            ready['action_id'], ready['label'], ready['effects'][0]['value'],
            '書類確認完了', '書類確認を完了', '書類の事前確認を完了', '上長の承認へ', '書類確認済み',
            '上長承認へ回す', '承認準備完了', '管理者の承認へ進む')}
        names = [action['label'], *(effect['value'] for effect in action['effects'])]
        recognized = any(normalized(name) in ready_labels for name in names)
        result = 'MATCH' if recognized and matched and 'line:9' in refs else 'INCONCLUSIVE'
    return {'expected_action': expected, 'reference_rules': reference_rules, 'actual_action': action_id,
            'actual_label': action['label'], 'actual_hold': hold, 'rule_ids': matched,
            'matched_locators': refs, 'engine_reason': reason, 'result': result}


def read_original(service, fields, case, require):
    from adapters.evidence import inspect_file, validate_ref
    from core.models import JTError, check, scalar_ok

    data = case['raw_text'].encode('utf-8')
    metadata, _ = inspect_file(case['case_id'] + '.txt', data, 'text/plain')
    source = {**metadata, 'source_id': 'case_' + case['case_id'], 'blob_id': metadata['version_hash']}
    service.blobs.put(source['blob_id'], data, source['mime'])
    try:
        # This is the same field reader used by case intake. Only this case's original and the
        # draft's field declarations are passed in. No answer key or reference field values.
        reading, trace = service.adapter.read_fields(fields, [source])
        observations = reading['observations']
    except JTError as error:
        trace = getattr(error, 'trace', None)
        if not trace or not trace.get('trace_id'):
            raise
        observations = getattr(error, 'source_observations', [])
        trace = {**trace, 'error': error.code}
    require(trace.get('mode') == 'LOCAL_OV' and trace.get('purpose') == 'extract'
            and service.adapter.repo.get('traces', trace['trace_id']) is not None,
            'A local source-reading trace is required.', 'CASE_TRACE_MISSING')
    definitions = {f['field_id']: f for f in fields}
    facts = dict.fromkeys(definitions)
    seen = set()
    for obs in observations:
        check('Observation', obs)
        key = obs['field_id']
        require(key in definitions and key not in seen and scalar_ok(obs['value'], definitions[key]['type']),
                'Invalid case observation.', 'INVALID_CASE_OBSERVATION')
        seen.add(key)
        for ref in obs['source_refs']:
            require(ref['source_id'] == source['source_id'] and ref['version_hash'] == source['version_hash']
                    and ref['quote'], 'Wrong original or empty case quotation.', 'INVALID_CASE_EVIDENCE')
            validate_ref(ref, source, service.blobs)
        if obs['status'] == 'OBSERVED' and obs['source_refs']:
            facts[key] = obs['value']
    return facts, {'trace_id': trace['trace_id'], 'source_hash': source['version_hash'],
                   'read_error': trace.get('error'), 'observations': observations}


def score_originals(service, domain, fixture, receipt, read_fixture, require):
    from core.models import validate_case, validate_domain
    from request_language import clear_language, select_language

    reference = validate_domain(read_fixture(fixture, 'domain_v0.json'))
    cases = read_fixture(fixture, 'cases.json')
    booking = read_fixture(fixture, 'booking_only.json')['case']
    require(len(cases) == 6 and sum(c['case_id'] == booking['case_id'] for c in cases) == 1,
            'Unexpected case inventory.', 'FIXTURE_MISMATCH')
    results = []
    language = select_language('ja')
    try:
        for case in cases:
            if case['case_id'] == booking['case_id']:
                case = booking
            validate_case(case, reference)
            started = time.monotonic()
            facts, evidence = read_original(service, domain['input_fields'], case, require)
            row = draft_case_outcome(domain, facts, case['initial_state'], reference, case)
            if evidence['read_error'] and row['result'] == 'MATCH':
                row['result'] = 'INCONCLUSIVE'
            row.update(destination_grade(row, case['case_id'], domain))
            row.update(case_id=case['case_id'], split=case['split'], read_evidence=evidence, facts=facts)
            receipt.detail['cases'].append(row)
            results.append(row['result'])
            receipt.write('RUNNING', 'verify', semantic_cases=len(results),
                          semantic_matched=results.count('MATCH'), semantic_mismatched=results.count('MISMATCH'),
                          semantic_unmapped=results.count('INCONCLUSIVE'))
            print(f"case {len(results)}/6 {row['case_id']}: {row['result']} ({time.monotonic()-started:.0f}s)",
                  flush=True)
    finally:
        clear_language(language)
    return {'behavior': ('MISMATCH' if 'MISMATCH' in results else
                         'INCONCLUSIVE' if 'INCONCLUSIVE' in results else 'PASS'),
            'semantic_cases': len(results), 'semantic_matched': results.count('MATCH'),
            'semantic_mismatched': results.count('MISMATCH'), 'semantic_unmapped': results.count('INCONCLUSIVE')}
