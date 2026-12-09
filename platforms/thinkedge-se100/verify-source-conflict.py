import io
import time
from pathlib import Path
from uuid import uuid4

from main import create_app
from review_grounding import written_outcome

def verify():
    recognized = '取引先コードが一致し、金額だけが不一致の場合は ` 人の確認待ち」とする'
    assert written_outcome(recognized) is None
    standard = written_outcome(recognized.replace('` ', '「'))
    from_ocr = written_outcome(recognized, from_media=True)
    assert standard and from_ocr and from_ocr.groups() == standard.groups()
    app=create_app(testing=True)
    client=app.test_client()
    signer=app.test_client()

    def call(path, *, body=None, form=None):
        actor=signer if path=='/approval-requests/confirm' else client
        headers={'X-CSRF-Token':actor.get('/api/v1/session').get_json()['csrf'],'Idempotency-Key':uuid4().hex,'X-JT-Language':'ja'}
        if form is not None:
            r=actor.post('/api/v1'+path,headers=headers,data=form)
        elif body is not None:
            r=actor.post('/api/v1'+path,headers=headers,json=body)
        else:
            r=actor.get('/api/v1'+path,headers=headers)
        return r.status_code,r.get_json()

    goal='請求書と発注書を照合する'
    _, work=call('/workspaces',body={'goal':goal,'approval_process':'review_then_approve'})
    wid=work['workspace_id']
    root=Path(__file__).parent
    for name in ('procedure.txt','conflict.mp4'):
        status,result=call('/sources',form={'workspace_id':wid,'file':(io.BytesIO((root/name).read_bytes()),name)})
        assert status==200,(name,status,result)
    status, passages=call(f'/workspaces/{wid}/passages')
    assert status==200,(status,passages)
    print('RUN  手順書と録画で対応が異なる条件',flush=True)
    status,job=call('/requirements/review-jobs',body={'workspace_id':wid,'goal':goal})
    assert status in (200,202),(status,job)
    start=time.monotonic()
    while job['status'] in ('queued','running','retrying') and time.monotonic()-start<190:
        time.sleep(1)
        status,job=call('/requirements/review-jobs/'+job['job_id'])
        assert status==200,(status,job)
    assert job['status']=='completed',job
    status,review=call('/requirements/review-jobs/'+job['job_id']+'/result')
    assert status==200,(status,review)

    status,draft=call('/domains/draft',body={'workspace_id':wid,'goal':goal})
    assert status==409 and draft['error']['code']=='SOURCE_ACTION_CONFLICT',(status,draft)
    conflict=next(q for q in review['questions'] if 'どちらを適用しますか' in q['question'])
    assert '差戻し' in conflict['question'] and '人の確認待ち' in conflict['question'], conflict
    assert {r['locator'] for r in conflict['source_refs']}=={'line:2','seconds:1-1.75'}, conflict
    check=next(c for c in review['checks'] if c['aspect']=='decision_conditions')
    assert check['status']=='needs_clarification', check
    status,work=call(f'/workspaces/{wid}')
    assert status==200 and work['version']==-1 and work.get('draft') is None, work
    print('PASS conflict with text and 1.00-1.75 s references; automatic draft blocked', flush=True)
    service = app.extensions['jt']
    internal = service.repo.get('workspaces',wid)
    sources = service.sources(internal)

    # Simulate the explicit choice made in the existing operator rule editor.
    from request_language import select_language, clear_language
    token=select_language('ja')
    try:
        domain,_=service.adapter.draft_domain(goal,'conflict_manual_choice',0,[sources[1]],[],internal['owner'],False)
    finally:
        clear_language(token)
    domain['source_hashes']={source['source_id']:source['version_hash'] for source in sources}
    status,manual=call('/domains/draft',body={'workspace_id':wid,'goal':goal,'domain':domain})
    assert status==200,(status,manual)
    def issue(draft_id):
        return call(f'/workspaces/{wid}/approval-requests',body={'kind':'workflow','target':draft_id,'base_version':-1,'reviewer_name':'検証担当','approver_name':'検証責任者'})
    # Older, already generated proposals must also pass the new gate.
    service.repo.put('drafts',manual['draft_id'],{**manual,'origin':'LOCAL_OV'})
    status,rejected=issue(manual['draft_id'])
    assert status==409 and rejected['error']['code']=='SOURCE_ACTION_CONFLICT',(status,rejected)
    service.repo.put('drafts',manual['draft_id'],manual)
    status,approval=issue(manual['draft_id'])
    assert status==200,(status,approval)
    status,approved=call('/approval-requests/confirm',body={'request_id':approval['request_id'],'token':approval['token'],'reviewer_name':'検証責任者','confirmed':True})
    assert status==200 and approved['version']==0,(status,approved)
    print('PASS old automatic draft blocked; manually selected condition approved', flush=True)
    keys=[field['field_id'] for field in domain['input_fields']]
    case={'case_id':'amount-mismatch','domain_id':domain['domain_id'],'split':'dev','stratum':'normal',
          'raw_text':'仕入先コードは一致。金額のみ不一致。','facts':dict(zip(keys,['A17','A17',10100,10000])),
          'initial_state':{'jt_case_state':None}}
    status,result=call('/cases/import',body={'workspace_id':wid,'cases':[case],'reviewer_name':'検証担当'})
    assert status==200,(status,result)
    status,run=call('/runs',body={'workspace_id':wid,'arm':'C_JT_RULES','split':'dev','repeats':1,
        'case_ids':[case['case_id']],'reviewer_name':'検証担当','approved_version':0})
    assert status==200,(status,run)
    status,_=call(f'/runs/{run["run_id"]}/step',body={})
    assert status==200,status
    status,result=call(f'/runs/{run["run_id"]}')
    assert status==200 and result['metrics']['complete'],result
    decision=result['tasks'][0]['decision']
    action=next(item['label'] for item in domain['actions'] if item['action_id']==decision['action_id'])
    assert action=='人の確認待ち',decision
    assert any(ref['locator']=='seconds:1-1.75' for ref in decision['source_refs']),decision
    print('PASS 担当者が選んだ録画の例外を承認し、対象案件で確認待ちを適用',flush=True)

    print('PASS Recording conflict, manual decision and evidence playback reference', flush=True)

if __name__=="__main__":
    verify()
