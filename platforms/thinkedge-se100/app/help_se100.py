"""Cited help and read-only practice cases for the SE100 edition."""
from difflib import SequenceMatcher
from functools import lru_cache
import json
from pathlib import Path
import re
import unicodedata
from urllib.parse import urlencode

from core.models import digest
from domestic_expense import approved, assess, materials

CATALOG = json.loads((Path(__file__).parent / 'fixtures/help_se100.json').read_text(encoding='utf-8'))
GROUPS = CATALOG['groups']
ENTRIES = {item['id']: item for item in CATALOG['questions']}
CLAIM_OPTIONS = {'original': (0, '原本の申請額', 'Original amount'),
                 'increase': (1000, '原本より1,000円多い', '¥1,000 more than the original'),
                 'decrease': (-1000, '原本より1,000円少ない', '¥1,000 less than the original')}
OUTCOMES_EN = {
    'ready_for_approval': ('Document check complete; awaiting manager approval', 'The evidence meets the requirements for routing to a manager.'),
    'hold_addressee': ('Check the receipt addressee with Accounts Payable', 'The receipt has a non-company addressee that the current instructions do not cover.'),
    'hold_evidence': ('Request additional payment evidence', 'The folio does not verify who paid, how much the employee paid, or whether payment completed.'),
    'return_for_correction': ('Ask the employee to correct the claim amount', 'The verified out-of-pocket amount differs from the claim.'),
    'hold_identity': ('Check the guest and dates with Accounts Payable', 'The guest or dates do not match the travel approval.'),
}


def localized(ja, en, lang):
    return ja if lang == 'ja' else en


def text_key(text):
    return re.sub(r'[\s\W_]+', '', unicodedata.normalize('NFKC', text).casefold())


@lru_cache(maxsize=2)
def terms(lang):
    return {item['id']: {text_key(alias) for alias in item[lang]}
            for item in ENTRIES.values()}


def source_link(key, label, lang, **args):
    query = urlencode({'lang': lang, **args})
    return {'read_url': '/help/sources/' + digest(key)[:32] + '?' + query, 'label': label}


@lru_cache(maxsize=1)
def travel():
    pack, baseline, draft, _ = materials()
    documents = {doc['id']: doc for case in pack['cases'] for doc in case['documents']}
    documents.update({doc['id']: doc for doc in (pack['policy'], pack['supplement'])})
    return pack['cases'], baseline, approved(draft, 'デモ教材・担当者の補足'), documents


def source_views(context):
    entries = {}
    for key, topic in context['topics'].items():
        for part in topic['sections']:
            entries[digest(key + '/' + part['id'])[:32]] = {'title': part['title'],
                'blocks': [('line', p) for p in part['paragraphs']],
                'page': key, 'section': part['id']}
    for key, doc in travel()[3].items():
        entries[digest(key)[:32]] = {'title': doc['title'],
            'blocks': [('line', f'{i}. {p}') for i, p in enumerate(doc['lines'], 1)],
            'page': 'compare', 'section': 'travel-samples'}
    return entries


def answer(query, context):
    lang = context['lang']
    normalized = text_key(query)
    exact = [key for key, names in terms(lang).items() if normalized and normalized in names]
    if query.upper() in ENTRIES:
        exact = [query.upper()]
    choices = exact
    rule = ''
    status = 'unavailable'
    if len(exact) == 1:
        status = 'answered'
        rule = 'published_topic'
    elif not exact and len(normalized) >= (2 if lang == 'ja' else 3):
        ranked = []
        for key, names in terms(lang).items():
            score = max(0.8 if normalized in term else SequenceMatcher(None, normalized, term).ratio()
                        for term in names)
            if score >= 0.59:
                ranked.append((score, key))
        choices = [key for _, key in sorted(ranked, key=lambda x: (-x[0], x[1]))[:4]]
    if choices and status != 'answered':
        status = 'choices'
        rule = 'choose_related_topic'
    matches = []
    for key in choices:
        spec = ENTRIES[key]
        match = {'id': key, 'question': spec[lang][0]}
        if status == 'answered':
            topic, section = spec['source'].split('/')
            part = next(part for part in context['topics'][topic]['sections'] if part['id'] == section)
            selected = spec.get('paragraphs')
            paragraphs = part['paragraphs'] if selected is None else [part['paragraphs'][i] for i in selected]
            refs = [source_link(spec['source'], part['title'], lang, answer=key)]
            refs.extend(source_link(doc_id, travel()[3][doc_id]['title'], lang, answer=key)
                        for doc_id in spec.get('originals', []))
            match.update(answer='\n\n'.join(paragraphs), sources=refs)
        matches.append(match)
    return {'status': status, 'matches': matches, 'decision': {
        'policy_version': 1, 'action_id': status, 'rule_ids': [rule] if rule else []}}


