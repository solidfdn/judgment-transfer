import json
import unittest
from unittest.mock import patch

from core import models
from help_answers import CATALOG, EDGE_CATALOG, SUPPLEMENT, REPOSITORY, _pinned_url, _policy, answer


class PublicHelp(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
        edges = json.loads(EDGE_CATALOG.read_text(encoding="utf-8"))
        cls.catalog["entries"].extend(edges["entries"])
        cls.catalog["entries"].extend(json.loads(SUPPLEMENT.read_text(encoding="utf-8"))["entries"])

    def test_each_published_question_in_both_languages_returns_its_cited_passage(self):
        for item in self.catalog["entries"]:
            for lang in ("en", "ja"):
                with self.subTest(entry=item["id"], language=lang):
                    passage = item[lang]
                    result = answer(passage["question"], lang)
                    self.assertEqual(result["status"], "answered")
                    match, = result["matches"]
                    self.assertEqual(match["id"], item["id"])
                    self.assertEqual(match["answer"], passage["answer"])
                    self.assertEqual(match["sources"][0]["url"], passage["source_url"])
                    self.assertEqual(match["source_url"], passage["source_url"])
                    self.assertEqual(result["revision"], self.catalog["revision"])
                    for source in match["sources"]:
                        self.assertTrue(source["label"])
                        self.assertTrue(source["url"].startswith(REPOSITORY + result["revision"] + "/"))

    def test_natural_questions_and_cross_language_help(self):
        for query, key in (
            ("How much did the live reading test cost?", "Q20"),
            ("What file formats can I upload?", "Q05"),
            ("Who can approve a rule?", "Q14"),
            ("what does JT do?", "Q02"),
            ("What happens if I upload a scanned PDF?", "Q05"),
            ("How do I run it locally?", "G03"),
            ("Can I run the unit tests?", "G09"),
            ("どのファイル形式に対応していますか？", "Q05"),
            ("費用はどれくらいですか？", "Q20"),
            ("後任の理解", "Q19"),
            ("ワーカーURL", "G05"),
            ("Ｑ１７", "Q17"),
        ):
            with self.subTest(query=query):
                result = answer(query, "ja")
                self.assertEqual(result["status"], "answered")
                match, = result["matches"]
                self.assertEqual(match["id"], key)
                passage = next(item["ja"] for item in self.catalog["entries"] if item["id"] == key)
                self.assertEqual(match["answer"], passage["answer"])

    def test_comparing_jt_to_a_document_assistant_returns_only_the_published_jt_workflow(self):
        for lang, question in (
            ("en", "How is JT different from NotebookLM?"),
            ("en", "How do NotebookLM and Judgment Transfer differ?"),
            ("en", "Why would my team use JT instead of NotebookLM to ask questions about a procedure?"),
            ("ja", "NotebookLMとJTは何が違うの？"),
        ):
            with self.subTest(question=question):
                self.assertEqual(answer(question, lang)["matches"], answer("Q04", lang)["matches"])
        for lang, question in (
            ("en", "How much does NotebookLM cost?"),
            ("ja", "NotebookLMの料金はいくらですか？"),
            ("en", "How do I export an audio file in NotebookLM?"),
            ("en", "How does JT compare to NotebookLM on accuracy?"),
            ("ja", "NotebookLMとJTの価格の違いは？"),
        ):
            with self.subTest(question=question):
                self.assertEqual(answer(question, lang)["status"], "unavailable")

    def test_opening_an_original_receipt_distinguishes_navigation_from_case_questions(self):
        for lang, question, expected in (
            ("en", "How does someone using the app for the first time find the original receipt?", "Q31"),
            ("ja", "初めて使います。領収書の原本はどこで開けますか？", "Q31"),
            ("en", "Where can I find the original receipt in my own workspace the first time?", "K100"),
            ("ja", "初めて使います。私の作業画面に登録した領収書の原本はどこで開けますか？", "K100"),
            ("en", "Where can I inspect Sam's original evidence?", "K018"),
            ("ja", "ジェイミーの領収書の本人と会社の支払額はいくらですか？", "Q11"),
            ("en", "Was Gemini told in advance to check who Rowan's receipt was addressed to?", "Q07"),
            ("ja", "ローワンの宿泊申請で、規程の抜けに気づいた手がかりはどこですか？", "Q01"),
        ):
            with self.subTest(question=question):
                self.assertEqual(answer(question, lang)["matches"], answer(expected, lang)["matches"])

    def test_oral_paraphrases_disambiguate_product_use_sources_and_rule_changes(self):
        cases = {
            "Q01": ("Geminiは未記載の条件に気づけたのか", "Can Gemini detect a missing decision condition?",
                    "Can Gemini spot an undocumented decision rule?"),
            "Q02": ("どんなサービスですか", "そもそも何ができるの？", "なにができるの？"),
            "Q07": ("領収書の宛名を探すようGeminiに指示したのか", "プロンプトで宛名を指定しましたか"),
            "Q10": ("What did the new rule actually change?", "Which outcome changed after the revised rule?"),
            "Q12": ("What happens if two rules disagree?", "Two approved conditions conflict; what then?"),
            "Q16": ("文書を誰が読めますか", "文書の閲覧は誰ができますか", "Who can access raw documents?"),
            "Q17": ("What does the 10/10 score mean?", "What does 10/10 mean?"),
        }
        for key, questions in cases.items():
            for query in questions:
                with self.subTest(query=query):
                    response = answer(query)
                    self.assertEqual(response["status"], "answered")
                    self.assertEqual(response["matches"][0]["id"], key)

    def test_choices_are_real_questions_and_do_not_release_an_answer(self):
        for phrase in ("cost and privacy", "費用とプライバシー"):
            response = answer(phrase)
            self.assertEqual(response["status"], "choices")
            self.assertEqual({match["id"] for match in response["matches"]}, {"Q16", "Q20"})
            for choice in response["matches"]:
                self.assertNotIn("answer", choice)
                self.assertEqual(answer(choice["id"])["matches"][0]["question"], choice["question"])
        self.assertEqual(answer("approval")["status"], "choices")
        self.assertEqual({m["id"] for m in answer("How accurate is JT?")["matches"]}, {"Q17", "Q18"})

    def test_sample_contract_rates_remain_distinct_from_product_pricing(self):
        for query, expected in (
            ("For INV-014, what was the monthly rate in its contract?", "K115"),
            ("What monthly fee did the contract for invoice 016 specify?", "K119"),
            ("請求書014の契約上の月額報酬はいくらでしたか。", "K115"),
        ):
            with self.subTest(query=query):
                result = answer(query)
                self.assertEqual(result["status"], "answered")
                self.assertEqual(result["matches"][0]["id"], expected)
        self.assertEqual(answer("What is the JT monthly subscription rate for INV-014?")["status"], "unavailable")

    def test_distinct_action_and_evidence_requests(self):
        cases = (
            ("When Sam handed in his original claim, whose name was printed on the invoice from the hotel?", "K015"),
            ("What if two equally ranked conditions both say to advance?", "K144"),
            ("If equally ranked conditions prescribe opposite actions, which one wins?", "K143"),
        )
        for query, key in cases:
            with self.subTest(query=query):
                result = answer(query)
                self.assertEqual(result["status"], "answered")
                self.assertEqual(result["matches"][0]["id"], key)
        for query in ("How do I change the password for the PDF on my laptop?",
                      "PDFのパスワードを変更する方法は？",
                      "会場の来場者数と同時読解テストの参加者数は同じですか。",
                      "How many attendees were at the simultaneous review demo?",
                      "私の今朝の案件では二人の旅費をそれぞれ何ドルにした？"):
            with self.subTest(query=query):
                self.assertEqual(answer(query)["status"], "unavailable")
        self.assertEqual(answer("Does JT accept password-protected PDFs?")["matches"][0]["id"], "K123")

    def test_unsupported_questions_are_held_even_if_one_topic_word_matches(self):
        for query in ("", "Q99", "weather in Tokyo", "今日の東京の天気", "enterprise license cost per month",
                      "Does JT integrate with Oracle Netsuite?", "どこのホテルに予約できますか？",
                      "What does the price of gold cost?", "How much does the source review cost per seat?",
                      "What is the monthly cost of live test runs?", "本番サービスの月額料金はいくら？", "x" * 501):
            with self.subTest(query=query):
                response = answer(query)
                self.assertEqual(response["status"], "unavailable")
                self.assertEqual(response["matches"], [])

    def test_native_rules_gate_the_answer_and_return_their_rule_ids(self):
        policy = _policy()
        self.assertEqual(models.validate_domain(policy), policy)
        for query, action, rule_ids in (
            ("Q20", "answered", ["single_sourced_passage"]),
            ("cost and privacy", "choices", ["clarify_sourced_question"]),
            ("weather in Tokyo", "unavailable", []),
        ):
            with self.subTest(query=query), patch.object(models, "permitted", wraps=models.permitted) as evaluate:
                response = answer(query)
                evaluate.assert_called_once()
                self.assertEqual(response["decision"], {
                    "action_id": action, "rule_ids": rule_ids, "policy_version": policy["version"]})
        for pinned in (False, None):
            with self.subTest(pinned=pinned):
                action, _, _ = models.permitted(policy, {"candidate_count": 1, "coverage": 1, "pinned": pinned})
                self.assertEqual(action, "unavailable")
        with patch.object(models, "permitted", return_value=("unavailable", [], "held")):
            self.assertEqual(answer("Q20")["matches"], [])

    def test_scenario_prefills_only_recognized_explicit_facts(self):
        for query, family, facts in [
            ("請求番号が重複しています", "invoice", {"number_repeated": "yes"}),
            ("If 20 users are affected and no workaround is available", "support",
             {"affected_users": "20", "workaround": "no"}),
            ("スキャンPDFを空のワークスペースにアップロード", "file-upload",
             {"file_profile": "scanned-pdf", "workspace_state": "empty"}),
            ("What if at least 20 users are affected?", "support", {}),
            ("What if the invoice number is repeated or unique?", "invoice", {}),
            ("Is the invoice number repeated?", "invoice", {}),
            ("If the file is not a scanned PDF", "file-upload", {}),
        ]:
            with self.subTest(query=query):
                response = answer(query)
                self.assertEqual(response["scenario_family"], family)
                self.assertEqual(response["scenario_facts"], facts)
        self.assertEqual(answer("SUP-0001")["scenario_id"], "SUP-001")
        self.assertNotIn("scenario_id", answer("SUP-9999"))

    def test_documented_topic_requires_the_right_context(self):
        for question, expected in (
            ("Was Gemini instructed to check whose name was on the receipt?", "Q07"),
            ("Which parts of the live demonstration are replayed from saved results?", "Q03"),
            ("同じ判断を再現するために固定する入力は？", "Q29"),
        ):
            with self.subTest(question=question):
                reply = answer(question)
                self.assertEqual(reply["status"], "answered")
                self.assertEqual(reply["matches"][0]["id"], expected)
        for question, wrong in (
            ("How many expense reports can a reviewer submit simultaneously?", "Q20"),
            ("Can a live recording of an employee interview be uploaded?", "Q03"),
        ):
            with self.subTest(question=question):
                reply = answer(question)
                self.assertFalse(reply["status"] == "answered" and reply["matches"][0]["id"] == wrong)

    def test_private_lookup_is_not_routed_to_a_public_case(self):
        for question in ("What amount is on my uploaded receipt?",
                         "私が昨日取り込んだ見積書にある取引先の電話番号は？"):
            with self.subTest(question=question):
                self.assertEqual(answer(question)["status"], "unavailable")

    def test_specific_case_fields_and_documented_rule_roles(self):
        for query, key in (
            ("How much of Alex's stay was prepaid by the company?", "K004"),
            ("ジェイミーの自腹はいくら？", "K049"),
            ("Why would I need Gemini if the rules make the decision?", "K186"),
            ("What happens when two experienced reviewers disagree on the rule?", "K188"),
        ):
            with self.subTest(query=query):
                result = answer(query)
                self.assertEqual(result["status"], "answered")
                self.assertEqual([item["id"] for item in result["matches"]], [key])

    def test_unsupported_case_fields_and_measurements_do_not_assert_a_fact(self):
        for query in ("How much did Rowan spend on airfare?",
                      "How much did the Claude reading cost per document?",
                      "How long would 800 simultaneous reading requests take?",
                      "Which approval did you mean?"):
            with self.subTest(query=query):
                result = answer(query)
                self.assertIn(result["status"], ("choices", "unavailable"))
                self.assertTrue(all("answer" not in item for item in result["matches"]))

    def test_related_passages_and_bare_amounts_require_reader_selection(self):
        facts = {"candidate_count": 1, "coverage": 1.0, "pinned": True,
                 "related": True, "topic_signature": False}
        self.assertEqual(models.permitted(_policy(), facts)[:2],
                         ("choices", ["related_published_questions"]))
        for question in ("How much?", "あの差額って？"):
            with self.subTest(question=question):
                result = answer(question)
                self.assertEqual(result["status"], "choices")
                self.assertTrue(all("answer" not in item for item in result["matches"]))

    def test_sources_must_be_immutable_paths_in_this_repository(self):
        sha = self.catalog["revision"]
        for url in ("https://example.org/", REPOSITORY + "main/README.md", REPOSITORY + sha + "/../private",
                    REPOSITORY + sha + "/a%2f..%2fb", REPOSITORY + sha + "/README.md?redirect=away"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                _pinned_url(url, sha)


if __name__ == "__main__":
    unittest.main()
