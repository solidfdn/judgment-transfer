from copy import deepcopy
from io import BytesIO
import json, tempfile
from pathlib import Path
from unittest.mock import Mock
from uuid import uuid4

from adapters.local_ov import OpenVINOAdapter
from main import create_app
from storage.repository import Blobs, LocalRepository
from request_language import select_language, clear_language
INVOICE = '''請求書照合手順書（検証用）
請求書を受け取ったら、請求書の取引先コードと発注書の取引先コード、請求額と発注額を照合する。
両方が一致した場合は「支払確認へ回す」。金額または取引先コードのいずれかに不一致がある場合は「差戻し」とする。照合に必要な項目のいずれかが未記載なら「人の確認待ち」とする。'''

with tempfile.TemporaryDirectory(prefix='jt-audit-') as temp:
    root = Path(temp)
    repo, blobs = LocalRepository(root), Blobs(root)
    adapter = OpenVINOAdapter(repo, blobs, Mock(return_value=(json.dumps({'s':[2,3]}),1)))
    app = create_app(repo, adapter, blobs, testing=True)
    client = app.test_client()
    signer = app.test_client()

    def call(path, body=None, *, form=None, status=200):
        actor = signer if path == '/approval-requests/confirm' else client
        headers = {'X-CSRF-Token': actor.get('/api/v1/session').get_json()['csrf'], 'X-JT-Language': 'ja', 'Idempotency-Key': uuid4().hex}
        if form is not None:
            response = actor.post('/api/v1'+path, data=form, headers=headers)
        elif body is not None:
            response = actor.post('/api/v1'+path, json=body, headers=headers)
        else:
            response = actor.get('/api/v1'+path, headers=headers)
        assert response.status_code == status, (path, response.status_code, response.get_json())
        return response.get_json() if response.is_json else response.get_data()

    wid = call('/workspaces', {'goal':'請求書の照合','approval_process':'review_then_approve'})['workspace_id']
    def upload(name, text, source_id=None):
        form = {'workspace_id':wid, 'file':(BytesIO(text.encode()),name)}
        if source_id is not None:
            form['source_id'] = source_id
        return call('/sources',form=form)
    def request(kind, target, base, status=200):
        return call(f'/workspaces/{wid}/approval-requests',
                    {'kind':kind,'target':target,'base_version':base,'reviewer_name':'監査担当','approver_name':'監査責任者'}, status=status)
    def confirm(doc, status=200):
        return call('/approval-requests/confirm', {'request_id':doc['request_id'],'token':doc['token'],
                     'reviewer_name':'監査責任者','confirmed':True}, status=status)
    def issue(kind,target,base):
        return confirm(request(kind,target,base))
    def work():
        return call(f'/workspaces/{wid}')

    source0 = upload('procedure.txt', INVOICE)
    call('/sources/extract', {'workspace_id':wid})
    draft0 = call('/domains/draft', {'workspace_id':wid}) 
    approval0 = issue('workflow',draft0['draft_id'],-1)
    domain0 = draft0['domain']
    case_id = 'amount-mismatch'
    case = {'case_id':case_id,'domain_id':domain0['domain_id'],'split':'dev','stratum':'normal',
            'raw_text':'取引先コードは一致。金額のみ不一致。','facts':dict(zip(
                [x['field_id'] for x in domain0['input_fields']], ['A17','A17',10100,10000])),
            'initial_state':{'jt_case_state':None}}
    call('/cases/import',{'workspace_id':wid,'cases':[case],'reviewer_name':'監査担当'})
    def create_run(version,historical_baseline=None,status=200):
        payload = {'workspace_id':wid,'arm':'C_JT_RULES','split':'dev','repeats':1,'case_ids':[case_id],
                   'reviewer_name':'監査担当','approved_version':version}
        if historical_baseline is not None:
            payload['baseline_run_id']=historical_baseline
        return call('/runs',payload,status=status)
    def finish_run(r):
        rid=r['run_id']
        call(f'/runs/{rid}/step',{})
        return call(f'/runs/{rid}')
    def outcome(view):
        aid = view['tasks'][0]['decision']['action_id']
        return next(a['label'] for a in view['run']['domain']['actions'] if a['action_id']==aid)

    initial = finish_run(create_run(0))
    rid0=initial['run']['run_id']
    assert outcome(initial)=='差戻し'
    assert work()['status']=='READY'

    revised = INVOICE+'\n例外として、取引先コードが一致し、金額だけが不一致の場合は「人の確認待ち」とする。'
    source1 = upload('revised-procedure.txt', revised)
    assert work()['status']=='STALE'
    assert create_run(0,status=409)['error']['code']=='STALE'
    token = select_language('ja')
    try:
        chosen, _ = adapter.draft_domain(domain0['goal'],domain0['domain_id'],1,[source1],[],repo.get('workspaces',wid)['owner'],False)
    finally:
        clear_language(token)
    chosen['source_hashes'][source0['source_id']]=source0['version_hash']
    draft1 = call('/domains/draft', {'workspace_id':wid, 'domain':chosen})
    issue('workflow',draft1['draft_id'],0)
    current=finish_run(create_run(1))
    assert outcome(current)=='人の確認待ち'
    assert create_run(0, status=409)['error']['code']=='STALE'
    assert request('reuse',0,1,status=409)['error']['code']=='STALE'
    compared=call(f'/comparisons/{rid0}/{current["run"]["run_id"]}')
    assert not compared['comparable'] and not compared['checks']['current_evidence']
    historical=call(f'/runs/{rid0}')
    assert historical['tasks']==initial['tasks']
    assert historical['metrics']['stale'] and historical['metrics']['historical_rule_version']
    assert call(f'/runs/{rid0}/handover')['currency']=='source_changed'
    print('PASS 新しい業務資料の承認後、旧版の実行・再採用と異なる資料での比較を拒否', flush=True)

    source2 = upload('replacement.txt', INVOICE.replace('差戻し','照合のやり直し'),source0['source_id'])
    # Original records can still be downloaded and frozen after a same-ID replacement.
    frozen=call('/history/fix',{'run_id':rid0,'reviewer_name':'監査担当'})
    assert frozen['source_hashes'][source0['source_id']]==source0['version_hash']
    assert call(f'/history/{approval0["record_id"]}/sources/{source0["source_id"]}')==INVOICE.encode()
    assert call(f'/history/{frozen["record_id"]}/sources/{source0["source_id"]}')==INVOICE.encode()
    print('PASS 原本の差し替え後も、旧版の承認・判定記録から当時の原本を参照可能', flush=True)
