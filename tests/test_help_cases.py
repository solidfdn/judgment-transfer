import itertools
import json
import unittest
from unittest.mock import patch

import help_cases


class HelpCasesTests(unittest.TestCase):
    def test_catalog_revision_and_round_trip(self):
        catalog = help_cases.catalog("en")
        faq = json.loads((help_cases.FIXTURES / "help_catalog.json").read_text())
        self.assertEqual(faq["revision"], catalog["revision"])
        self.assertEqual(catalog["count"], 2223)
        seen = set()
        for family in catalog["families"]:
            fields = family["fields"]
            for options in itertools.product(*(f["options"] for f in fields)):
                choices = {field["id"]: option["value"] for field, option in zip(fields, options)}
                result = help_cases.scenario(family["id"], choices)
                self.assertNotIn(result["id"], seen)
                seen.add(result["id"])
                japanese = help_cases.scenario_by_id(result["id"], "ja")
                self.assertEqual(result["choices"], japanese["choices"])
                self.assertEqual(result["decision"], japanese["decision"])
                self.assertNotEqual(result["reason"], japanese["reason"])
                self.assertTrue(all(s["url"].startswith(help_cases.BASE) for s in result["sources"]))
        self.assertEqual(len(seen), 2223)

    def test_docker_help_only_policy_fallback(self):
        for key in ("invoice", "support"):
            original = help_cases._policies(key)
            help_cases._policies.cache_clear()
            exists = help_cases.Path.is_file
            with patch.object(help_cases.Path, "is_file",
                              lambda p: p.name != "domain_v1_reference.json" and exists(p)):
                self.assertEqual(help_cases._policies(key), original)

    def test_invoice_requires_confirmed_different_delivery(self):
        choices = {key: "yes" for key, *_ in help_cases._module("invoice").FIELDS}
        accepted = help_cases.scenario("invoice", choices)
        self.assertEqual(accepted["decision"]["rule_ids"], ["inv_staged"])
        self.assertEqual(accepted["before"]["action_id"], "hold_case")
        for value in ("no", "unknown"):
            with self.subTest(value=value):
                held = help_cases.scenario("invoice", {**choices, "distinct_delivery": value})
                self.assertEqual(held["decision"]["outcome"], "HOLD")
                self.assertEqual(held["decision"]["rule_ids"], [])

    def test_rejects_invalid_ids_or_partially_specified_cases(self):
        for identifier in ("SUP-9999", "INV-000", "OTHER-001", "EXP-0001\n"):
            with self.assertRaises(ValueError):
                help_cases.scenario_by_id(identifier)
        with self.assertRaises(ValueError):
            help_cases.scenario("invoice", {})
        with self.assertRaises(ValueError):
            help_cases.scenario_by_id("INV-001", "xx")
