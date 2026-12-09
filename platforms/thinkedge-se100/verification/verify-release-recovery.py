"""Restore a synthetic JT workspace into an empty directory and reopen the signed session."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from uuid import uuid4


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def fingerprint(data):
    return hashlib.sha256(data).hexdigest()


def request(client, method, path, **kw):
    headers = {}
    if method == 'POST':
        headers['X-CSRF-Token'] = request(client, 'GET', 'session').get_json()['csrf']
        headers['Idempotency-Key'] = uuid4().hex
    response = client.open('/api/v1/' + path, method=method, headers=headers, **kw)
    if response.status_code not in (200, 201, 202):
        raise RuntimeError((method, path, response.status_code, response.get_json()))
    return response


def inventory(client, ids):
    wid, rid, receipt_id, source_id = [ids[key] for key in ('workspace', 'run', 'approval', 'source')]
    listed = request(client, 'GET', 'workspaces').get_json()['workspaces']
    assert any(item['workspace_id'] == wid for item in listed)
    records = request(client, 'GET', f'workspaces/{wid}/history').get_json()['records']
    assert any(record['record_id'] == receipt_id for record in records)
    runs = request(client, 'GET', 'runs/' + rid).get_json()
    tasks = runs['tasks']
    assert len(tasks) == 1 and tasks[0]['status'] == 'COMPLETED'
    task = tasks[0]
    assert task['decision']['action_id'] == 'ready_for_approval' and task['receipt_ids']
    assert task['decision']['source_refs']
    original = request(client, 'GET', f'history/{receipt_id}/sources/{source_id}').data
    current = request(client, 'GET', f'workspaces/{wid}/sources/{source_id}').data
    assert fingerprint(original) == ids['original_sha'] and fingerprint(current) == ids['revision_sha']
    assert current != original
    return {'workspaces': [row['workspace_id'] for row in listed], 'history': records,
            'domain_hash': runs['run']['domain_hash'], 'decision': task['decision'],
            'receipt_ids': task['receipt_ids'], 'evidence_sha': [fingerprint(original), fingerprint(current)]}


def fixture(app, client, platform, assets):
    post = lambda endpoint, body: request(client, 'POST', endpoint, json=body).get_json()
    wid = post('workspaces', {'goal': '引渡し検証用の架空経費', 'approval_process': 'review_then_approve'})['workspace_id']
    base = platform / 'app/fixtures/expense_review_usd139'
    policy = (base / 'source_sop.txt').read_bytes()
    def upload(name, content, **fields):
        return request(client, 'POST', 'sources', data={'workspace_id': wid,
                       'file': (io.BytesIO(content), name), **fields}).get_json()
    source = upload('policy.txt', policy)
    upload('case.pdf', (assets / 'USD-261001.pdf').read_bytes())
    draft = post('domains/draft', {'workspace_id': wid, 'workflow_file': read_json(assets / 'workflow.json')})
    proposal = post(f'workspaces/{wid}/approval-requests', {'kind': 'workflow', 'target': draft['draft_id'],
                    'base_version': -1, 'reviewer_name': 'Fixture reviewer', 'approver_name': 'Fixture approver'})
    other = app.test_client()
    approval = request(other, 'POST', 'approval-requests/confirm',
                       json={**proposal, 'reviewer_name': 'Fixture approver', 'confirmed': True}).get_json()
    case = read_json(base / 'cases.json')[0]
    case['domain_id'] = draft['domain']['domain_id']
    post('cases/import', {'workspace_id': wid, 'cases': [case], 'reviewer_name': 'Fixture reviewer'})
    start = post('runs', {'workspace_id': wid, 'split': 'dev', 'plan_comparison': True,
                         'reviewer_name': 'Fixture reviewer'})
    rid = start.get('run_id') or start['run']['run_id']
    post(f'runs/{rid}/step', {})
    amended = policy + b'\nRevision for isolated restore test.\n'
    upload('policy.txt', amended, source_id=source['source_id'])
    return {'workspace': wid, 'run': rid, 'source': source['source_id'], 'approval': approval['record_id'],
            'original_sha': fingerprint(policy), 'revision_sha': fingerprint(amended)}


def process(args):
    sys.path.insert(0, str(args.platform / 'app'))
    from main import create_app
    app = create_app()
    client = app.test_client()
    cookie_name = app.config['SESSION_COOKIE_NAME']
    if args.phase == 'create':
        ids = fixture(app, client, args.platform, args.assets)
        result = {'ids': ids, 'view': inventory(client, ids), 'cookie': client.get_cookie(cookie_name).value}
        with args.witness.open('x', encoding='utf-8') as out:
            json.dump(result, out)
    else:
        expected = read_json(args.witness)
        client.set_cookie(cookie_name, expected['cookie'])
        assert inventory(client, expected['ids']) == expected['view']
        unrelated = app.test_client()
        assert not request(unrelated, 'GET', 'workspaces').get_json()['workspaces']


def verify(args):
    with tempfile.TemporaryDirectory(prefix='jt-delivery-recovery-') as root:
        work = Path(root)
        original, restored = work / 'original', work / 'restored'
        original.mkdir()
        restored.mkdir()
        archive = work / 'jt-workspace.tar.gz'
        def app_process(phase, data):
            env = {**os.environ, 'JT_MODE': 'LOCAL_OV', 'JT_STORE': 'local', 'JT_BUCKET': '',
                   'JT_DATA': str(data), 'JT_CODE_HASH': (args.platform / 'CODE_HASH').read_text().strip(),
                   'PYTHONDONTWRITEBYTECODE': '1'}
            env.pop('JT_SESSION_SECRET', None)
            env.pop('JT_ADMIN_SECRET', None)
            subprocess.run([sys.executable, str(args.platform / 'deny-network.py'), sys.executable,
                            __file__, '--platform', str(args.platform), '--assets', str(args.assets),
                            '--witness', str(work / 'witness.json'), '--phase', phase], env=env, check=True)
        app_process('create', original)
        subprocess.run(['tar', '-C', str(original), '-czf', str(archive), '.'], check=True)
        with (work / 'backup.sha256').open('w') as output:
            subprocess.run(['sha256sum', archive.name], cwd=work, stdout=output, check=True)
        subprocess.run(['sha256sum', '--check', '--strict', 'backup.sha256'], cwd=work, check=True)
        subprocess.run(['tar', '-C', str(restored), '-xzf', str(archive)], check=True)
        original.rename(work / 'archived-original')
        app_process('read', restored)
    print('SE100_RESTORE_REHEARSAL=PASS separate_processes=2 isolated_workspace=1 '
          'approval=1 decision=1 original_and_revision=2 signed_session=restored')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--platform', type=lambda p: Path(p).resolve(), required=True)
    parser.add_argument('--assets', type=lambda p: Path(p).resolve(), required=True)
    parser.add_argument('--phase', choices=['create', 'read'])
    parser.add_argument('--witness', type=Path)
    opts = parser.parse_args()
    process(opts) if opts.phase else verify(opts)
