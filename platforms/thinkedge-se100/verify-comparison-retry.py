"""Exercise overlapping read requests with a simulated slow local worker."""
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4
from concurrent.futures import ThreadPoolExecutor
from tempfile import TemporaryDirectory

import main
from storage.repository import LocalRepository


def check_read_snapshot():
    with TemporaryDirectory() as folder, ThreadPoolExecutor(max_workers=1) as pool:
        reader = LocalRepository(folder)
        writer = LocalRepository(folder)
        assert reader.get('cases', 'first') is None and not reader.path.exists()
        writer.put('cases', 'first', {'facts': [1]})
        original_time = reader.path.stat().st_mtime_ns
        assert reader.get('cases', 'first')['facts'] == [1]
        assert reader.path.stat().st_mtime_ns == original_time
        with reader.read_snapshot():
            reader.get('cases', 'first')['facts'].append(2)
            pool.submit(writer.put, 'cases', 'first', {'facts': [3]}).result(timeout=5)
            assert reader.get('cases', 'first')['facts'] == [1]
            assert pool.submit(reader.get, 'cases', 'first').result(timeout=5)['facts'] == [3]
        assert reader.get('cases', 'first')['facts'] == [3]
    print('PASS read-only comparison snapshot, concurrent updates and next-request visibility')


def check():
    app = main.create_app(testing=True)
    client = app.test_client()
    path = '/api/v1/comparison-questions'
    csrf = client.get('/api/v1/session').get_json()['csrf']
    headers = {'X-CSRF-Token': csrf, 'Idempotency-Key': uuid4().hex}
    request = {'selection': {'kind': 'expense_demo'}, 'language': 'ja', 'question': 'Samの保留の理由は'}
    start = main.time.time()
    elapsed = 0

    def post():
        return client.post(path, json=request, headers=headers)

    def simulate_slow_answer(*args):
        nonlocal elapsed
        for elapsed in (95, 174):
            duplicate = post()
            assert duplicate.status_code == 409, duplicate.get_json()
            assert duplicate.get_json()['error']['code'] == 'BUSY', duplicate.get_json()
        return {'answer': 'completed'}

    with patch.object(main, 'time', SimpleNamespace(time=lambda: start + elapsed)), \
         patch('comparison_questions.ask', side_effect=simulate_slow_answer) as worker:
        first = post()
        assert first.status_code == 200, first.get_json()
        replay = post()
        assert replay.status_code == 200 and replay.get_json() == first.get_json()
        assert replay.headers.get('X-JT-Answer-Replayed') == '1'
        assert worker.call_count == 1
    print('PASS LOCAL_OV retry at 95s and 174s preserves the running request; completed answer replayed once')


if __name__ == '__main__':
    check_read_snapshot()
    check()
