import io
from pathlib import Path
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from tempfile import TemporaryDirectory
from unittest.mock import patch

from main import create_app
from storage.repository import Blobs, LocalRepository


class ConcurrentSourceLimitsTest(unittest.TestCase):
    def setUp(self):
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.blobs = Blobs(self.directory.name)
        self.app = create_app(repo=LocalRepository(self.directory.name), blobs=self.blobs, testing=True)
        self.owner = self.app.test_client()
        self.csrf = self.owner.get('/api/v1/session').json['csrf']
        self.wid = self.owner.post('/api/v1/workspaces', json={'goal': 'Test file registration'},
                                   headers=self.headers('create')).json['workspace_id']

    def headers(self, key):
        return {'X-CSRF-Token': self.csrf, 'Idempotency-Key': 'source-test-' + key}

    def upload(self, client, name, pdf=None):
        data = pdf if pdf is not None else name.encode()
        filename = name + ('.pdf' if pdf is not None else '.txt')
        response = client.post('/api/v1/sources', headers=self.headers(name),
                               data={'workspace_id': self.wid, 'file': (io.BytesIO(data), filename)})
        response.request.environ['wsgi.input'].close()
        return response

    def collide(self, names, pdf=None):
        # Hold both object writes until both callers have inspected the previous workspace.
        barrier = threading.Barrier(2, timeout=5)
        put = self.blobs.put
        cookie = self.owner.get_cookie('session')

        def write(identifier, data, mime):
            barrier.wait()
            put(identifier, data, mime)

        def in_tab(name):
            tab = self.app.test_client()
            tab.set_cookie('session', cookie.value)
            return self.upload(tab, name, pdf)

        with patch.object(self.blobs, 'put', write), ThreadPoolExecutor(2) as pool:
            return list(pool.map(in_tab, names))

    def verify(self, prior, expected_status):
        original = [self.upload(self.owner, 'existing-' + str(i)).json for i in range(prior)]
        runs = self.collide(['added-A', 'added-B'])
        self.assertEqual(sorted(r.status_code for r in runs), expected_status)
        for r in runs:
            if r.status_code == 413:
                self.assertEqual(r.json['error']['code'], 'INPUT_TOO_LARGE')
        path = '/api/v1/workspaces/' + self.wid
        saved = self.owner.get(path).json['sources']
        accepted = original + [r.json for r in runs if r.status_code == 200]
        self.assertEqual({s['source_id'] for s in saved}, {s['source_id'] for s in accepted})
        for s in accepted:
            self.assertEqual(self.owner.get(path+'/sources/'+s['source_id']).data,
                             s['name'].removesuffix('.txt').encode())

    def test_last_available_slot(self):
        self.verify(4, [200, 413])

    def test_two_available_slots(self):
        self.verify(3, [200, 200])

    def test_concurrent_additions_with_one_files_worth_of_space(self):
        example = (Path(__file__).resolve().parents[1] / 'app/web/samples/receipts/USD-261002.pdf').read_bytes()
        def pdf_with_size(size):
            # PDF comments between the trailer and startxref do not move any object offsets.
            at = example.rindex(b'startxref')
            return example[:at] + b'%' + b' '*(size-len(example)-2) + b'\n' + example[at:]

        large = pdf_with_size(5*1024**2)
        added = pdf_with_size(3*1024**2)
        initial = [self.upload(self.owner, 'large-' + str(i), large) for i in range(3)]
        self.assertEqual([r.status_code for r in initial], [200]*3)
        responses = self.collide(['extra-A', 'extra-B'], added)
        self.assertEqual(sorted(r.status_code for r in responses), [200, 413])
        path = '/api/v1/workspaces/' + self.wid
        saved = self.owner.get(path).json['sources']
        self.assertEqual(len(saved), 4)
        self.assertEqual(sum(s['size'] for s in saved), 18*1024**2)
        for s in saved:
            expected = large if s['name'].startswith('large-') else added
            self.assertEqual(self.owner.get(path+'/sources/'+s['source_id']).data, expected)
