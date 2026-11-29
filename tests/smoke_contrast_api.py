import copy
import io
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import uuid


import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'app'))


class Api:
    def __init__(self, client):
        self.client = client
        self.csrf = client.get('/api/v1/session').json['csrf']

    def post(self, path, body, *, key=None, expect=200, language='en'):
        response = self.client.post('/api/v1' + path, json=body, headers={
            'Content-Type': 'application/json', 'Origin': 'http://localhost',
            'X-CSRF-Token': self.csrf, 'Idempotency-Key': key or uuid.uuid4().hex,
            'X-JT-Language': language,
        })
        assert response.status_code == expect, (path, expect, response.status_code, response.json)
        if expect == 200:
            assert 'error' not in response.json, (path, response.json)
        return response.json

    def get(self, path):
        response = self.client.get('/api/v1' + path)
        assert response.status_code == 200, (path, response.status_code, response.json)
        return response.json

    def initialize(self, cases=None):
        workspace = self.post('/workspaces', {'sample': 'invoice_routing'})
        self.post('/domains/approve', {
            'draft_id': workspace['draft']['draft_id'], 'base_version': -1,
            'reviewer_name': 'Local QA',
        })
        body = {'workspace_id': workspace['workspace_id'], 'reviewer_name': 'Local QA'}
        if cases:
            body['case_ids'] = cases
        return workspace['workspace_id'], self.post('/runs', body)['run_id']

    def complete(self, run_id):
        for _ in range(25):
            if self.post('/runs/' + run_id + '/step', {}).get('done'):
                return self.get('/runs/' + run_id)
        raise AssertionError('Run did not finish')


def relevant(data):
    return {key: value for key, value in data.items() if not key.startswith('requests/')}