def scenario_catalog(lang):
    cases, _, _, _ = travel()
    fields = [
        {'id': 'claim_case', 'label': localized('試したい案件', 'Sample claim', lang),
         'options': [{'value': case['id'], 'label': case['name']} for case in cases]},
        {'id': 'claim_amount', 'label': localized('宿泊費申請額', 'Claim amount', lang),
         'options': [{'value': key, 'label': localized(ja, en, lang)}
                     for key, (_, ja, en) in CLAIM_OPTIONS.items()]}
    ]
    count = len(cases) * len(CLAIM_OPTIONS)
    return {'count': count, 'families': [{'id': 'domestic-expense', 'count': count,
        'label': localized('国内出張の宿泊費', 'Domestic travel expenses', lang), 'fields': fields}]}


def scenario(params, lang):
    cases, baseline, supplemented, documents = travel()
    options = list(CLAIM_OPTIONS)
    if set(params) == {'id'}:
        match = re.fullmatch(r'EXP-([0-9]{3})', params['id'])
        if not match or not 1 <= int(match[1]) <= len(cases) * len(options):
            raise ValueError('Unknown sample')
        i, j = divmod(int(match[1]) - 1, len(options))
    elif set(params) == {'family', 'claim_case', 'claim_amount'} and params['family'] == 'domestic-expense':
        i = next((index for index, case in enumerate(cases) if case['id'] == params['claim_case']), -1)
        if i < 0 or params['claim_amount'] not in CLAIM_OPTIONS:
            raise ValueError('Choose a valid case and amount')
        j = options.index(params['claim_amount'])
    else:
        raise ValueError('Choose a valid case and amount')
    case, choice = cases[i], options[j]
    case_id = f'EXP-{i*len(options)+j+1:03d}'
    amount = case['facts']['claimed_amount_jpy'] + CLAIM_OPTIONS[choice][0]
    edited = None if choice == 'original' else {'id': 'trial-claim',
        'lines': [f'変更後の宿泊費申請額　{amount:,}円']}
    before = assess(baseline, case, amount, edited)
    after = assess(supplemented, case, amount, edited)
    refs = dict.fromkeys(item['document_id'] for decision in (after, before)
                         for field in ('refs', 'case_refs') for item in decision[field]
                         if item['document_id'] in documents)
    sources = [source_link(key, documents[key]['title'], lang, case=case_id) for key in refs]
    before_answer = localized(before['label'], OUTCOMES_EN[before['action_id']][0], lang)
    after_answer = localized(after['label'], OUTCOMES_EN[after['action_id']][0], lang)
    reason = localized(f'申請額 {amount:,}円。' + after['reason'],
                       f'Claim amount: ¥{amount:,}. ' + OUTCOMES_EN[after['action_id']][1], lang)
    return {'id': case_id, 'family':'domestic-expense', 'choices': {'claim_case': case['id'], 'claim_amount': choice},
            'before': {'answer': before_answer}, 'answer': after_answer, 'reason': reason,
            'changed': before['action_id'] != after['action_id'],
            'decision': {key: after[key] for key in ('action_id','rule_ids')}, 'sources': sources}
