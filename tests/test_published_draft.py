import json
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from expense_demo_replay import HUMAN_HASH, SOURCE_HASH, published_draft
from storage.repository import LocalRepository


class PublishedDraftTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.repo = LocalRepository(directory.name)
        file = Path(__file__).parents[1] / 'app/web/demo/evidence.js'
        self.record = json.JSONDecoder().raw_decode(file.read_text().split('=', 1)[1].lstrip())[0]
        # Test fixture only. Never distribute a synthetic trace as the historical live record.
        self.trace = {'trace_id': self.record['guidance_trace_id'], 'mode':'LIVE', 'purpose':'draft_rules',
                      'attempts':[{'status':'OK'}], 'source_hashes':{'test_explanation':HUMAN_HASH},
                      'payload':{'question':{'question_id':self.record['question_id'], 'text':self.record['question']},
                                 'domain':{'source_hashes':{'expense_sop':SOURCE_HASH}}, 'human_text':self.record['human_text']},
                      'result':{'rules':[{'statement':'Test statement only.', 'private':'not for projection'}]}}
    def publish_fixture(self, trace):
        self.repo.put('traces', self.record['guidance_trace_id'], trace)
        return published_draft(self.repo, self.record)

    def test_only_selected_statements_are_returned(self):
        self.assertEqual(self.publish_fixture(self.trace), {'trace_id':self.record['guidance_trace_id'], 'statements':['Test statement only.']})

    def test_incomplete_or_unrelated_trace_is_unavailable(self):
        self.assertIsNone(published_draft(self.repo, self.record))
        for field, value in [('mode', 'MOCK'), ('source_hashes', {}), ('attempts', []), ('error','failed'), ('result',{'rules':[]})]:
            with self.subTest(field=field):
                self.assertIsNone(self.publish_fixture({**self.trace, field:value}))
        for field, value in [('question',{'question_id':self.record['question_id'], 'text':'Another question'}),
                             ('human_text','Another explanation'), ('domain',{'source_hashes':{}})]:
            trace=deepcopy(self.trace)
            trace['payload'][field]=value
            self.assertIsNone(self.publish_fixture(trace))

    def test_another_live_trace_cannot_be_projected(self):
        other = 'trace_another'
        other_record = {**self.record, 'guidance_trace_id': other}
        with patch.object(self.repo, 'get') as read:
            self.assertIsNone(published_draft(self.repo, other_record))
            read.assert_not_called()

    def test_public_route_keeps_case_results_when_optional_trace_is_unavailable(self):
        from main import create_app
        self.repo.put('public_demo', 'expense_receipt139', {
            **self.record, 'guidance_draft': {'statements': ['Unverified stored data']}
        })
        client = create_app(repo=self.repo, testing=True).test_client()
        self.publish_fixture(self.trace)
        response = client.get('/api/v1/demo/expense')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json['guidance_draft']['statements'], ['Test statement only.'])
        real_get = self.repo.get

        def unavailable(kind, identifier):
            if kind == 'traces':
                raise TimeoutError('Optional trace unavailable')
            return real_get(kind, identifier)

        with patch.object(self.repo, 'get', side_effect=unavailable):
            response = client.get('/api/v1/demo/expense')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json['cases']), 6)
        self.assertNotIn('guidance_draft', response.json)