def run_checks(data_dir):
    from main import app

    client = app.test_client()
    api = Api(client)
    assert api.get('/health')['mode'] == 'MOCK'
    assert client.get('/').status_code == client.get('/help/').status_code == 200
    assert client.get('/assets/demo/index.html').status_code == 200
    assert client.get('/assets/contrast-teaching.js').status_code == 200

    a, b, c, d = ['invoice_routing_dev_' + n for n in ['04', '07', '01', '02']]
    workspace_id, run_id = api.initialize([a, b, c, d])
    path = data_dir / 'state.json'

    def state():
        return json.loads(path.read_text())

    def question(ids, actions=('PROCEED', 'HOLD'), language='en'):
        return {'run_id': run_id, 'initiation': 'contrast', 'same_expert_confirmed': True,
                'language': language, 'observations': [
                    {'case_id': cid, 'action': action} for cid, action in zip(ids, actions)
                ]}

    def reject(body, key=None, expected=None, uri='/questions'):
        before = relevant(state())
        response = client.post('/api/v1' + uri, json=body, headers={
            'X-CSRF-Token': api.csrf, 'Idempotency-Key': key or uuid.uuid4().hex,
        })
        assert 400 <= response.status_code < 500, (response.status_code, response.json)
        assert relevant(state()) == before, response.json
        if expected:
            assert response.json['error']['code'] == expected, response.json
        return response

    payload = question([a, b])
    invalid = dict(payload, same_expert_confirmed=False)
    malformed = dict(payload, observations=[{'case_id': a, 'action': 'APPROVE'}, payload['observations'][1]])
    duplicate = question([a, a])
    agreement = question([a, b], ('PROCEED', 'PROCEED'))
    unsupported = question([a, 'invoice_routing_dev_08'])
    for name, body in [('no attestation', invalid), ('invalid decision', malformed), ('same case', duplicate),
                       ('same decision', agreement), ('out-of-run case', unsupported), ('incomplete run', payload)]:
        response = reject(body)
        print('rejected', name, response.json['error']['code'], response.status_code)

    run = api.complete(run_id)
    assert run['metrics']['counts']['COMPLETED'] == 4, run['metrics']
    assert run['metrics']['result_kind'] == 'SIMULATION'
    failed_key = uuid.uuid4().hex
    first_failure = reject(question([a, c]), failed_key, 'INCOMPARABLE_CASES')
    replay = reject(question([a, c]), failed_key, 'INCOMPARABLE_CASES')
    assert (first_failure.status_code, first_failure.json) == (replay.status_code, replay.json)

    repo = app.extensions['jt'].repo
    blobs = app.extensions['jt'].blobs
    from adapters.evidence import inspect_file
    from core.models import digest
    refs = []
    for cid, value in [(a, True), (b, False)]:
        text = ('Delivery reference was different.' if value else 'Delivery reference was the same.').encode()
        metadata, _ = inspect_file(cid + '.txt', text, 'text/plain')
        source_id = 'case_source_' + cid
        blob_id = digest(source_id)
        source = {**metadata, 'source_id': source_id, 'workspace_id': workspace_id,
                  'case_id': cid, 'split': 'dev', 'blob_id': blob_id}
        blobs.put(blob_id, text, 'text/plain')
        repo.put('sources', workspace_id + '-' + source_id, source)
        ref = {'source_id': source_id, 'version_hash': source['version_hash'],
               'locator': 'line:1', 'quote': text.decode()}
        case = repo.get('cases', workspace_id + '-' + cid)
        repo.put('case_evidence', workspace_id + '-' + cid, {
            'status': 'CONFIRMED', 'case_hash': digest(case), 'source_hashes': {source_id: source['version_hash']},
            'observations': [{'field_id': 'distinct_delivery', 'status': 'OBSERVED', 'value': value, 'source_refs': [ref]}],
        })
        refs.append(ref)
    ws_saved = repo.get('workspaces', workspace_id)
    ws_saved['case_source_ids'] = [ref['source_id'] for ref in refs]
    repo.put('workspaces', workspace_id, ws_saved)

    def check_question(result, expected_cases, expected_actions, label):
        assert result['origin'] == 'SAME_EXPERT_CONTRAST', result
        assert result['comparison']['stage'] == 'INITIAL_DECISION', result
        assert result['comparison']['model_mode'] == 'MOCK', result
        assert result['comparison']['same_expert_attestation'] == 'USER_REPORTED', result
        assert result['question']['affected_dev_case_ids'] == expected_cases, result
        assert [x['case_id'] for x in result['comparison']['cases']] == expected_cases, result
        assert [x['observed_action'] for x in result['comparison']['cases']] == expected_actions, result
        assert all(case.get('facts') for case in result['comparison']['cases']), result
        for row in result['comparison']['cases']:
            task = next(t for t in run['tasks'] if t['case_id'] == row['case_id'])
            assert row['recorded_trial_action_id'] == task['decision']['action_id'], row
            assert row['recorded_trial_outcome'] == task['decision']['outcome'], row
        print('saved', label, result['question']['text'])

    previous = state()
    original_blobs = {p.name: p.read_bytes() for p in (data_dir / 'blobs').iterdir()}
    key = uuid.uuid4().hex
    saved = api.post('/questions', payload, key=key)
    check_question(saved, [a, b], ['PROCEED', 'HOLD'], 'both JT held, EN')
    assert saved['question']['source_refs'] == refs, saved['question']
    assert [row['source_refs'] for row in saved['comparison']['cases']] == [[r] for r in refs]
    for ref in refs:
        uri = '/api/v1/workspaces/' + workspace_id + '/sources/' + ref['source_id']
        response = client.get(uri)
        assert response.status_code == 200 and response.data.decode() == ref['quote']
        assert app.test_client().get(uri).status_code == 404
    assert api.post('/questions', payload, key=key) == saved
    qid = saved['question']['question_id']
    assert api.get('/workspaces/' + workspace_id)['question_ids'].count(qid) == 1
    ja_payload = question([c, d], ('PROCEED', 'HOLD'), 'ja')
    result = api.post('/questions', ja_payload, language='ja')
    check_question(result, [c, d], ['PROCEED', 'HOLD'], 'both JT proceeded, JA')
    assert any('\u3040' <= char <= '\u30ff' for char in result['question']['text'])
    after = state()
    for protected in ('sources/', 'domains/', 'receipts/', 'teachings/', 'history/', 'expected/', 'tasks/', 'runs/'):
        before_group = {k: v for k, v in previous.items() if k.startswith(protected)}
        after_group = {k: v for k, v in after.items() if k.startswith(protected)}
        assert before_group == after_group, protected
    assert list((data_dir / 'blobs').iterdir()), 'Sample source should exist'
    ws_now = api.get('/workspaces/' + workspace_id)
    assert ws_now['version'] == 0 and ws_now['approved_count'] == 0
    assert not ws_now['teachings']
    assert {p.name: p.read_bytes() for p in (data_dir / 'blobs').iterdir()} == original_blobs

    existing = api.post('/questions', {'run_id': run_id, 'initiation': 'expert', 'case_ids': [a], 'language': 'en'})
    assert existing['origin'] == 'EXPERT_INITIATED'
    assert api.post('/questions', {'run_id': run_id, 'initiation': 'ai'})['trace_id']
    assert sorted(x.name for x in (data_dir / 'blobs').iterdir()) == sorted(
        v['blob_id'] for k, v in state().items() if k.startswith('sources/')
    )

    outsider = Api(app.test_client())
    outsider.post('/questions', payload, expect=404)

    mock_adapter = app.extensions['jt'].adapter
    with patch.object(mock_adapter, 'propose_contrast', return_value=(
            {'angle': 'CONDITION', 'focus_field_ids': ['invented_field']}, {'trace_id': 'test_bad_plan'})):
        reject(payload, expected='MODEL_FAILED')

    draft = api.post('/teachings', {'question_id': qid, 'base_version': 0,
                                    'human_text': ws_now['example_answer']})
    assert draft['teaching']['approval_state'] == 'DRAFT', draft
    assert api.get('/workspaces/' + workspace_id)['version'] == 0
    teaching_id = draft['teaching']['teaching_id']

    original = state()
    task = run['tasks'][0]
    receipt_key = 'receipts/' + task['receipt_ids'][0]
    damaged = copy.deepcopy(original[receipt_key])
    damaged['case_hash'] = '0' * 64
    repo.put('receipts', damaged['receipt_id'], damaged)
    reject(payload, expected='STALE')
    reject({'base_version': 0, 'reviewer_name': 'Local QA'}, expected='STALE',
           uri='/teachings/' + teaching_id + '/approve')
    repo.put('receipts', damaged['receipt_id'], original[receipt_key])

    approved = api.post('/teachings/' + teaching_id + '/approve', {'base_version': 0, 'reviewer_name': 'Local QA'})
    assert approved['version'] == 1, approved
    reject(payload, expected='STALE')

    refreshed = api.get('/workspaces/' + workspace_id)
    source = refreshed['sources'][0]
    r = client.post('/api/v1/sources', data={'workspace_id': workspace_id, 'source_id': source['source_id'],
                                           'file': (io.BytesIO(b'QA changed source'), 'changed.txt')},
                    headers={'X-CSRF-Token': api.csrf, 'Idempotency-Key': uuid.uuid4().hex})
    assert r.status_code == 200, (r.status_code, r.json)
    reject(payload, expected='STALE')
    print('Health, existing paths, both contrast directions, grounded citations, isolated ownership, model rejection, approval controls, and request replay verified.')


if __name__ == '__main__':
    with TemporaryDirectory(prefix='jt_api_qa_') as name:
        data_dir = Path(name)
        os.environ.update(JT_MODE='MOCK', JT_STORE='local', JT_DATA=name, JT_BUCKET='', GOOGLE_CLOUD_PROJECT='')
        run_checks(data_dir)
