import io
import time
from pathlib import Path
from uuid import uuid4

from main import create_app

DOCUMENT = """受入照合手順
入庫伝票の品番と入庫計画の品番、実績数量と予定数量を照合する。
すべての項目が一致する場合は「入庫確定へ回す」。
いずれかが不一致の場合は「再照合する」。
必要な項目が未記載の場合は「保留」。
例外として、品番が一致し、数量だけが不一致の場合は「人の確認待ち」とする。
"""
GOAL = '入庫伝票と入庫計画の照合'
OWNER = '入庫照合担当者'
APPROVER = '在庫管理責任者'
CASES = {
    'match': (('W75', 'W75', 56, 56), '入庫確定へ回す', 'PROPOSE', 0),
    'sku-mismatch': (('W75', 'V82', 56, 56), '再照合する', 'PROPOSE', 0),
    'quantity-mismatch': (('W75', 'W75', 55, 56), '人の確認待ち', 'HOLD', 0),
    'both-mismatch': (('W75', 'V82', 55, 56), '再照合する', 'PROPOSE', 0),
    'quantity-missing': (('W75', 'W75', None, 56), '確認待ち', 'HOLD', 1),
    'sku-missing-quantity-mismatch': ((None, 'W75', 55, 56), '確認待ち', 'HOLD', 1),
    'sku-mismatch-quantity-missing': (('W75', 'V82', 55, None), '確認待ち', 'HOLD', 1),
    'zero-matches-zero': (('W75', 'W75', 0, 0), '入庫確定へ回す', 'PROPOSE', 0),
    'zero-and-missing': (('W75', 'W75', 0, None), '確認待ち', 'HOLD', 1),
}

