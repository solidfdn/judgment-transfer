"""Confirm that an explicit question for one case field returns its stored value."""
from unittest.mock import patch
from uuid import uuid4

from comparison_answer import answer
from comparison_field_lookup import field_lookup_plan
from comparison_questions import prepare
from main import create_app


def main():
    app = create_app(testing=True)
    client = app.test_client()
    service = app.extensions['jt']
    csrf = client.get('/api/v1/session').json['csrf']
    selection = {'kind': 'expense_demo'}
    ctx = {'owner': 'field-check', 'admin': False}

    def ask(question, lang='ja', case_id=None):
        payload = {'selection': selection, 'language': lang, 'question': question}
        if case_id:
            payload['case_id'] = case_id
        resp = client.post('/api/v1/comparison-questions', json=payload, headers={
            'X-CSRF-Token': csrf, 'Idempotency-Key': uuid4().hex,
        })
        assert resp.status_code == 200, (question, resp.get_json())
        result = resp.get_json()
        assert result['method'] == 'record_lookup' and result['trace_id'] is None, result
        assert len(result['cases']) == 1, result
        return result

    base = {'selection': selection, 'language': 'ja', 'question': 'Sam Riveraの申請額はいくらですか？'}
    comparison = prepare(service, base, ctx)
    sam = next(c for c in comparison[0] if c['name'] == 'Sam Rivera')
    with patch.object(service.adapter, 'invoke', side_effect=AssertionError('unexpected model invocation')):
        for question in (base['question'], 'Samさんの申請額（米ドル）はいくらでしたか？'):
            result = ask(question)
            assert '申請額（米ドル）：348' in result['answer'] and '1件中1件' not in result['answer'], result
            assert result['cases'][0]['case_id'] == sam['case_id'], result
        result = ask('申請額はいくらですか？', case_id=sam['case_id'])
        assert '348' in result['answer'], result
        for question in ("What was Sam Rivera’s claimed amount?", 'How much did Sam claim?',
                         'What is the claimed amount for Sam?'):
            result = ask(question, 'en')
            assert 'Claimed amount (USD): 348' in result['answer'], result
        result = ask('Jordanの本人支払額はいくらですか？')
        assert '本人支払額（米ドル）：記載なし' in result['answer'] and '312' not in result['answer'], result

        # A different workflow uses its own case name, field ID, language and unit.
        custom = {**sam, 'id': 'X5:1', 'case_id':'X5', 'name':'仮払申請', 'aliases':['仮払申請'],
                  'field_labels': {'deposit': '預り額（円）'}, 'facts': {'deposit': 0}}
        owned = {'selection': {'kind':'runs','before_run_id':'r1','after_run_id':'r2'},
                 'language':'ja','question':'仮払申請の預り額はいくらですか？'}
        r = answer(service, owned, ctx, ([custom], 1, 'r1', 'r2'))
        assert r['method'] == 'record_lookup' and '預り額（円）：0' in r['answer'], r

    for question in ('SamとJordanの申請額はいくらですか？','Johnの申請額はいくらですか？',
                     'Samの申請額と本人支払額はいくらですか？','Samの申請額の合計はいくらですか？',
                     'Samの申請額（円）はいくらですか？','Samの同僚の申請額はいくらですか？'):
        assert field_lookup_plan(comparison[0], {**base, 'question': question}) is None, question
    assert field_lookup_plan(comparison[0], {**base, 'case_id':'other'}) is None
    assert field_lookup_plan([{**sam, 'facts_verified':False}], base) is None
    assert field_lookup_plan([sam, {**sam, 'case_id':'another-Sam'}], base) is None
    dual = {**sam, 'field_labels': {'usd':'申請額（米ドル）', 'yen':'申請額（円）'}}
    assert field_lookup_plan([dual], base) is None
    print('PASS 日英の申請額、所有案件の0円、金額の未記載、対象・通貨・根拠の境界')
    print('SE100_COMPARISON_FIELDS=PASS')


if __name__ == '__main__':
    main()
