"""Check the simulated support grid against the written two-hour and 20-user rules."""

import itertools
import json
import unittest
from pathlib import Path

from core.models import permitted
import help_case_support as support


def expected_actions(choices):
    if choices["verified"] != "yes":
        return "hold_case", "hold_case"
    if choices["interrupted"] == "no":
        return "route_standard", "route_standard"
    if choices["interrupted"] != "yes":
        return "hold_case", "hold_case"
    if choices["affected_users"] == "20":
        return "route_high", "route_high"
    if "unknown" in choices.values():
        return "hold_case", "hold_case"
    urgent = (choices["time_critical"] == "yes" and choices["workaround"] == "no"
              and choices["hours_to_deadline"] in {"119m", "120m"})
    return "hold_case", "route_high" if urgent else "route_standard"


class SupportCaseTest(unittest.TestCase):
    def test_distinct_inputs_and_routing(self):
        fixture = Path(__file__).resolve().parents[1] / "app" / "fixtures" / support.FIXTURE
        policies = [json.loads((fixture / filename).read_text())
                    for filename in ("domain_v0.json", support.POLICY_FILE)]
        keys = [field[0] for field in support.FIELDS]
        options = [[option[0] for option in field[3]] for field in support.FIELDS]
        distinct_inputs = set()
        matched_rules = set()
        for selected in itertools.product(*options):
            choices = dict(zip(keys, selected))
            values = support.facts(choices)
            distinct_inputs.add(tuple(values[key] for key in keys))
            with self.subTest(choices=choices):
                for policy, expected in zip(policies, expected_actions(choices)):
                    action, rules, _ = permitted(policy, values)
                    self.assertEqual(action, expected)
                    self.assertIn(action, support.ACTIONS)
                    matched_rules.update(rules)
                    if not rules:
                        for lang in ("ja", "en"):
                            self.assertTrue(support.default_reason(choices, values, lang))
        self.assertEqual(len(distinct_inputs), 972)
        self.assertEqual(matched_rules, set(support.RULES))
