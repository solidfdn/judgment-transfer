import json
import tempfile
import unittest
from unittest.mock import patch

from adapters.mock import MockAdapter
from core.models import JTError, ROOT
from service import Service
from storage.repository import Blobs, LocalRepository


class ContrastQuestionTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.repo = LocalRepository(directory.name)
        blobs = Blobs(directory.name)
        self.adapter = MockAdapter(self.repo, blobs)
        self.service = Service(self.repo, blobs, self.adapter)
        self.counter = 0
        workspace = self.service.create_workspace({'sample':'invoice_routing'},self.ctx())
        self.wid = workspace['workspace_id']
        draft = workspace['draft']
        self.service.approve_domain({'draft_id':draft['draft_id'],'base_version':-1,'reviewer_name':'Workflow reviewer'}, self.ctx())
        self.run_id = self.run_cases()

    def ctx(self):
        self.counter += 1
        return {'owner':'test_session','operation':f'operation_{self.counter}','admin':False}

    @staticmethod
    def case(number):
        return f'invoice_routing_dev_{number:02}'

    def run_cases(self):
        cases = [self.case(number) for number in (1,2,4,7)]
        result = self.service.create_run({'workspace_id':self.wid,'reviewer_name':'Test operator','case_ids':cases},self.ctx())
        run_id = result['run_id']
        for _ in range(15):
            if self.service.step(run_id,self.ctx()).get('done'):
                return run_id
        self.fail('Practice run did not complete')

    def payload(self, a=4, b=7):
        return {'run_id':self.run_id,'initiation':'contrast','language':'ja','same_expert_confirmed':True,
                'observations':[{'case_id':self.case(a),'action':'PROCEED'},
                                {'case_id':self.case(b),'action':'HOLD'}]}

    def open(self, a=4, b=7):
        return self.service.question(self.payload(a,b), self.ctx())

    def answer(self, question):
        text = json.loads((ROOT/'fixtures/invoice_routing/teaching_response_mock.json').read_text())['human_text']
        return self.service.teach({'question_id':question['question']['question_id'], 'human_text':text},self.ctx())

    def assert_error(self, code, function, *args):
        with self.assertRaises(JTError) as failure:
            function(*args)
        self.assertEqual(failure.exception.code,code)

    def test_same_hold_question_to_human_approval_and_replay(self):
        ctx=self.ctx()
        question=self.service.question(self.payload(),ctx)
        self.assertEqual(question,self.service.question(self.payload(),ctx))
        self.assertEqual(question['origin'],'SAME_EXPERT_CONTRAST')
        pair=question['comparison']
        self.assertEqual(pair['model_mode'],'MOCK')
        self.assertEqual(pair['same_expert_attestation'],'USER_REPORTED')
        self.assertEqual([row['recorded_trial_outcome'] for row in pair['cases']],['HOLD','HOLD'])
        self.assertEqual([row['observed_action'] for row in pair['cases']],['PROCEED','HOLD'])
        self.assertEqual(pair['focus_fields'],['distinct_delivery'])
        self.assertIn('異なる納品記録', question['question']['text'])
        self.assertNotIn('distinct delivery', question['question']['text'])
        trace=self.repo.get('traces',question['trace_id'])
        self.assertEqual([case['case_id'] for case in trace['payload']['development_cases']],[self.case(4),self.case(7)])
        draft=self.answer(question)
        self.assertEqual(draft['teaching']['approval_state'],'DRAFT')
        self.assertEqual(self.service.workspace(self.wid,self.ctx())['version'],0)
        self.service.approve_teaching(draft['teaching']['teaching_id'],{'base_version':0,'reviewer_name':'Responsible approver'},self.ctx())
        after=self.service.run_view(self.run_cases(),self.ctx())
        decisions={task['case_id']:task['first_decision']['action_id'] for task in after['tasks']}
        self.assertEqual([decisions[self.case(4)],decisions[self.case(7)]],['route_approval','hold_case'])
        self.assert_error('VERSION_CONFLICT',self.answer,question)

    def test_same_proceed_with_identical_recorded_facts_does_not_invent_a_difference(self):
        data=self.open(1,2)
        self.assertEqual([row['recorded_trial_outcome'] for row in data['comparison']['cases']],['PROPOSE','PROPOSE'])
        self.assertEqual(data['comparison']['focus_fields'],[])
        self.assertEqual(data['question']['missing_field_ids'],[])
        self.assertEqual(data['question']['source_refs'],[])
        self.assertIn('ほかに参照した資料',data['question']['text'])

    def test_missing_fact_uses_display_language_without_translating_custom_field_names(self):
        from contrast_question import compose
        rows = [{'case_id': self.case(i), 'observed_action': response, 'facts': {'distinct_delivery': value, 'custom': value}, 'source_refs_by_field': {}}
                for i, response, value in [(4, 'PROCEED', True), (7, 'HOLD', None)]]
        fields = [{'field_id': 'distinct_delivery', 'label': 'distinct delivery'}, {'field_id': 'custom', 'label': '承認票番号'}]
        plan = {'angle': 'MISSING_EVIDENCE', 'focus_field_ids': ['distinct_delivery', 'custom']}
        question, _ = compose('question_missing', 'ja', plan, rows, fields, {})
        self.assertIn('案件Bの「異なる納品記録、承認票番号」', question['text'])
        self.assertNotIn('distinct delivery', question['text'])
        english, _ = compose('question_missing', 'en', plan, rows, fields, {})
        self.assertIn('distinct delivery', english['text'])

    def test_rejects_different_initial_actions_and_missing_attestation(self):
        self.assert_error('INCOMPARABLE_CASES',self.open,1,4)
        self.assert_error('INVALID_INPUT',self.open,4,4)
        self.assert_error('CONFIRMATION_REQUIRED',self.service.question,{**self.payload(),'same_expert_confirmed':1},self.ctx())
        same=self.payload()
        same['observations'][1]['action']='PROCEED'
        self.assert_error('INVALID_INPUT',self.service.question,same,self.ctx())
        self.assertEqual(self.service.workspace(self.wid,self.ctx())['question_ids'],[])

    def test_invalid_model_fields_are_discarded_and_ordinary_selector_still_works(self):
        with patch.object(self.adapter,'propose_contrast',return_value=(
            {'angle':'MISSING_EVIDENCE','focus_field_ids':['invented']},{'trace_id':'invalid_model'})):
            self.assert_error('MODEL_FAILED',self.open)
        self.assertEqual(self.service.workspace(self.wid,self.ctx())['question_ids'],[])
        ordinary=self.service.question({'run_id':self.run_id},self.ctx())
        self.assertNotIn('comparison',ordinary)
        manual=self.service.question({'run_id':self.run_id,'initiation':'expert','case_ids':[self.case(4)]},self.ctx())
        self.assertEqual(manual['origin'],'EXPERT_INITIATED')

    def test_invalidated_receipt_blocks_question_teaching_and_approval(self):
        question=self.open()
        draft=self.answer(question)
        row=question['comparison']['cases'][0]
        receipt=self.repo.get('receipts',row['receipt_id'])
        changed={**receipt,'action_id':'route_approval'}
        self.repo.put('receipts',row['receipt_id'],changed)
        self.assert_error('STALE',self.open)
        self.assert_error('STALE',self.answer,question)
        self.assert_error('STALE',self.service.approve_teaching,draft['teaching']['teaching_id'],
                          {'base_version':0,'reviewer_name':'Responsible approver'},self.ctx())
        self.assertEqual(self.service.workspace(self.wid,self.ctx())['version'],0)

    def test_change_during_generation_cannot_commit_a_question(self):
        generate=self.adapter.propose_contrast
        def change(*args):
            current=self.service.case(self.wid,self.case(4))
            current['facts']['distinct_delivery']=False
            self.repo.put('cases',self.wid+'-'+self.case(4),current)
            return generate(*args)
        with patch.object(self.adapter,'propose_contrast',side_effect=change):
            self.assert_error('STALE',self.open)
        self.assertEqual(self.service.workspace(self.wid,self.ctx())['question_ids'],[])


if __name__ == '__main__':
    unittest.main()
