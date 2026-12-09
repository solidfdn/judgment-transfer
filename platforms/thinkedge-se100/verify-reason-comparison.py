"""Verify practice comparisons through normal APIs with explicit, synthetic model outputs."""
import json
import os
import sys
import tempfile
from pathlib import Path
from uuid import uuid4


def verify():
    from main import create_app
    from reason_comparison import load_pack, bound_rules
    from reason_packs.search import witness
    app=create_app(testing=True)
    service=app.extensions['jt']
    owner,other=app.test_client(),app.test_client()
    def request(client,path,body=None):
        url='/api/v1/'+path
        if body is None:
            return client.get(url)
        csrf=client.get('/api/v1/session').get_json()['csrf']
        return client.post(url,json=body,headers={'X-CSRF-Token':csrf,'Idempotency-Key':uuid4().hex})
    def ok(path,body=None):
        response=request(owner,path,body)
        assert response.status_code==200,(path,response.status_code,response.get_json())
        return response.get_json()
    wid=ok('workspaces',{'goal':'理由の比較・ソフトウェア試験'})['workspace_id']
    path=f'workspaces/{wid}/reason-comparisons'
    calls=[]
    def read(pack,side,text,answer):
        def processor(prompt,schema,limit):
            payload=json.loads(prompt.split('Evidence (source text, numbered):\n',1)[1])
            assert payload=={'speaker_note':text} and len(payload)==1
            assert all(marker not in prompt for marker in ('observed_key','approved_rules','search_domains','training.json'))
            calls.append(text)
            return json.dumps(answer,ensure_ascii=False),4
        service.adapter.processor=processor
        return ok(path+'/read',{'pack':pack,'side':side,'text':text})
    def interpret(pack,side,text,choices):
        established={key:{'choice':value,'quote':text} for key,value in choices.items()}
        result=read(pack,side,text,{'bindings':established})
        assert result['state']=='unconfirmed',result
        for bound in result['bindings'].values():
            assert text[bound['start_cp']:bound['end_cp']]==bound['quote']
        return result
    def compare(pack,a,b):
        req={'pack':pack,'reads':{'predecessor':a['read_id'],'successor':b['read_id']}}
        assert request(owner,path,req).get_json()['error']['code']=='CONFIRMATION_REQUIRED'
        return ok(path,{**req,'confirmed':True})
    terms={'HALF_GENERAL':'published','SWIM_INDIVIDUAL':'published'}
    a=interpret('masters','predecessor','競技ごとに実施要項を開いて区分を決めます。',terms)
    variants={'year_end':['どの種目も年末の年齢です。','両競技とも12月31日を使います。','ハーフと競泳は12月末で見ます。'],
              'may':['どの種目も5月15日に判断します。','両方とも5/15で計算します。','競泳もハーフも大会初日です。'],
              'published':['両方とも要項に従います。','競技ごとの規程で判断します。','ハーフと競泳の規定をそれぞれ使います。']}
    for choice,phrases in variants.items():
        for phrase in phrases:
            b=interpret('masters','successor',phrase,dict.fromkeys(terms,choice))
            saved=compare('masters',a,b);r=saved['result']
            if choice=='published':
                assert r['status']=='NO_WITNESS_IN_DOMAIN'
            else:
                sport='HALF_GENERAL' if choice=='year_end' else 'SWIM_INDIVIDUAL'
                assert r['status']=='FOUND' and r['facts']['discipline']==sport and list(r['diff'])==['birth_date']
                expected=(49,50) if choice=='year_end' else (50,49)
                assert tuple(r['interpretations'][s]['age'] for s in ('predecessor','successor'))==expected
                hypotheses={s:bound_rules(load_pack('masters'),record) for s,record in [('predecessor',a),('successor',b)]}
                audit=witness(load_pack('masters'),hypotheses,load_pack('masters')['history'],full_year=True)['calendar_audit']
                assert audit['enumerated_tuples']==730 and audit['by_group'][sport]['mismatch_days']==230
    for text in ('年齢を見ます。','年末には50歳なのでその区分です。','年齢を見て案内しています。'):
        # One response asks; two plausible but unsupported bindings must also produce a question.
        answer=({'question':'どの種目のどの時点の年齢ですか。'} if text.startswith('年齢を見て')
                else {'bindings':{k:{'choice':'year_end','quote':text} for k in terms}})
        ambiguous=read('masters','successor',text,answer)
        assert ambiguous['state']=='needs_clarification' and ambiguous['question']
        denied=request(owner,path,{'pack':'masters','confirmed':True,'reads':{'predecessor':a['read_id'],'successor':ambiguous['read_id']}})
        assert denied.get_json()['error']['code']=='CLARIFICATION_REQUIRED'
    for text,wrong in (
        ('ハーフは5月15日時点、競泳は12月31日時点です。',{'HALF_GENERAL':'year_end','SWIM_INDIVIDUAL':'may'}),
        ('両競技とも年末の年齢を使いません。',dict.fromkeys(terms,'year_end'))):
        answer={'bindings':{key:{'choice':choice,'quote':text} for key,choice in wrong.items()}}
        rejected=read('masters','successor',text,answer)
        assert rejected['state']=='needs_clarification' and rejected['question'],rejected
    assert ok(path)['comparisons'].get('masters') is None
    p=interpret('expense','predecessor','私は本人負担の額を確かめます。',{'amount':'personal'})
    s=interpret('expense','successor','領収書の合計と照合します。',{'amount':'gross'})
    r=compare('expense',p,s)['result']
    assert r['status']=='FOUND' and r['interpretations']['predecessor']['action']=='REQUEST_CORRECTION' and r['interpretations']['successor']['action']=='FORWARD_MANAGER'
    assert request(other,path).status_code==404
    assert ok('workspaces/'+wid)['version']==-1 and len(calls)==17
    print('SE100_REASON_COMPARISON_API=PASS sports_variants=12 extra_scope_and_negation_guards=2 separate_speaker_inputs=true expense_switch=true generated_model_outputs=SIMULATED')
    print('SE100_SPORTS_REFERENCE=PASS combinations=730 differing_dates=230')


if __name__=='__main__':
    with tempfile.TemporaryDirectory(prefix='jt-reason-test-') as folder:
        os.environ.update(JT_MODE='LOCAL_OV',JT_DATA=folder,JT_STORE='local',JT_BUCKET='',JT_SESSION_SECRET=uuid4().hex)
        sys.path.insert(0,str(Path(__file__).resolve().parent/'app'))
        verify()
