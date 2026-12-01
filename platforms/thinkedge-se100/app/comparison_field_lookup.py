"""Resolve a question for one saved field of one explicitly identified comparison case."""
import re
import unicodedata


def normalized(text):
    text = unicodedata.normalize('NFKC', text).casefold().replace('’', "'")
    return ' '.join(text.split()).strip()


# Only omit a unit from the lookup name. The saved label (including the unit)
# is always used by the existing facts renderer, and ambiguous units stay unresolved.
CURRENCY_SUFFIX = re.compile(r'\s*\((?:usd|jpy|eur|gbp|cny|aud|cad|chf|円|日本円|米ドル|ユーロ|英ポンド)\)$')


def field_lookup_plan(cards, data):
    question = normalized(data['question']).rstrip('?!.。').strip()
    selected = data.get('case_id')
    if data['language'] == 'ja':
        match = re.fullmatch(
            r'(?:(?P<who>.+?)(?:さん|氏)?の)?(?P<field>.+?)'
            r'(?:は(?:いくら|おいくら|何|いくつ)(?:ですか|でしたか|でしょうか)?|'
            r'はいくらだった(?:のですか)?|を教えて(?:ください)?)', question)
    else:
        match = re.fullmatch(
            r"(?:what (?:is|was)|how much (?:is|was)) (?:(?P<who>.+?)'s |(?:the )?)"
            r"(?P<field>.+?)(?: (?:for|of) (?P<for_who>.+))?", question)
        if not match:
            match = re.fullmatch(r'how much did (?P<who>.+?) claim', question)
    if not match:
        return None

    slots = match.groupdict()
    subject = slots.get('who') or slots.get('for_who')
    if slots.get('who') and slots.get('for_who'):
        return None
    if subject in ('この案件', '選択中の案件', 'this case', 'the selected case'):
        subject = None
    if not subject and not selected:
        return None

    candidates = []
    for card in cards:
        if selected and card['case_id'] != selected:
            continue
        if subject:
            names = (card['case_id'], card['name'], *card.get('aliases', []))
            if not any(subject == normalized(name) for name in names if name):
                continue
        candidates.append(card)
    if len(candidates) != 1:
        return None

    card = candidates[0]
    if card.get('facts_verified') is not True:
        return None
    wanted = slots.get('field') or 'claimed amount'
    matches = []
    for field_id, label in card['field_labels'].items():
        label = normalized(label)
        if wanted in (label, CURRENCY_SUFFIX.sub('', label)):
            matches.append(field_id)
    if len(matches) != 1:
        return None
    return {'queries': [{'operation': 'facts', 'group': 'all', 'cases': [card['case_id']],
                         'fields': matches, 'passages': []}]}
