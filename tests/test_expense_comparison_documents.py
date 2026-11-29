import json
from pathlib import Path
from types import SimpleNamespace
import unittest

from comparison_questions import ask, prepare
from core.models import JTError, permitted
from expense_demo_replay import FIXTURE


class ComparisonRecords:
    def __init__(self):
        fixture = Path(__file__).resolve().parents[1] / 'app/web/demo/evidence.js'
        self.published, _ = json.JSONDecoder().raw_decode(fixture.read_text().split(' = ', 1)[1])
        cases = {case['case_id']: case for case in json.loads((FIXTURE / 'cases.json').read_text())}
        approved = json.loads((FIXTURE / 'rules_v1_reference.json').read_text())
        rules = {rule['rule_id']: rule for rule in approved['rules']}
        self.traces = {}
        for row in self.published['cases']:
            case = cases[row['id']]
            action, rule_ids, _ = permitted(approved, {**case['facts'], **case['initial_state']})
            sources = [source for rule_id in rule_ids for source in rules[rule_id]['source_refs']]
            self.traces[row['trace_id']] = {
                'mode': 'RULE_ENGINE',
                'purpose': 'approved_rule_execution',
                'settings': {'code_hash': self.published['after_code_hash']},
                'payload': {'case': case, 'approved_version': self.published['approval_version']},
                'result': {'action_id': action, 'rule_ids': rule_ids, 'source_refs': sources},
            }

    def get(self, collection, key):
        if (collection, key) == ('public_demo', 'expense_receipt139'):
            return self.published
        if collection == 'traces':
            return self.traces.get(key)


class ComparisonDocumentsTest(unittest.TestCase):
    def setUp(self):
        self.repo = ComparisonRecords()
        self.ctx = {'owner': 'test', 'admin': False}

    def query(self, question, language, invoke):
        service = SimpleNamespace(repo=self.repo, adapter=SimpleNamespace(mode='LIVE', invoke=invoke))
        data = {'question': question, 'language': language, 'selection': {'kind': 'expense_demo'}}
        return ask(service, data, self.ctx, prepare(service, data, self.ctx))

    def test_attachment_facts_and_original_links_belong_to_each_case(self):
        def plan(*_):
            query = {'operation': 'facts', 'group': 'all', 'cases': [],
                     'fields': ['attachment', 'receipt', 'booking_price'], 'passages': []}
            return {'queries': [query]}, {'trace_id': 'test', 'attempts': [{'model_version': 'fixture'}]}

        response = self.query('What attachment did Sam Rivera and Jordan Chen submit?', 'en', plan)
        self.assertIn('Sam Rivera · Attachment: Hotel receipt, Hotel receipt: Attached.', response['answer'])
        self.assertIn('Jordan Chen · Attachment: Hotel booking confirmation email, Hotel receipt: Not attached,',
                      response['answer'])
        original_links = {case['name']: [source['href'] for source in case['sources']
                                        if source['role'] == 'case_document'] for case in response['cases']}
        self.assertEqual(original_links['Sam Rivera'], ['/assets/samples/receipts/USD-261002.pdf#page=2'])
        self.assertEqual(original_links['Jordan Chen'], ['/assets/samples/receipts/USD-261003-R2.pdf#page=2'])

    def test_capacity_fallback_resolves_the_demo_questions_short_names(self):
        def budget_blocked(*_):
            raise JTError('CALL_LIMIT', 'Session model-call limit.', 429)

        answer = self.query('なぜSamさんは進められて、Jordanさんは保留のままだったのですか？', 'ja', budget_blocked)
        self.assertEqual(answer['method'], 'record_lookup_capacity')
        self.assertEqual([case['name'] for case in answer['cases']], ['Sam Rivera', 'Jordan Chen'])
        self.assertTrue(any(source['href'].endswith('USD-261003-R2.pdf#page=2') for source in answer['passages']))
