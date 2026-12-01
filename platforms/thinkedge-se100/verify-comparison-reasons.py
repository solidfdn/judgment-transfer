"""Exercise named record lookups through the expense API and owned-record evidence boundary."""
from time import monotonic
from unittest.mock import patch
from uuid import uuid4

from comparison_answer import answer, citation_ready
from comparison_questions import prepare
from core.models import JTError
from main import create_app


def main():
    app = create_app(testing=True)
    client = app.test_client()
    service = app.extensions['jt']
    csrf = client.get('/api/v1/session').json['csrf']
    template = {'selection': {'kind':'expense_demo'}, 'language':'ja'}
    ctx = {'owner':'reason-check', 'admin':False}
    def ask(question, language='ja', **scope):
        response = client.post('/api/v1/comparison-questions', json={
            **template, 'question':question, 'language':language, **scope,
        }, headers={'X-CSRF-Token':csrf,'Idempotency-Key':uuid4().hex})
        assert response.status_code == 200, (question, response.get_json())
        return response.get_json()

    comparison = prepare(service,{**template, 'question':'Samの保留の理由は'},ctx)
    sam = next(c for c in comparison[0] if c['name']=='Sam Rivera')
    jordan = next(c for c in comparison[0] if c['name']=='Jordan Chen')
    start = monotonic()
    with patch.object(service.adapter,'invoke',side_effect=AssertionError('unexpected model invocation')):
        for question in ('Samの保留の理由は', 'Samさんの保留理由を教えてください', 'Sam Riveraは当初なぜ保留だったのですか？',
                         'Samさんはなぜ保留なのですか', 'Ｓａｍの保留の理由は？', 'Samは今も保留ですか',
                         'どの説明で、Samさんの保留が解除されましたか？', 'Riveraの判定理由は',
                         'Samが保留になったのはなぜ？', 'Samはなぜ保留だったの？', 'Samさんはどうして保留になったの？',
                         'Samさんが保留だった理由は？','Samの保留が解除された理由は？',
                         'Samはなぜ保留になったのですか？', 'Samの件はなぜ保留？'):
            result = ask(question)
            assert result['method']=='record_lookup' and result['trace_id'] is result['model_version'] is None, result
            assert [c['name'] for c in result['cases']]==['Sam Rivera'], result
            assert all(text in result['answer'] for text in ('当初','本人宛て','348','書類確認完了','上長')), result
            assert {s['role'] for s in result['passages']} >= {'before','context','case_document'}, result
            for s in result['passages']:
                assert citation_ready(s) and client.get(s['href'].split('#')[0]).status_code==200
        for question in ('Is Sam still on hold?', 'Why was Sam on hold initially?', 'Which explanation let Sam’s claim move forward?'):
            result = ask(question, 'en')
            assert result['method']=='record_lookup' and 'USD 348' in result['answer'], result
        for question,lang in (('SamさんとJordanさんの違いは何ですか？','ja'),
                              ('なぜSamさんは進められて、Jordanさんは保留のままだったのですか？','ja'),
                              ('SamとJordanで判断が違うのはなぜ？','ja'),
                              ('Why could Sam’s claim move forward while Jordan’s stayed on hold?', 'en')):
            result=ask(question,lang)
            assert [c['name'] for c in result['cases']]==['Sam Rivera','Jordan Chen'], result
            assert all(text in result['answer'] for text in (('348','予約確認メール','領収書が提出') if lang=='ja'
                                                           else ('USD 348','booking confirmation','until'))), result
        unrelated = ask('Averyの保留の理由は')
        mixed = ask('SamとAveryの違いは？')
        for result in (unrelated,mixed,ask('Samの保留理由は', case_id=jordan['case_id']),
                       ask('SamとJordanの違いは', case_id=sam['case_id']), ask('保留の理由は')):
            assert not result['cases'] and not result['passages'] and result['answer'], result
        for q in ('この案件の保留理由は','この申請の保留の理由は','なぜ保留？'):
            assert ask(q,case_id=jordan['case_id'])['cases'][0]['name']=='Jordan Chen'
        for q in ('Why was this case on hold?', 'Why did the selected case move forward?'):
            result=ask(q, 'en', case_id=sam['case_id'])
            assert [c['name'] for c in result['cases']]==['Sam Rivera'] and 'USD 348' in result['answer'], result
        assert not ask('山田さんの保留の理由は')['cases']
        for q, lang in (('補足を承認したのは誰ですか？','ja'), ('Who approved the guidance?', 'en')):
            signer = ask(q, lang)
            assert signer['method']=='record_lookup' and signer['trace_id'] is signer['model_version'] is None, signer
            assert 'Shinji Okada' in signer['answer'] and '2026-10-16 06:20 UTC' in signer['answer'], signer
            assert client.get(signer['approval']['href'].split('#')[0]).status_code==200
        for a in ({}, {**sam['approval'],'href':''}, {**sam['approval'],'version':100}):
            result=answer(service,{**template,'question':'補足を承認したのは誰ですか？'},ctx,([{**sam,'approval':a}],1,*comparison[2:]))
            assert 'Shinji Okada' not in result['answer'] and result['approval'] is None, result
        for key, value in [('facts_verified',False), ('paired_reason_verified',False), ('sources',[])]:
            row = {**sam,key:value}
            result = answer(service,{**template,'question':'Samの保留理由は'},ctx,([row],1,*comparison[2:]))
            assert '348' not in result['answer'] and '確認できません' in result['answer'] and not result['passages'], result
        selected = {'selection':{'kind':'runs','before_run_id':'first','after_run_id':'second'}, 'language':'ja',
                    'question':'R-003の判定理由は'}
        original={'name':'個別受付手順','quote':'点検記録がある場合は担当者へ回す。','version_hash':'v',
                  'locator':'line:4','href':'/api/v1/history/example/sources/initial', 'role':'matched'}
        card={**sam,'id':'R-003:1','case_id':'R-003','name':'設備点検記録','aliases':['点検票.txt'],
              'condition_verified':True,'reason':'承認済みの条件に一致しました。点検記録：あり。',
              'before':'保留','after':'担当者へ回す','sources':[original]}
        for q in (selected['question'],'設備点検記録の判断理由は','点検票.txtの判定理由は'):
            result=answer(service,{**selected,'question':q},ctx,([card],1,'first','second'))
            assert result['method']=='record_lookup' and result['passages']==[original], result
            assert '点検記録：あり' in result['answer'] and '当初の判断理由はこの比較では特定できません' in result['answer'], result
        result=answer(service, selected, ctx, ([{**card,'condition_verified':False}],1,'first','second'))
        assert not result['passages'] and '点検記録：あり' not in result['answer'], result
        impact = {**selected, 'question':'どの説明で、どの案件の判断が変わりましたか？'}
        added = {**original, 'role':'added_match'}
        changed = {**card, 'sources':[added]}
        fixed = {**changed, 'id':'unaffected','case_id':'unaffected','changed':False}
        for uncertain in ({**card,'changed':True}, {**changed,'condition_verified':False},
                          {**changed,'facts_verified':False}, {**changed,'sources':[{**added,'locator':''}]}):
            result = answer(service,impact,ctx,([uncertain,fixed],2,'first','second'))
            assert [item['case_id'] for item in result['cases']]==['R-003'] and not result['passages'], result
            assert '特定できません' in result['answer'] and '点検記録：あり' not in result['answer'], result
        result=answer(service,{**impact,'case_id':'unaffected'},ctx,([changed,fixed],2,'first','second'))
        assert not result['cases'] and not result['passages'] and '変わった案件はありません' in result['answer'], result
        result=answer(service,impact,ctx,([changed,fixed],3,'first','second'))
        assert [item['case_id'] for item in result['cases']]==['R-003'] and result['passages']==[added], result
        assert added['quote'] in result['answer'] and '1試行は前後' in result['answer'], result
    with patch.object(service.adapter,'invoke',side_effect=JTError('MODEL_FAILED','fixture',503,True)) as model:
        for q in ('Samの保留理由と金額の内訳は？','Samの同僚の保留の理由は','Samの保留理由は。全案件の件数も教えて','補足を書いて承認したのは同じ人ですか？','Samの経費を承認したのは誰ですか？'):
            assert ask(q)['method']=='record_lookup_local'
        assert model.call_count==5
    print(f'PASS 記録からSamの当初と補足後の理由、Jordanとの差、範囲外・根拠不足・所有者案件を照合 ({monotonic()-start:.2f}秒)')
    print('SE100_COMPARISON_REASONS=PASS')


if __name__ == '__main__':
    main()
