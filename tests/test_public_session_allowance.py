import datetime as dt
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'app'))
import config
import run_capacity
from adapters.model import Budget
from core.models import JTError, digest
from storage.repository import LocalRepository


class PublicSessionAllowanceTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.repo = LocalRepository(directory.name)
        self.budget = Budget(self.repo)
        self.owner = 'returning-presenter'
        self.session_key = digest(self.owner)[:40]
        self.repo.put('budget', self.session_key, {'calls': 24, 'decisions': 24})
        self.service = SimpleNamespace(adapter=SimpleNamespace(mode='LIVE', budget=self.budget))

    def cap(self, value):
        return patch.multiple(Budget, PUBLIC_CALLS=value, PUBLIC_DECISIONS=value)

    def reserve(self, purpose, admin=False):
        return self.budget.reserve(self.owner, admin, purpose, 100, 100)

    def plan(self, arm):
        domain = {'actions': [], 'default_action_id': 'hold'}
        inputs = ({}, domain, [{'case_id': 'one'}], arm, 'dev', 1)
        return run_capacity.plan(self.service, {'plan_comparison': True},
                                 {'admin': False, 'owner': self.owner}, inputs)

    def test_default_then_lift_without_resetting_counts(self):
        with self.cap(24):
            with self.assertRaises(JTError) as caught:
                self.reserve('explain_comparison')
            self.assertEqual(caught.exception.code, 'CALL_LIMIT')
            self.assertFalse(self.plan('A_SOURCE_ONLY')['can_start'])
        with self.cap(0):
            for purpose in ('explain_comparison', 'extract', 'decide'):
                self.reserve(purpose)
            self.assertTrue(self.plan('A_SOURCE_ONLY')['can_start'])
            self.assertTrue(self.plan('C_JT_RULES')['can_start'])
            self.assertIsNone(self.budget.public_allowance(self.owner)['model_calls'])
            self.assertEqual(self.repo.get('budget', self.session_key), {'calls': 27, 'decisions': 25})
        with self.cap(24):
            self.assertFalse(self.plan('A_SOURCE_ONLY')['can_start'])

    def test_daily_and_currency_guards_still_apply(self):
        today = dt.datetime.now(dt.timezone.utc).date().isoformat()
        global_row = {'day': today, 'decisions': Budget.DAILY_DECISIONS, 'calls': 600, 'spent_usd': 1}
        self.repo.put('budget', 'global', global_row)
        with self.cap(0):
            self.assertFalse(self.plan('A_SOURCE_ONLY')['can_start'])
            self.assertTrue(self.plan('C_JT_RULES')['can_start'])
            with self.assertRaises(JTError) as caught:
                self.reserve('decide')
            self.assertEqual(caught.exception.code, 'CALL_LIMIT')
            self.reserve('extract')
            self.repo.put('budget', 'global', {**global_row, 'spent_usd': config.MAX_COST})
            with self.assertRaises(JTError) as caught:
                self.reserve('explain_comparison')
            self.assertEqual(caught.exception.code, 'COST_LIMIT')
            self.assertEqual(self.repo.get('budget', self.session_key)['calls'], 25)

    def test_admin_grants_are_independent(self):
        self.repo.put('budget', self.session_key, {'calls': 500, 'decisions': 0})
        with self.cap(0), self.assertRaises(JTError) as caught:
            self.reserve('extract', admin=True)
        self.assertEqual(caught.exception.code, 'CALL_LIMIT')
