import re
import unittest
from html import escape, unescape
from pathlib import Path
from urllib.parse import urlsplit

from flask import Flask

from help_center import register


class SharedHelpAnswers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app_dir = Path(__file__).resolve().parents[1] / 'app'
        app = Flask(__name__, template_folder=str(app_dir / 'templates'))
        app.add_url_rule('/', 'home', lambda: '')
        register(app)
        cls.client = app.test_client()

    def test_shared_page_contains_the_same_answer_and_sources_without_javascript(self):
        for lang in ('ja', 'en'):
            for identifier in ('Q01', 'K115'):
                with self.subTest(language=lang, answer=identifier):
                    params = {'lang': lang, 'answer': identifier}
                    html = self.client.get('/help/', query_string=params).get_data(as_text=True)
                    article = re.search(r'<article id="ask-initial".*?</article>', html, re.S)
                    self.assertIsNotNone(article)
                    api = self.client.get('/api/v1/help/answer', query_string={'lang': lang, 'id': identifier})
                    match, = api.get_json()['matches']
                    self.assertIn(escape(match['answer'], quote=False), article.group())
                    source_list = re.search(r'<ul class="help-ask-sources">(.*?)</ul>', article.group(), re.S)[1]
                    links = [unescape(href) for href in re.findall(r'href="([^"]+)"', source_list)]
                    expected = [source['read_url'] for source in match['sources']
                                if source.get('read_url') and not source['is_qa_guide']]
                    self.assertTrue(links)
                    self.assertEqual(links, expected)
                    self.assertNotIn('target="_blank"', source_list)
                    for href in links:
                        self.assertFalse(urlsplit(href).netloc)
                        with self.client.get(href) as response:
                            self.assertEqual(response.status_code, 200)

    def test_shared_page_only_renders_one_canonical_answer(self):
        for query in ('answer=Q01&answer=Q10', 'case=SUP-005&answer=Q01', 'answer=Q999', 'answer=Q01-extra'):
            with self.subTest(query=query):
                response = self.client.get('/help/?' + query)
                self.assertEqual(response.status_code, 200)
                self.assertNotIn(b'id="ask-initial-data"', response.data)

    def test_shared_page_leads_with_the_record_and_shares_only_the_answer_id(self):
        for lang in ('ja', 'en'):
            with self.subTest(language=lang):
                page = self.client.get('/help/', query_string={
                    'lang': lang, 'from': 'demo', 'answer': 'Q01',
                }).get_data(as_text=True)
                article = re.search(r'<article id="ask-initial".*?</article>', page, re.S).group()
                self.assertIn('1–75', article)
                self.assertIn(f'href="/help/?lang={lang}&amp;answer=Q01#ask-jt"', article)
