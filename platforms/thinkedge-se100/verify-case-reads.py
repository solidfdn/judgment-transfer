"""Verify saved SE100 case reads across reconnects, originals, and human confirmation."""
import io
import json
import re
from pathlib import Path
from runpy import run_path
from threading import Event
from time import monotonic, sleep
from unittest.mock import patch
from uuid import uuid4

from PIL import Image
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from core.models import JTError
from help_center import CONTENT
from main import create_app


def main():
    app = create_app(testing=True)
    service = app.extensions['jt']
    owner = app.test_client()
    intruder = app.test_client()
    tools = run_path(str(Path(__file__).with_name('verify-starter-workflow.py')))

    def session(client):
        return client.get('/api/v1/session').json['csrf']

    def api_for(client, csrf):
        def call(path, *, body=None, form=None, expected=200):
            headers = {'X-CSRF-Token': csrf, 'X-JT-Language':'ja', 'Idempotency-Key': uuid4().hex}
            if form is not None or body is not None:
                result = client.post('/api/v1'+path, headers=headers, data=form, json=body)
            else:
                result = client.get('/api/v1'+path, headers=headers)
            assert result.status_code == expected, (path, expected, result.status_code, result.get_json())
            return result.get_json()
        return call

    api = api_for(owner, session(owner))
    separate = api_for(intruder, session(intruder))
    kit = CONTENT['ja']['kits']['key-return']
    wid = api('/workspaces', body={'goal':kit['intro'], 'approval_process':'review_then_approve'})['workspace_id']
    for doc in kit['documents'].values():
        if doc['group'] == 'procedure':
            api('/sources', form={'workspace_id':wid, 'file':(io.BytesIO(doc['text'].encode()), doc['filename'])})
    api('/requirements/review', body={'workspace_id':wid, 'goal':kit['intro']})
    domain = api('/domains/draft', body={'workspace_id':wid})
    tools['confirm'](api, separate, wid, 'workflow', domain['draft_id'], -1)
    path = f'/workspaces/{wid}/case-reads'
    request_key = uuid4().hex
    originals = {
        'return.txt': '鍵番号: Yes\n受取時刻: No\n受付までの経過分数: 0\n'.encode(),
        'attachment.txt': '代替受領票: あり\n当番責任者の確認: あり\n受付までの経過分数: 8\n'.encode(),
    }

    def upload(client=api, files=originals, key=request_key, expected=202):
        return client('/case-reads', form={'workspace_id':wid, 'read_key':key,
            'file':[(io.BytesIO(content), name) for name, content in files.items()]},expected=expected)

    def ready(client, did):
        stop = monotonic()+15
        while monotonic() < stop:
            observation = client(path+'/'+did)
            if observation['status'] not in ('QUEUED','READING'):
                assert observation['status'] == 'DRAFT', observation
                return observation
            sleep(.04)
        raise AssertionError('Case read did not become ready: ' + did)

    gate, started = Event(), Event()
    original_method = service.adapter.read_fields

    def controlled(fields, sources, **kwargs):
        started.set()
        assert gate.wait(10)
        return original_method(fields,sources,**kwargs)

    with patch.object(service.adapter,'read_fields',side_effect=controlled) as reader,         patch.object(service.adapter,'processor',side_effect=AssertionError('Labeled evidence must not reach the model')):
        first = upload()
        did = first['case_draft_id']
        assert started.wait(3)
        queued_original = {'first.txt':b'Equipment handover',
                           'second.txt':'受付までの経過分数: 0\n鍵番号: Yes'.encode()}
        queued = upload(files=queued_original,key=uuid4().hex)
        assert queued['status']=='QUEUED'
        duplicate = upload()
        assert duplicate['case_draft_id'] == did
        changed_files = {**originals,'third.txt':'受付までの経過分数: 12'.encode()}
        assert upload(files=changed_files,expected=409)['error']['code']=='IDEMPOTENCY_CONFLICT'
        assert separate(path,expected=404)['error']['code']=='NOT_FOUND'
        assert separate(path+'/'+did,expected=404)['error']['code']=='NOT_FOUND'
        # A fresh browser tab holds the same signed owner session, with no upload state.
        reopened = app.test_client()
        cookie = owner.get_cookie(app.config['SESSION_COOKIE_NAME'])
        reopened.set_cookie(cookie.key,cookie.value)
        again = api_for(reopened,session(reopened))
        assert [item['status'] for item in again(path)['reads']] == ['QUEUED','READING']
        assert service.repo.get('workspaces',wid)['case_ids']==[]
        for sid, data in zip(service.repo.get('case_drafts',did)['source_ids'],originals.values(),strict=True):
            assert owner.get(f'/api/v1/workspaces/{wid}/sources/{sid}').data==data
        gate.set()
        result = ready(again,did)
        later = ready(again,queued['case_draft_id'])
        assert later['case']['facts']['elapsed_minutes'] == 0
        assert reader.call_count==2, reader.call_count
    rows = {o['field_id']:o for o in result['observations']}
    assert result['case']['facts'] == {
        'key_recorded':True, 'time_recorded':False, 'substitute_receipt':True,
        'supervisor_confirmed':True, 'elapsed_minutes':None},result
    conflict = rows['elapsed_minutes']
    assert conflict['status']=='UNRESOLVED' and [r['quote'] for r in conflict['source_refs']] == [
        '受付までの経過分数: 0','受付までの経過分数: 8'], conflict
    assert len({ref['source_id'] for ref in conflict['source_refs']})==2
    case = result['case']
    case['facts']['elapsed_minutes'] = 8  # The test reviewer chooses the evidence from the attachment.
    draft_edit = {key:case[key] for key in ('facts','initial_state','stratum','raw_text')}
    draft_edit['title'] = '途中で保存した案件名'
    review_path = path+'/'+did+'/review'
    save_request = {'input':draft_edit,'revision':0}
    assert separate(review_path,body=save_request,expected=404)['error']['code']=='NOT_FOUND'
    assert again(review_path,body=save_request)['review_revision']==1
    assert again(review_path,body=save_request)['review_revision']==1  # Safe after loss of the response.
    altered = {**draft_edit,'title':'別のタブで入力'}
    assert again(review_path,body={'input':altered,'revision':0},expected=409)['error']['code']=='VERSION_CONFLICT'
    assert again(review_path,body={'input':{**altered,'facts':{**case['facts'],'elapsed_minutes':'8'}},
                                  'revision':1},expected=400)['error']['code']=='INVALID_INPUT'
    pending = again(path+'/'+did)
    assert pending['review_input']==draft_edit and pending['case']['facts']['elapsed_minutes'] is None
    assert pending['review_revision']==1 and service.repo.get('workspaces',wid)['case_ids']==[]
    approved = again('/cases/confirm',body={'workspace_id':wid,'case_draft_id':did,
                                           'case':case,'reviewer_name':'照合担当者'})
    persisted = service.repo.get('case_evidence',wid+'-'+case['case_id'])
    assert approved['status']=='CONFIRMED' and persisted['source_hashes']==result['source_hashes']
    assert 'review_input' not in persisted and 'review_input' not in service.repo.get('case_drafts',did)
    assert [s['source_id'] for s in service.repo.get('history',persisted['record_id'])['source_metadata']]==result['source_ids']
    assert did not in [item['case_draft_id'] for item in again(path)['reads']]
    print('PASS 別々の2原本、0と8の矛盾を両方引用、再接続、並行受付、重複送信、別利用者の拒否、確定と履歴',flush=True)

    # Force a first reader exit and then reconstruct the app using the same data directory.
    def interrupted(*unused, **kwargs):
        raise JTError('MODEL_BUSY','Another operation is using the model.',429,True)
    unknown_original = {'original.txt':'受付までの経過分数: 0\n鍵番号: Yes'.encode()}
    with patch.object(service.adapter,'read_fields',side_effect=interrupted):
        started = upload(files=unknown_original,key=uuid4().hex)
        recovery_id = started['case_draft_id']
        deadline = monotonic()+4
        while monotonic()<deadline:
            saved = service.repo.get('case_drafts',recovery_id)
            if saved.get('read_after'):
                break
            sleep(.03)
        assert saved['status']=='QUEUED' and saved.get('read_after')
    # A restarted process sees an old interrupted lease. No re-upload is available.
    service.repo.put('case_drafts',recovery_id,{**saved,'status':'READING','read_until':0})
    restarted = create_app(testing=True)
    browser = restarted.test_client()
    browser.set_cookie(cookie.key,cookie.value)
    restored = api_for(browser,session(browser))
    read = ready(restored,recovery_id)
    assert read['case']['facts']['elapsed_minutes']==0 and len(read['sources'])==1
    assert browser.get(f'/api/v1/workspaces/{wid}/sources/{read["sources"][0]["source_id"]}').data==next(iter(unknown_original.values()))
    print('PASS マシン処理中の順番待ち、期限切れの処理を保存済み原本から復旧',flush=True)

    mixed = dict(unknown_original)
    image = io.BytesIO()
    Image.new('RGB',(24,24),'white').save(image,'PNG')
    mixed['unreadable.png']=image.getvalue()

    def no_ocr(*args):
        raise JTError('EDGE_MEDIA_UNREADABLE','Unreadable image.',422)

    with patch.object(service.adapter.media,'extract',side_effect=no_ocr):
        accepted = upload(files=mixed,key=uuid4().hex)
        draft = ready(again,accepted['case_draft_id'])
    assert set(draft['unreadable_sources']) == {draft['sources'][1]['source_id']}
    assert all(value is None for value in draft['case']['facts'].values())
    assert any(o['status']=='INFERRED' and o['value']==0 for o in draft['observations'])
    assert owner.get(f'/api/v1/workspaces/{wid}/sources/{draft["sources"][1]["source_id"]}').data==mixed['unreadable.png']
    print('PASS 読み取れなかった画像の原本保全と、他の原本の値を要確認に変更',flush=True)

    legacy = again('/cases/read', form={'workspace_id':wid,'case_id':'old-unconfirmed',
                    'file':(io.BytesIO(next(iter(unknown_original.values()))),'older.txt')})
    legacy_id = legacy['case_draft_id']
    saved_legacy = service.repo.get('case_drafts',legacy_id)
    saved_legacy.pop('async_read',None)
    service.repo.put('case_drafts',legacy_id,saved_legacy)
    assert any(row['case_draft_id']==legacy_id for row in again(path)['reads'])
    assert ready(again,legacy_id)['case']==legacy['case']

    # One actual selectable-text PDF, beside a TXT application in the same job.
    writer = PdfWriter()
    page = writer.add_blank_page(595,842)
    font = DictionaryObject({NameObject('/Type'):NameObject('/Font'),
                             NameObject('/Subtype'):NameObject('/Type1'),
                             NameObject('/BaseFont'):NameObject('/Helvetica')})
    page[NameObject('/Resources')] = DictionaryObject({NameObject('/Font'):
        DictionaryObject({NameObject('/F1'):font})})
    stream = DecodedStreamObject()
    stream.set_data(b'BT /F1 16 Tf 35 796 Td (Elapsed minutes before reception: 7 minutes.) Tj ET')
    page[NameObject('/Contents')] = writer._add_object(stream)
    pdf = io.BytesIO()
    writer.write(pdf)

    def from_pdf(prompt, shape, limit):
        assert set(shape['properties'])=={'elapsed_minutes'},shape
        number = int(re.search(r'\[(\d+)\] \(file 2\) "Elapsed minutes',prompt)[1])
        return json.dumps({'elapsed_minutes':{'v':7,'s':number}}),1

    with patch.object(service.adapter,'processor',side_effect=from_pdf):
        mixed_job=upload(files={'application.txt':'鍵番号: Yes\n受取時刻: No\n代替受領票: あり\n当番責任者の確認: なし'.encode(),
                               'receipt.pdf':pdf.getvalue()},key=uuid4().hex)
        result=ready(again,mixed_job['case_draft_id'])
    observation = next(o for o in result['observations'] if o['field_id']=='elapsed_minutes')
    assert observation['status']=='INFERRED' and observation['value']==7 and result['case']['facts']['elapsed_minutes'] is None
    reference = observation['source_refs'][0]
    assert reference['source_id']==result['sources'][1]['source_id'] and reference['locator']=='page:1'
    assert owner.get(f'/api/v1/workspaces/{wid}/sources/{reference["source_id"]}').data==pdf.getvalue()
    print('PASS .18で受け付けた未確定の案件を再表示、TXTと選択可能なPDFのページ出典（試験応答）',flush=True)
    again('/runs', body={'workspace_id':wid,'arm':'C_JT_RULES','split':'dev','repeats':1,
                        'approved_version':0,'case_ids':[case['case_id']], 'reviewer_name':'照合担当者'})
    locked = next(row for row in again(path)['reads'] if row['case_draft_id']==legacy_id)
    assert locked['status']=='LOCKED' and locked['sources'][0]['name']=='older.txt'
    assert owner.get(f'/api/v1/workspaces/{wid}/sources/{locked["sources"][0]["source_id"]}').data==next(iter(unknown_original.values()))
    print('PASS 未確定の入力を保管、再送・別タブ・別所有者の境界、確定後に仮入力を除去、検証開始後の原本参照',flush=True)
    print('SE100_CASE_READ_QUEUE=PASS',flush=True)


if __name__ == '__main__':
    main()
