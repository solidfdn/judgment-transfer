import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock
from uuid import uuid4

from jsonschema import Draft202012Validator

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'app'))
from main import create_app
from storage.repository import Blobs, LocalRepository


class ConditionDiscussionCitations(unittest.TestCase):
    passage = 'The claimant must provide a hotel receipt that shows their payment.'

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        folder = Path(temporary.name)
        self.adapter = Mock(mode='LIVE')
        app = create_app(LocalRepository(folder), self.adapter, Blobs(folder), testing=True)
        self.client = app.test_client()
        self.csrf = self.client.get('/api/v1/session').get_json()['csrf']
        workspace = self.client.post('/api/v1/workspaces', json={'goal': 'Review hotel claims'},
                                     headers=self.headers()).get_json()
        wid = workspace['workspace_id']
        self.path = f'/api/v1/workspaces/{wid}/condition-discussion'
        text = ('Hotel expenses\n' + self.passage + '\n').encode()
        uploaded = self.client.post('/api/v1/sources', headers=self.headers(), data={
            'workspace_id': wid, 'file': (io.BytesIO(text), 'policy.txt', 'text/plain'),
        })
        self.assertEqual(uploaded.status_code, 200)
        source = uploaded.get_json()
        self.ref = {'source_id': source['source_id'], 'version_hash': source['version_hash'],
                    'locator': 'line:2', 'quote': self.passage}

    def headers(self):
        return {'X-CSRF-Token': self.csrf, 'Idempotency-Key': uuid4().hex}

    def ask(self, result):
        self.adapter.invoke.return_value = (result, {'trace_id': 'local-test-trace'})
        history = self.client.get(self.path).get_json()
        return self.client.post(self.path, headers=self.headers(), json={
            'message': 'What must the claimant provide?', 'language': 'en',
            'previous_turn': history['previous_turn'], 'context_hash': history['context_hash'],
        })

    def documented(self, ref):
        return {'status': 'documented', 'answer': self.passage, 'candidate': self.passage,
                'follow_up': '', 'source_refs': [ref]}

    def test_new_upload_quote_persists_with_verified_source_and_version(self):
        result = self.documented(self.ref)
        response = self.ask(result)
        self.assertEqual(response.status_code, 200, response.get_json())
        purpose, _, model_schema, _, _, _ = self.adapter.invoke.call_args.args
        self.assertEqual(purpose, 'condition_discussion')
        self.assertTrue(Draft202012Validator(model_schema).is_valid(result))
        self.assertEqual(response.get_json()['source_refs'], [self.ref])
        turns = self.client.get(self.path).get_json()['turns']
        self.assertEqual(len(turns), 1)
        self.assertEqual(turns[0]['source_refs'], [self.ref])
        self.assertEqual(turns[0]['trace_id'], 'local-test-trace')

    def test_invalid_citations_do_not_store_a_turn(self):
        invalid = {
            'missing_quote_and_version': {'source_id': self.ref['source_id'], 'locator': 'line:2'},
            'another_source': {**self.ref, 'source_id': 'unrelated'},
            'stale_version': {**self.ref, 'version_hash': 'old-version'},
            'wrong_line': {**self.ref, 'locator': 'line:1'},
            'invented_quote': {**self.ref, 'quote': 'A booking confirmation is sufficient.'},
            'missing_original_quote': {**self.ref, 'quote': ''},
        }
        for label, reference in invalid.items():
            with self.subTest(label=label):
                result = self.documented(reference)
                result['candidate'] = ''
                response = self.ask(result)
                self.assertEqual(response.status_code, 400, response.get_json())
                self.assertIn(response.get_json()['error']['code'], {'INVALID_INPUT', 'INVALID_EVIDENCE'})
                self.assertEqual(self.client.get(self.path).get_json()['turns'], [])

    def test_out_of_scope_discussion_accepts_empty_evidence(self):
        response = self.ask({'status': 'out_of_scope', 'answer': '', 'follow_up': '',
                             'candidate': '', 'source_refs': []})
        self.assertEqual(response.status_code, 200, response.get_json())
        self.assertEqual(response.get_json()['source_refs'], [])
        self.assertEqual(response.get_json()['status'], 'out_of_scope')


if __name__ == '__main__':
    unittest.main()
