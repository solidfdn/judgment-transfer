import json
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from flask import Flask
from help_answers import CATALOG, EDGE_CATALOG, SUPPLEMENT
from help_center import register
from help_topic_groups import SECTIONS, section_ids


class Links(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.urls = []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        if tag == 'a' and 'href' in dict(attrs):
            self.urls.append(urlsplit(dict(attrs)['href']))


class HelpQuestionDirectory(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parents[1] / 'app'
        app = Flask(__name__, template_folder=str(root / 'templates'))
        app.add_url_rule('/', 'home', lambda: '')
        register(app)
        cls.client = app.test_client()

    def test_each_topic_links_to_its_published_answers_in_both_languages(self):
        for lang in ('ja', 'en'):
            for group, _, _, expected in SECTIONS:
                with self.subTest(lang=lang, group=group):
                    page = self.client.get('/help/questions', query_string={
                        'group': group, 'lang': lang, 'from': 'demo'})
                    self.assertEqual(page.status_code, 200)
                    links = Links(page.get_data(as_text=True)).urls
                    answers = [url for url in links if 'answer' in parse_qs(url.query)]
                    self.assertEqual([parse_qs(link.query)['answer'][0] for link in answers],
                                     list(section_ids(expected)))
                    for link in answers:
                        self.assertEqual((link.path, link.fragment), ('/help/', 'ask-jt'))
                        self.assertEqual(parse_qs(link.query)['lang'], [lang])
                        self.assertEqual(parse_qs(link.query)['from'], ['demo'])
                    other = 'ja' if lang == 'en' else 'en'
                    self.assertTrue(any(link.path == '/help/questions' and parse_qs(link.query) ==
                                        {'group': [group], 'lang': [other], 'from': ['demo']}
                                        for link in links))

    def test_index_and_unknown_topic(self):
        urls = Links(self.client.get('/help/questions?lang=ja').get_data(as_text=True)).urls
        groups = [parse_qs(url.query)['group'][0] for url in urls if 'group' in parse_qs(url.query)]
        self.assertEqual(groups, [group for group, *_ in SECTIONS])
        self.assertEqual(self.client.get('/help/questions?group=unknown').status_code, 404)

    def test_every_published_question_has_one_topic(self):
        published = {entry['id'] for catalog in (CATALOG, EDGE_CATALOG, SUPPLEMENT)
                     for entry in json.loads(catalog.read_text(encoding='utf-8'))['entries']}
        grouped = [key for *_, ranges in SECTIONS for key in section_ids(ranges)]
        self.assertCountEqual(grouped, published)

    def test_help_home_and_topic_directory_open_inside_jt(self):
        for lang in ('ja', 'en'):
            with self.subTest(lang=lang):
                home = self.client.get('/help/', query_string={'lang': lang})
                self.assertEqual(home.status_code, 200)
                links = Links(home.get_data(as_text=True)).urls
                self.assertFalse(any(link.hostname == 'github.com' for link in links))
                directory = next(link for link in links if link.path == '/help/questions')
                self.assertEqual(parse_qs(directory.query).get('lang'), [lang])
                index = self.client.get(directory.geturl())
                self.assertEqual(index.status_code, 200)
                self.assertNotRegex(index.get_data(as_text=True), r'(?i)決勝|審査員|finale|jury')
