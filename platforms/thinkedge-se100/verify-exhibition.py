"""Check the released guide, starter downloads and the public exhibit without a network."""
import hashlib
import json
from html.parser import HTMLParser
from io import BytesIO
from uuid import uuid4
from unittest.mock import patch
from zipfile import ZipFile

import config
from comparison_questions import public_comparison
from core.models import JTError
from expense_demo_replay import HUMAN_HASH, SOURCE_HASH
from help_center import CONTENT, WORKSPACE
from main import create_app


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'a' and 'href' in attrs:
            self.urls.append(attrs['href'])


def verify_downloads(client, base_url, expected_url):
    count = 0
    for lang, help_text in CONTENT.items():
        guide = '00_はじめに.html' if lang == 'ja' else '00_Start_Here.html'
        for topic in ('', 'starter-kits', *help_text['topics']):
            assert client.get(f'/help/{topic}?lang={lang}', base_url=base_url).status_code == 200
        for kit, content in help_text['kits'].items():
            page = f'/help/starter-kits/{kit}'
            detail = client.get(f'{page}?lang={lang}', base_url=base_url)
            assert detail.status_code == 200
            response = client.get(f'{page}/download?lang={lang}', base_url=base_url)
            assert response.status_code == 200
            name = f'JT_SE100_Starter_{kit}_{lang}_v{config.VERSION}.zip'
            assert 'filename=' + name in response.headers['Content-Disposition']
            assert f'download="{name}"'.encode() in detail.data
            with ZipFile(BytesIO(response.data)) as bundle:
                assert bundle.testzip() is None and len(bundle.namelist()) == 11
                links = Links()
                links.feed(bundle.read(guide).decode())
                expected = expected_url + '?lang=' + lang + '#workbench'
                assert expected in links.urls, (expected, links.urls)
                assert [url for url in links.urls if url.startswith(('http:', 'https:'))] == [expected]
                for key, document in content['documents'].items():
                    individual = client.get(f'{page}/files/{key}?lang={lang}', base_url=base_url)
                    name = document['folder'] + '/' + document['filename']
                    assert individual.status_code == 200 and individual.data == bundle.read(name)
            count += 1
    return count


