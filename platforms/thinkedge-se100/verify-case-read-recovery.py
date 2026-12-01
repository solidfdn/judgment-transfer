"""Verify ordinary labeled files and a retained original after interrupted local inference."""
import io
from pathlib import Path
from runpy import run_path
from unittest.mock import patch
from uuid import uuid4

from core.models import JTError
from help_center import CONTENT
from main import create_app


def main():
    app = create_app(testing=True)
    owner = app.test_client()
    other = app.test_client()
    csrf = owner.get('/api/v1/session').json['csrf']
    service = app.extensions['jt']
    def post(path, *, body=None, form=None, status=200):
        r = owner.post('/api/v1' + path, json=body, data=form, headers={
            'X-CSRF-Token': csrf, 'Idempotency-Key': uuid4().hex, 'X-JT-Language':'ja'})
        assert r.status_code == status, (path, r.status_code, r.get_json())
        return r.get_json()

    kit = CONTENT['ja']['kits']['key-return']
    wid = post('/workspaces', body={'goal':kit['intro'], 'approval_process':'review_then_approve'})['workspace_id']
    for doc in kit['documents'].values():
        if doc['group'] == 'procedure':
            post('/sources', form={'workspace_id':wid, 'file':(io.BytesIO(doc['text'].encode()), doc['filename'])})
    post('/requirements/review', body={'workspace_id':wid, 'goal':kit['intro']})
    draft = post('/domains/draft', body={'workspace_id':wid})
    tools = run_path(str(Path(__file__).with_name('verify-starter-workflow.py')))
    tools['confirm'](post, tools['api_client'](app,'ja'), wid, 'workflow', draft['draft_id'], -1)
    def read(cid, text, status=200):
        return post('/cases/read', form={'workspace_id':wid, 'case_id':cid,
                    'file':(io.BytesIO(text.encode()), cid + '.txt')}, status=status)

    ordinary = '受付までの経過分数: 0\n受取時刻: No\n代替受領票: あり\n当番責任者の確認: なし\n鍵番号: Yes'
    with patch.object(service.adapter, 'processor', side_effect=AssertionError('unexpected inference')):
        observed = read('ordinary-labeled', ordinary)
        assert observed['case']['facts'] == dict(key_recorded=True, time_recorded=False,
            substitute_receipt=True, supervisor_confirmed=False, elapsed_minutes=0), observed
        modified = read('different-file', ordinary.replace('鍵番号: Yes','鍵番号: 不明')
                        .replace('代替受領票: あり','代替受領票: あり得る').replace('受取時刻: No','受取時刻: No evidence'))
        assert modified['case']['facts'] == dict(key_recorded=None, time_recorded=None,
            substitute_receipt=None, supervisor_confirmed=False, elapsed_minutes=0), modified

    raw = 'Seven minutes elapsed before reception. The remaining entries need confirmation.'
    with patch.object(service.adapter,'processor',side_effect=JTError('MODEL_FAILED','stopped',503,True)):
        readout = read('new-document', raw)
    assert readout['read_failure'] == 'MODEL_FAILED' and readout['status'] == 'DRAFT'
    assert readout['observations'] == [] and all(v is None for v in readout['case']['facts'].values())
    trace = service.repo.get('traces', readout['trace_id'])
    assert trace['error'] == 'MODEL_FAILED' and 'result' not in trace
    sid = readout['sources'][0]['source_id']
    url = f'/api/v1/workspaces/{wid}/sources/{sid}'
    assert owner.get(url).data == raw.encode() and other.get(url).status_code in (403,404)
    case = readout['case']
    case['facts']['elapsed_minutes'] = 7  # Read from the original by the test reviewer.
    post('/cases/confirm', body={'workspace_id':wid,'case_draft_id':readout['case_draft_id'],
                                'case':case,'reviewer_name':'担当者'})
    saved = service.repo.get('case_evidence',wid+'-new-document')
    assert saved['read_failure']=='MODEL_FAILED' and saved['reviewed_case']==case
    record = service.repo.get('history',saved['record_id'])
    assert record['snapshot']['read_failure']=='MODEL_FAILED' and record['snapshot']['trace_id']==trace['trace_id']
    with patch.object(service.adapter,'processor',return_value=('{"o":[{"f":999,"v":true,"s":1}]}', 12)):
        unverifiable = read('untested-input', raw)
        assert unverifiable['read_failure'] == 'MODEL_UNVERIFIED' and not unverifiable['observations']
        assert all(value is None for value in unverifiable['case']['facts'].values())
        rejected = service.repo.get('traces', unverifiable['trace_id'])
        assert rejected['error'] == 'MODEL_UNVERIFIED'
    source_only_text = '新しい案件です。受付までの経過分数は0分です。鍵番号の記載は照合中です。'
    with patch.object(service.adapter,'processor',side_effect=JTError('MODEL_FAILED','stopped',503,True)):
        source_only = read('source-only',source_only_text)
    assert source_only['read_failure']=='MODEL_FAILED' and source_only['read_recovery']=='source_only'
    assert source_only['case']['facts']['elapsed_minutes']==0
    assert len(source_only['observations'])==1 and source_only['observations'][0]['status']=='OBSERVED'
    assert source_only['observations'][0]['source_refs'][0]['quote'] in source_only_text
    cross_source = {'observations': [observed['observations'][0]]}
    with patch.object(service.adapter,'invoke',return_value=(cross_source, rejected)):
        assert read('wrong-source',raw,422)['error']['code']=='CASE_EXTRACTION_UNVERIFIED'
    print('PASS 原本の保全・手動確認・失敗履歴・別利用者のアクセス境界、日英の真偽値と0・不明')
    print('SE100_CASE_READ_RECOVERY=PASS')

if __name__ == '__main__':
    main()
