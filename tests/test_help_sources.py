import json
import unittest
from pathlib import Path
from urllib.parse import urlsplit

from flask import Flask

from help_answers import CATALOG, EDGE_CATALOG, SUPPLEMENT, answer
from help_center import register
from help_sources import PREFIX, identifier, passages


class HelpSourceReader(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parents[1] / "app"
        app = Flask(__name__, static_folder=str(root / "web"), template_folder=str(root / "templates"))
        app.add_url_rule("/", "home", lambda: "")
        register(app)
        cls.client = app.test_client()

    def test_every_topic_links_to_packaged_evidence_in_both_languages(self):
        for catalog in (CATALOG, EDGE_CATALOG, SUPPLEMENT):
            for entry in json.loads(catalog.read_text())["entries"]:
                for lang in ("en", "ja"):
                    match, = answer(entry["id"], lang)["matches"]
                    for source in match["sources"]:
                        link = urlsplit(source["read_url"])
                        self.assertFalse(link.netloc)
                        self.assertIn("lang=" + lang, link.query)
                        self.assertIn("answer=" + entry["id"], link.query)
                        self.assertIn(link.path.split("/")[-1], passages())
        for key in passages():
            reply = self.client.get("/help/sources/" + key)
            self.assertEqual(reply.status_code, 200, key)
            self.assertTrue(reply.data)
            reply.close()

    def test_original_policy_original_receipt_and_summary_open_without_github(self):
        for lang in ("ja", "en"):
            match, = answer("Q01", lang)["matches"]
            for source in match["sources"]:
                url = source["read_url"]
                reply = self.client.get(url)
                if source["url"].endswith("AQ-4176.pdf"):
                    self.assertEqual(reply.mimetype, "application/pdf")
                    self.assertTrue(reply.data.startswith(b"%PDF-"))
                    self.assertEqual(urlsplit(url).fragment, "page=2")
                elif source["url"].endswith("#L11-L15"):
                    self.assertIn(b"3. For a receipt made out to Alder Quay Operations", reply.data)
                    self.assertIn(b"answer=Q01#ask-jt", reply.data)
                reply.close()

    def test_invalid_source_keys_and_unpublished_files_do_not_resolve(self):
        for path in ("missing", "app%2Fconfig.py", identifier(PREFIX + "app/main.py")):
            self.assertEqual(self.client.get("/help/sources/" + path).status_code, 404)

    def test_scenario_and_before_state_citations_are_readable(self):
        for case in ("EXP-001", "SUP-001", "INV-001", "FIL-001"):
            scenario = self.client.get("/api/v1/help/scenarios", query_string={"lang": "ja", "id": case}).get_json()
            for state in (scenario, scenario.get("before")):
                if state:
                    for source in state["sources"]:
                        reply = self.client.get(source["read_url"])
                        self.assertEqual(reply.status_code, 200)
                        self.assertIn(("case=" + scenario["id"] + "#what-if").encode(), reply.data)
                        reply.close()
