"""Exercise the receipt what-ifs against both published reference policies."""

import itertools
import json
import unittest
from collections import Counter
from pathlib import Path

import help_case_expense as expense
from core.models import permitted


class ExpenseHelpCasesTest(unittest.TestCase):
    def test_every_receipt_combination_matches_the_reference_policy(self):
        directory = Path(__file__).resolve().parents[1] / 'app/fixtures' / expense.FIXTURE
        domains = [json.loads((directory / filename).read_text())
                   for filename in ('domain_v0.json', expense.POLICY_FILE)]
        keys = [field for field, *_ in expense.FIELDS]
        options = [[option[0] for option in field[3]] for field in expense.FIELDS]
        observed = set()
        transitions = Counter()
        for combination in itertools.product(*options):
            c = dict(zip(keys, combination))
            with self.subTest(choices=c):
                facts = expense.facts(c)
                self.assertEqual(set(facts), {f['field_id'] for f in domains[0]['input_fields']})
                observed.add(tuple(sorted(facts.items())))
                actions = []
                for version, domain in enumerate(domains):
                    values = {**facts, 'status': 'NEW'}
                    action, rules, _ = permitted(domain, values)
                    self.assertEqual(action, self.expected_next(c, version))
                    self.assertIn(action, expense.ACTIONS)
                    for rule in rules:
                        self.assertIn(rule, expense.RULES)
                    if not rules:
                        self.assertTrue(expense.default_reason(c, facts, 'ja'))
                        self.assertTrue(expense.default_reason(c, facts, 'en'))
                    actions.append(action)
                transitions[tuple(actions)] += 1
        self.assertEqual(len(observed), 1008)
        self.assertEqual(transitions['hold_case', 'ready_for_approval'], 1)
        self.assertEqual(transitions['hold_case', 'return_for_correction'], 2)

    @staticmethod
    def expected_next(c, version):
        if c['stay'] != 'match':
            return 'hold_case'
        if c['guest'] == 'other':
            return 'return_for_correction'
        accepted_addressees = ('company', 'claimant') if version == 1 else ('company',)
        if c['guest'] != 'claimant' or c['bill_to'] not in accepted_addressees:
            return 'hold_case'
        if c['payment'] != 'paid' or c['amount'] == 'missing':
            return 'hold_case'
        if c['amount'] == 'match':
            return 'ready_for_approval'
        return 'return_for_correction'


if __name__ == '__main__':
    unittest.main()