def verify_canonical_kits():
    # Published JT 1.0.98 contents. Platform-specific connection instructions can evolve independently.
    expected = {
        ('ja', 'key-return'): '776cbe08a7a592f23f6d1d6446fd5fc745137995d1ccfceb9f4c19d9b369fea5',
        ('ja', 'invoice-routing'): '64c1e4c7bcb5a07dbe327d5772e7e3e577a87b656e90a73f53e2809f5acce469',
        ('en', 'key-return'): 'f86e372744e2d6d1bb988ca466e324b5fb242d27ff1f11758c40b9ada89ba609',
        ('en', 'invoice-routing'): '17c8997e7618c131a86053e59b59b16cdf3ccac83b057fb4a28e26d59c0c6827',
    }
    for (lang, name), checksum in expected.items():
        kit = CONTENT[lang]['kits'][name]
        original = {key: kit[key] for key in ('documents', 'case_columns', 'new_cases', 'answers')}
        encoded = json.dumps(original, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
        assert hashlib.sha256(encoded).hexdigest() == checksum, (lang, name, 'GC 1.0.98 kit content changed')
    print('PASS GC 1.0.98 原文・案件の入力表・期待する判定を日英4セットで照合')


def main():
    verify_canonical_kits()
    app = create_app(testing=True)
    client = app.test_client()
    service = app.extensions['jt']
    assert client.get('/api/v1/health').json['mode'] == 'LOCAL_OV'
    for url in ('http://localhost:8090', 'https://se100-office.example:8443'):
        assert verify_downloads(client, url, url + '/') == 4
    print('PASS 取説の日英各7画面、日英4種類のZIPと個別TXT、SE100を開く開始リンク')

    page = client.get('/?lang=ja').get_data(as_text=True)
    assert 'Google Cloud record · Travel expenses' in page and 'id="entry-recorded-claims"' in page
    assert '.entry-record' not in client.get('/assets/se100-workspace.css').get_data(as_text=True)
    for route in ('/assets/demo/index.html','/assets/experience/index.html','/assets/review/index.html'):
        assert client.get(route).status_code == 200, route
    saved = client.get('/api/v1/demo/expense')
    record = saved.get_json()
    assert saved.status_code == 200 and record['archive_origin'] == 'GOOGLE_CLOUD'
    assert service.repo.get('public_demo','expense_receipt139') is None
    assert record['question_trace_id'] and record['guidance_trace_id'] and record['baseline_run_id'] and record['after_run_id']
    pairs = [case for case in record['cases'] if case['split'] == 'dev']
    changed = [case['facts']['claimant_name'] for case in pairs if case['before'] != case['after']]
    assert changed == ['Sam Rivera']
    assert [sum(case[key]=='ready_for_approval' for case in pairs) for key in ('before','after')] == [1,2]
    holdouts = [case for case in record['cases'] if case['split'] == 'holdout']
    assert [(case['facts']['claimant_name'].split()[0],case['after']) for case in holdouts] == [
        ('Casey','ready_for_approval'),('Jamie','return_for_correction')]
    assert any(case.get('replay',{}).get('kind') == 'BOOKING_CONFIRMATION_ONLY' for case in pairs)

    for lang in ('ja','en'):
        for version, line in ((SOURCE_HASH,10),(HUMAN_HASH,1)):
            original = client.get(f'/api/v1/demo/expense/sources/{version}?lang={lang}&line={line}')
            assert original.status_code == 200 and b'id="passage"' in original.data
            if version == HUMAN_HASH:
                assert record['reviewer_name'].encode() in original.data and b'v1' in original.data
        cards, total, before, after = public_comparison(service.repo, lang, on_device=True)
        assert (total,before,after) == (4,record['baseline_run_id'],record['after_run_id'])
        sam = next(card for card in cards if card['name']=='Sam Rivera')
        assert sam['changed'] and sam['facts_verified'] and not sam['condition_verified']
        assert sam['approval']['version'] == 1 and sam['facts']['claimed_amount'] == 348
        for ref in sam['sources']:
            resource = client.get(ref['href'].split('#')[0])
            assert resource.status_code == 200, ref
            if ref['role'] == 'case_document':
                assert resource.data.startswith(b'%PDF-')
    assert client.get(f'/api/v1/demo/expense/sources/{SOURCE_HASH}?line=999').status_code == 404
    assert client.get('/api/v1/demo/expense/sources/'+'0'*64).status_code == 404
    print('PASS 経費比較4件、未使用2件、予約確認メール、原本と承認版、ローカル事例3画面')

    csrf = client.get('/api/v1/session').json['csrf']
    def ask(question='SamさんとJordanさんの違いを、それぞれの提出書類に触れて説明してください。', lang='ja', **scope):
        return client.post('/api/v1/comparison-questions', json={
            'selection': {'kind':'expense_demo'}, 'language':lang,
            'question':question, **scope,
        }, headers={'X-CSRF-Token':csrf,'Idempotency-Key':uuid4().hex})
    ja_count = '補足の承認前後で判断が変わったのは何件ですか？'
    en_count = 'How many cases changed after the guidance?'
    for question, lang, number in ((ja_count, 'ja', '4件中1件'), ('判断が変わったのは何件？', 'ja', '4件中1件'),
                                   ('何件の案件で判断が変わりましたか？', 'ja', '4件中1件'),
                                   ('補足後に判断が変わった案件は何件ですか？', 'ja', '4件中1件'),
                                   (en_count, 'en', '1 of 4 claims'),
                                   ('How many cases changed after the guidance was approved?', 'en', '1 of 4 claims')):
        response = ask(question, lang)
        answer = response.get_json()
        assert response.status_code == 200 and number in answer['answer'], answer
        assert answer['method'] == 'record_lookup' and answer['model_version'] is answer['trace_id'] is None
        assert [card['name'] for card in answer['cases']] == ['Sam Rivera']
        assert answer['cases'][0]['sources'] and answer['after_run_id'] == record['after_run_id']
    with patch.object(service.adapter,'invoke',side_effect=JTError('MODEL_FAILED','fixture',503,True)) as model:
        for question, lang, scope in (
                (ja_count, 'ja', {'case_id':sam['case_id']}),
                ('本人宛てに限り、前後で判断が変わったのは何件ですか？', 'ja', {}),
                ('判断が変わらなかったのは何件ですか？', 'ja', {}),
                ('How many cases changed and why?', 'en', {}),
                ('How many cases changed after the guidance for Sam?', 'en', {})):
            response = ask(question, lang, **scope)
            assert response.status_code == 200 and response.json['method'] == 'record_lookup_local'
        assert model.call_count == 5
    print('PASS 変更件数を承認前後の記録から日英で集計（4件中Samの1件）、案件指定・絞り込み・複合質問を区別')
    jordan = next(card for card in cards if card['name']=='Jordan Chen')
    query = {'queries':[{'operation':'explain','group':'all','cases':[sam['case_id'],jordan['case_id']],
                         'fields':[], 'passages':[]}]}
    trace = {'trace_id':'trace_fixture','mode':'LOCAL_OV','settings':{'model':'fixture'},
             'attempts':[{'status':'SUCCEEDED'}]}
    with patch.object(service.adapter,'invoke',return_value=(query,trace)):
        answer = ask()
        assert answer.status_code == 200 and answer.json['method'] == 'local_openvino', answer.json
        assert answer.json['before_run_id'] == record['baseline_run_id']
        assert {'Sam Rivera','Jordan Chen'} == {card['name'] for card in answer.json['cases']}
    with patch.object(service.adapter,'invoke',side_effect=JTError('MODEL_FAILED','fixture',503,True)):
        answer = ask()
        assert answer.status_code == 200 and answer.json['method'] == 'record_lookup_local', answer.json
        assert {'Sam Rivera','Jordan Chen'} == {card['name'] for card in answer.json['cases']}
        assert 'Gemini' not in answer.json['answer']
    bad_plan = {'queries':[{'operation':'count','group':'changed','cases':[], 'fields':[], 'passages':[]}]}
    with patch.object(service.adapter,'invoke',return_value=(bad_plan,trace)):
        answer = ask()
        assert answer.status_code == 200 and answer.json['method'] == 'record_lookup_local', answer.json
        assert {'Sam Rivera','Jordan Chen'} == {card['name'] for card in answer.json['cases']}
    print('PASS 比較への質問、機内モデル用の応答形式、推論失敗時の保存記録照合（モデル応答の試験入力）')
    print('SE100_EXHIBITION_VERIFY=PASS')


if __name__ == '__main__':
    main()