def main():
    total_start = time.monotonic()
    app = create_app(testing=True)

    def new_client():
        client = app.test_client()
        csrf = client.get('/api/v1/session').get_json()['csrf']

        def request(path, *, body=None, form=None, status=200, error=None):
            headers = {'X-CSRF-Token': csrf, 'X-JT-Language': 'ja', 'Idempotency-Key': uuid4().hex}
            if form is not None:
                response = client.post('/api/v1' + path, headers=headers, data=form)
            elif body is not None:
                response = client.post('/api/v1' + path, headers=headers, json=body)
            else:
                response = client.get('/api/v1' + path, headers=headers)
            result = response.get_json()
            assert response.status_code in ((status,) if isinstance(status, int) else status), (path, response.status_code, result)
            if error is not None:
                assert result['error']['code'] == error, (path, error, result)
            return result

        return request

    api = new_client()
    reviewer_api = new_client()
    health = api('/health')
    assert health['mode'] == 'LOCAL_OV' and health['package_version'] == Path(__file__).with_name('VERSION').read_text().strip(), health
    print(f"PASS {health['package_version']} LOCAL_OV")

    wid = api('/workspaces', body={'goal': GOAL, 'approval_process': 'review_then_approve'})['workspace_id']
    source = api('/sources', form={'workspace_id': wid, 'file': (io.BytesIO(DOCUMENT.encode()), 'receiving.txt')})
    job = api('/requirements/review-jobs', body={'workspace_id': wid, 'goal': GOAL}, status=(200, 202))
    start = time.monotonic()
    while job['status'] in ('queued', 'running', 'retrying') and time.monotonic()-start < 200:
        time.sleep(1)
        job = api('/requirements/review-jobs/' + job['job_id'])
    assert job['status'] == 'completed', job
    review = api('/requirements/review-jobs/' + job['job_id'] + '/result')
    assert review['goal'] == GOAL, review
    print(f'PASS asynchronous requirements review completed in {time.monotonic()-start:.1f}s')

    draft = api('/domains/draft', body={'workspace_id': wid})
    current = draft['domain']
    assert len(current['input_fields']) == 4, current['input_fields']
    labels = {action['action_id']: action['label'] for action in current['actions']}
    assert all(r['approved_by'] is None for r in current['rules']), current['rules']
    assert all(r['source_refs'] and all(ref['version_hash'] == source['version_hash'] for ref in r['source_refs']) for r in current['rules'])
    print('INFO draft', [(r['priority'], r['statement'], r['source_refs'][0]['locator']) for r in current['rules']])
    params = {'workspace_id': wid, 'arm': 'C_JT_RULES', 'case_ids': list(CASES), 'split': 'dev',
              'repeats': 1, 'reviewer_name': OWNER, 'approved_version': 0, 'plan_comparison': True}
    api('/runs', body=params, status=409, error='STALE')
    review = api(f'/workspaces/{wid}/approval-requests', body={
        'kind': 'workflow', 'target': draft['draft_id'], 'base_version': -1,
        'reviewer_name': OWNER, 'approver_name': APPROVER,
    })
    grant = {'request_id': review['request_id'], 'token': review['token']}
    preview = reviewer_api('/approval-requests/preview', body=grant)
    assert preview['approver_name'] == APPROVER and preview['reviewer_name'] == OWNER and preview['version'] == 0, preview
    assert preview['rules'] == current['rules'], preview
    reviewer_api('/approval-requests/confirm', body={**grant, 'token':'0' * 64, 'reviewer_name': APPROVER, 'confirmed': True},
                 status=404, error='NOT_FOUND')
    reviewer_api('/approval-requests/confirm', body={**grant, 'reviewer_name': OWNER, 'confirmed': True},
                 status=403, error='CONFIRMATION_REQUIRED')
    reviewer_api('/approval-requests/confirm', body={**grant, 'reviewer_name': APPROVER, 'confirmed': False},
                 status=403, error='CONFIRMATION_REQUIRED')
    api('/runs', body=params, status=409, error='STALE')
    approved = reviewer_api('/approval-requests/confirm', body={**grant, 'reviewer_name': APPROVER, 'confirmed': True})
    assert approved['version'] == 0, approved
    assert approved == reviewer_api('/approval-requests/confirm', body={**grant, 'reviewer_name': APPROVER, 'confirmed': True})
    approved_history = api('/history/' + approved['record_id'])
    assert approved_history['reviewer_name'] == APPROVER, approved_history
    print('PASS unapproved execution blocked; invalid token, wrong name and unchecked confirmation denied; designated signer approved with history')

    keys = [field['field_id'] for field in current['input_fields']]
    fixture_dir = Path(__file__).parent / 'receiving-cases'
    for number, (case_id, (values, _, _, _)) in enumerate(CASES.items(), 1):
        path = fixture_dir/f'R{number:02}.txt'
        read = api('/cases/read', form={'workspace_id': wid, 'case_id': case_id,
                                        'file': (io.BytesIO(path.read_bytes()), path.name)})
        assert read['case']['facts'] == dict(zip(keys, values)), (case_id, read['case']['facts'], values)
        observed = {item['field_id']: item for item in read['observations']}
        for key, value in zip(keys, values):
            assert observed[key]['status'] == ('UNRESOLVED' if value is None else 'OBSERVED'), observed[key]
            assert bool(observed[key]['source_refs']) == (value is not None), observed[key]
        api('/cases/confirm', body={'workspace_id': wid, 'case_draft_id': read['case_draft_id'],
                                   'case': read['case'], 'reviewer_name': OWNER})
    print('PASS 9件のTXTを原本付きで読み取り、数量の0と未記載を区別して確認・保存')
    run_id = api('/runs', body=params)['run_id']
    for _ in CASES:
        api(f'/runs/{run_id}/step', body={})
    run = api(f'/runs/{run_id}')
    assert run['metrics']['complete'], run['metrics']
    assert len(run['tasks']) == len(CASES), run['metrics']
    actual = {}
    for task in run['tasks']:
        case_id = task['case_id']
        result = task['decision']
        actual[case_id] = (labels[result['action_id']], result['outcome'], len(result['missing_fields']))
        if result['source_refs']:
            assert all(ref['version_hash'] == source['version_hash'] for ref in result['source_refs']), result
        if case_id == 'quantity-mismatch':
            assert any(ref['locator'] == 'line:6' and '数量だけが不一致' in ref['quote'] for ref in result['source_refs']), result
    expected = {case_id: (label, outcome, missing) for case_id, (_, label, outcome, missing) in CASES.items()}
    print('INFO receiving decisions', actual)
    assert expected == actual, (expected, actual)
    print(f'PASS receiving nine outcomes with zero, missing input, and cited review exception ({time.monotonic()-total_start:.1f}s total)')
    print('SE100_RECEIVING_ACCEPTANCE=PASS')

if __name__ == '__main__':
    main()
