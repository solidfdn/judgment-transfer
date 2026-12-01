"""Exercise a new on-device workflow from unregistered instructions to a reviewed action."""
import io
import time
from pathlib import Path
from runpy import run_path
from uuid import uuid4

from main import create_app

GOAL = '貸出票と返却票で機材の返却を確認する'
DOCUMENT = """持ち出し機材の返却確認手順
貸出票の機材番号と返却票の機材番号、貸出数量と返却数量を照合する。
すべての項目が一致する場合は「返却確認へ回す」。
いずれかが不一致の場合は「返却票を再照合する」。
必要な項目が未記載の場合は「保留」。
例外として、機材番号が一致し、数量だけが不一致の場合は「人の確認待ち」とする。
"""
CASES = {
    'zero-match': ('DEK-93', 0, 0, None, '返却確認へ回す'),
    'identifier-mismatch': ('DEK-52', 3, 3, None, '返却票を再照合する'),
    'quantity-only': ('DEK-93', 3, 2, None, '人の確認待ち'),
    'quantity-missing': ('DEK-93', 3, None, None, '確認待ち'),
    'conflicting-originals': ('DEK-93', 3, 3, 2, '確認待ち'),
}


def wait_status(api, path, initial, active, timeout=210):
    stop = time.monotonic()+timeout
    record = initial
    while record['status'] in active and time.monotonic() < stop:
        time.sleep(.15 if timeout < 30 else .6)
        record = api(path)
    return record


def main():
    app = create_app(testing=True)
    tools = run_path(str(Path(__file__).with_name('verify-starter-workflow.py')))
    api = tools['api_client'](app,'ja')
    approver = tools['api_client'](app,'ja')
    wid = api('/workspaces',body={'goal':GOAL,'approval_process':'review_then_approve'})['workspace_id']
    procedure = api('/sources', form={'workspace_id':wid, 'file':(io.BytesIO(DOCUMENT.encode()), 'equipment-procedure.txt')})
    queued = api('/requirements/review-jobs',body={'workspace_id':wid,'goal':GOAL},expected=(200,202))
    job = wait_status(api,'/requirements/review-jobs/'+queued['job_id'],queued,('queued','running','retrying'))
    assert job['status']=='completed',job
    review = api('/requirements/review-jobs/'+job['job_id']+'/result')
    assert review['goal']==GOAL,review
    draft = api('/domains/draft',body={'workspace_id':wid})
    domain = draft['domain']
    assert len(domain['input_fields'])==4 and all(r['approved_by'] is None for r in domain['rules']),domain
    assert all(r['source_refs'] and all(ref['version_hash']==procedure['version_hash'] for ref in r['source_refs'])
               for r in domain['rules']),domain
    keys = [f['field_id'] for f in domain['input_fields']]
    labels = {row['action_id']:row['label'] for row in domain['actions']}
    params = {'workspace_id':wid,'arm':'C_JT_RULES','case_ids':list(CASES),'split':'dev',
              'repeats':1,'reviewer_name':'機材管理担当者','approved_version':0,'plan_comparison':True}
    assert api('/runs',body=params,expected=409)['error']['code']=='STALE'
    tools['confirm'](api,approver,wid,'workflow',draft['draft_id'],-1)

    for cid,(equipment,lent,returned,conflict,_) in CASES.items():
        texts = [f'貸出票の機材番号: DEK-93\n貸出数量: {lent}\n',
                 f'返却票の機材番号: {equipment}\n' + (f'返却数量: {returned}\n' if returned is not None else '')]
        if conflict is not None:
            texts.append(f'返却数量: {conflict}\n')
        accepted = api('/case-reads',form={'workspace_id':wid,'case_id':cid,'read_key':uuid4().hex,
                       'file':[(io.BytesIO(t.encode()),f'{cid}-{i}.txt') for i,t in enumerate(texts,1)]},expected=202)
        path = f'/workspaces/{wid}/case-reads/'+accepted['case_draft_id']
        result = wait_status(api,path,accepted,('QUEUED','READING'),15)
        assert result['status']=='DRAFT' and len(result['sources'])==len(texts),result
        facts = dict(zip(keys,('DEK-93',equipment,lent,returned if conflict is None else None),strict=True))
        assert result['case']['facts']==facts,result
        if conflict is not None:
            refs = next(o for o in result['observations'] if o['field_id']==keys[-1])['source_refs']
            assert [r['quote'] for r in refs]==['返却数量: 3','返却数量: 2'],refs
        assert not any(r['status']=='INFERRED' for r in result['observations'])
        api('/cases/confirm',body={'workspace_id':wid,'case_draft_id':result['case_draft_id'],
                                   'case':result['case'],'reviewer_name':'機材管理担当者'})

    run = api('/runs',body=params)
    for _ in CASES:
        api(f'/runs/{run["run_id"]}/step',body={})
    completed = api(f'/runs/{run["run_id"]}')
    actual = {task['case_id']:labels[task['decision']['action_id']] for task in completed['tasks']}
    expected = {cid:row[-1] for cid,row in CASES.items()}
    assert completed['metrics']['complete'] and actual==expected,(actual,expected)
    quantity = next(task['decision'] for task in completed['tasks'] if task['case_id']=='quantity-only')
    assert any(ref['locator']=='line:6' and '数量だけが不一致' in ref['quote'] for ref in quantity['source_refs']),quantity
    print('PASS 初見の機材返却業務。手順の整理、責任者の承認、複数原本、0・未記載・矛盾・例外の5案件',flush=True)
    print('SE100_EQUIPMENT_WORKFLOW=PASS',flush=True)


if __name__=='__main__':
    main()
