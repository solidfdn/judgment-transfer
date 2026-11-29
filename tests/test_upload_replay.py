import io
import tempfile
import unittest
import uuid

from main import create_app
from storage.repository import Blobs, LocalRepository


class UploadReplay(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        root = self.directory.name
        app = create_app(repo=LocalRepository(root), blobs=Blobs(root), testing=True)
        self.client = app.test_client()
        csrf = self.client.get('/api/v1/session').json['csrf']
        self.headers = {'X-CSRF-Token': csrf, 'Idempotency-Key': uuid.uuid4().hex}
        self.wid = self.client.post('/api/v1/workspaces', json={'goal': 'Verify original source'}, headers=self.headers).json['workspace_id']

    def upload(self, data):
        return self.client.post('/api/v1/sources', headers=self.headers,
                                data={'workspace_id': self.wid, 'file': (io.BytesIO(data), 'practice.txt')})

    def test_browser_retry_and_changed_content(self):
        original = b'New fictional procedure.'
        first = self.upload(original)
        self.assertEqual(first.status_code, 200)
        retry = self.upload(original)
        self.assertEqual((retry.status_code, retry.json), (200, first.json))
        self.assertEqual(self.upload(b'Changed content').status_code, 409)
        path = '/api/v1/workspaces/' + self.wid
        self.assertEqual(len(self.client.get(path).json['sources']), 1)
        self.assertEqual(self.client.get(path + '/sources/' + first.json['source_id']).data, original)

    def test_empty_retry_keeps_413_and_accepts_corrected_request(self):
        self.assertEqual(self.upload(b'').status_code, 413)
        self.assertEqual(self.upload(b'').status_code, 413)
        self.headers['Idempotency-Key'] = uuid.uuid4().hex
        self.assertEqual(self.upload(b'Corrected file').status_code, 200)
