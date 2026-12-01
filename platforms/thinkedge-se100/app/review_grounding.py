"""Project provider suggestions to verifiable original passages or unresolved questions."""
import json
import re

from adapters.source_locations import PASSAGE_CHARS
from request_language import language

POLICY = 'original-passages-v1'
SOURCE_MARKER = '@source'
ASPECT_QUESTIONS = {
    'purpose_scope': ('Which work is covered, and where does this procedure start and end?', 'どの業務が対象で、この手順はどこからどこまでを扱いますか。'),
    'required_information': ('Which information must be recorded before the work can proceed?', '作業を進める前に、どの情報を記録する必要がありますか。'),
    'steps_operations': ('Which action comes next and who performs it?', '次に誰が何を行いますか。'),
    'decision_conditions': ('Which condition determines the next action?', 'どの条件で次の対応が決まりますか。'),
    'exceptions_human_review': ('When must the work be held, and who resolves the exception?', 'どの場合に作業を保留し、誰に確認しますか。'),
    'completion': ('What must be confirmed before this work can be closed or handed over?', '何を確認できれば、この業務を完了または引き継げますか。'),
}
FIELD_LINE = re.compile(r'\s*([A-Za-z][A-Za-z0-9_-]{0,63})\s*[:=：]\s*(\S.*?)\s*')
QUOTED_OUTCOME = re.compile(r'(.+?)(?:場合(?:に)?は|とき(?:に)?は|なら|たら)[、，,\s]*「([^」]+)」(?:とする|にする|へ進める|に回す)?$')
OCR_QUOTED_OUTCOME = re.compile(r'(.+?)(?:場合(?:に)?は|とき(?:に)?は|なら|たら)[、，,\s]*`\s*([^「」`]+)」(?:とする|にする|へ進める|に回す)?$')


def bilingual(en, ja):
    return ja if language() == 'ja' else en


def written_outcome(sentence, *, from_media=False):
    # Some Japanese OCR models emit a backtick for 「. Accept that single glyph
    # in this exact structural position, keeping the recorded quotation untouched.
    match = QUOTED_OUTCOME.fullmatch(sentence)
    return match or (OCR_QUOTED_OUTCOME.fullmatch(sentence) if from_media else None)


def quoted_action_conflicts(resolver):
    """Find explicit different actions for the same written condition."""
    actions = {}
    for source in resolver.sources.values():
        if source['mime'] not in ('text/plain', 'application/pdf') and not source.get('local_media'):
            continue
        for passage in resolver.passages(source):
            for sentence in re.split(r'[。！？\n]', passage['text']):
                match = written_outcome(sentence.strip(), from_media=bool(source.get('local_media')))
                if not match:
                    continue
                condition, action = (part.strip() for part in match.groups())
                options = actions.setdefault(condition, {})
                if action not in options and len(options) < 2:
                    options[action] = {'source_id': source['source_id'], 'version_hash': source['version_hash'],
                                       'locator': passage['locator'], 'quote': passage['text']}
    return [(condition, tuple(options), list(options.values())) for condition, options in actions.items()
            if len(options) > 1]


def require_agreeing_actions(resolver):
    from core.models import JTError

    if quoted_action_conflicts(resolver):
        raise JTError('SOURCE_ACTION_CONFLICT', 'Source materials give different actions for the same condition. '
                      'Review both passages and have the task owner write the applicable condition.', 409)


def scalar_fields(text):
    """Read explicit key/value records only. Natural-language sentences never establish typed fields here."""
    try:
        parsed = json.loads(text, object_pairs_hook=list)
    except ValueError:
        parsed = None
    if isinstance(parsed, list):
        for pair in parsed:
            if isinstance(pair, tuple) and len(pair) == 2 and isinstance(pair[0], str):
                if type(pair[1]) in (str, int, float, bool):
                    yield pair
        return
    match = FIELD_LINE.fullmatch(text)
    if match:
        try:
            value = json.loads(match[2])
        except ValueError:
            value = match[2]
        if type(value) in (str, int, float, bool):
            yield match[1], value


def collect_records(resolver, observations):
    wanted = {name for item in observations if (name := item.get('field_id') or item.get('source_field'))}
    records = {}
    if not wanted:
        return records
    for source in resolver.sources.values():
        if source['mime'] not in ('text/plain', 'application/pdf') and not source.get('local_media'):
            continue
        for passage in resolver.passages(source):
            for field, value in scalar_fields(passage['text']):
                if field not in wanted:
                    continue
                choices = records.setdefault(field, {})
                # A single example for each distinct typed value is enough to expose a conflict.
                if len(choices) < 4:
                    typed = (type(value), value)
                    choices.setdefault(typed, {'source_id':source['source_id'], 'version_hash':source['version_hash'],
                        'locator':passage['locator'], 'quote':passage['text']})
    return records


def literal(value):
    if isinstance(value, str):
        text = value.strip()
        if len(text) > 1 and (text[0],text[-1]) in (('「','」'),('『','』'),('“','”'),('"','"')):
            return text[1:-1].strip()
        return text
    return None


def grounds_check(item, resolver):
    refs = item['source_refs']
    if item['status'] == 'documented':
        claim = literal(item['finding'])
        use_primary = item['finding'] == SOURCE_MARKER
        for ref in refs[:1] if use_primary else refs:
            wording = ref['quote'].strip()
            if (wording and len(wording) <= PASSAGE_CHARS and resolver.whole_statement(ref) and
                    (use_primary or item['finding'].strip() == wording or claim == wording)):
                return {**item, 'finding': wording}
        # Keep the original material available to the reviewer, without presenting the proposed meaning as fact.
        return {**item, 'status':'needs_clarification', 'finding':bilingual(
            *ASPECT_QUESTIONS[item['aspect']])}
    if item['status'] == 'needs_clarification':
        finding = bilingual('Confirm the applicable condition with the task owner.', '適用する条件を業務担当者に確認してください。')
    else:
        finding = bilingual('The review did not identify a supporting passage.', 'この点の根拠となる箇所を特定できませんでした。')
    return {**item, 'finding':finding}


def statement_id(records, sequence):
    # Explicit customer fields can themselves be named source_statement_N.
    name = f'source_statement_{sequence}'
    while name in records:
        name += '_'
    return name


def grounds_observation(item, records, sequence):
    refs = item['source_refs']
    choices = records.get(item['field_id'], {})
    if len(choices) > 1:
        return {**item, 'value':None, 'status':'UNRESOLVED', 'source_refs':list(choices.values())}
    if item['status'] == 'UNRESOLVED' or len(choices) == 1:
        value = item['value']
        original = choices.get((type(value), value))
        if item['status'] == 'OBSERVED' and original in refs:
            return item
        return {**item, 'value':None, 'status':'UNRESOLVED'}
    textual = [ref for ref in refs if ref['quote'].strip()]
    if not textual or item['status'] != 'OBSERVED':
        return {**item, 'value':None, 'status':'UNRESOLVED'}
    # A procedure is written in natural language. Retain its literal statement without attaching
    # a fabricated boolean, amount or policy conclusion to a model-invented field name.
    return {'field_id':statement_id(records, sequence), 'value':textual[0]['quote'],
            'status':'OBSERVED','source_refs':refs}


def review_summary(checks):
    documented = sum(check['status'] == 'documented' for check in checks)
    return bilingual(f'Original passages were identified for {documented} of the six review topics.',
                     f'6つの確認項目のうち、{documented}項目に対応する原文を特定しました。')


# Detect explicit opposite statements without guessing whether differently worded policies have equivalent meaning.
EN_POLARITY = re.compile(r'\b(?:(not )?(required|permitted|allowed|authorized|mandatory)\b|'
                         r'(must|may|shall|can)\b( not\b)?)', re.I)
JA_POLARITY = re.compile(r'必要|不要|できません|できない|できます|できる|認めません|認めない|認めます|認める')
JA_FORMS = {'必要':('need',True), '不要':('need',False), 'できる':('can',True), 'できます':('can',True),
            'できない':('can',False), 'できません':('can',False), '認める':('allow',True), '認めます':('allow',True),
            '認めない':('allow',False), '認めません':('allow',False)}


def signals(text):
    for field, value in scalar_fields(text):
        yield ('field', field), (type(value), value)
    for sentence in re.split(r'[。！？!?\n]|(?<=\w)\.(?:\s+|$)', text.casefold()):
        sentence = ' '.join(sentence.split())
        if not sentence:
            continue
        for match in EN_POLARITY.finditer(sentence):
            term = match[2] or match[3]
            context = sentence[:match.start()] + '[' + term + ']' + sentence[match.end():]
            if len(sentence) - len(match[0]) >= 4:
                yield ('statement', context), not (match[1] or match[4])
        for match in JA_POLARITY.finditer(sentence):
            term, positive = JA_FORMS[match[0]]
            context = sentence[:match.start()] + '[' + term + ']' + sentence[match.end():]
            if len(sentence) - len(match[0]) >= 4:
                yield ('statement', context), positive


def competing_passages(resolver, checks):
    selected = {}
    for item in checks:
        for ref in item['source_refs']:
            source = resolver.sources.get(ref['source_id'])
            if not source:
                continue
            excerpt = resolver.excerpt(source, ref['locator'])
            if excerpt and len(excerpt) <= 16384:
                for key, _ in signals(excerpt):
                    selected.setdefault(key, {})
    if not selected:
        return {}
    for source in resolver.sources.values():
        if source['mime'] not in ('text/plain','application/pdf') and not source.get('local_media'):
            continue
        for passage in resolver.passages(source):
            for key, state in signals(passage['text']):
                if key in selected and len(selected[key]) < 2:
                    selected[key].setdefault(state, {'source_id':source['source_id'], 'version_hash':source['version_hash'],
                        'locator':passage['locator'], 'quote':passage['text']})
    return {key:list(variants.values()) for key,variants in selected.items() if len(variants) > 1}


def mark_conflict(item, conflicts):
    for ref in item['source_refs']:
        for key, _ in signals(ref['quote']):
            if key in conflicts:
                return {**item, 'status':'needs_clarification', 'source_refs':conflicts[key],
                    'finding':bilingual('The source passages give different conditions or values. Confirm which applies.',
                                        '資料の間で条件または値が異なります。どちらを適用するか確認してください。')}
    return item


def draft_observations(observations, resolver):
    """Rebind stored observations, including legacy ones, before exposing them to the draft model."""
    from core.models import JTError
    projected = []
    records = collect_records(resolver, observations)
    quote_bytes = 0
    for index, observation in enumerate(observations,1):
        refs = []
        for selection in observation['source_refs']:
            source = resolver.sources.get(selection['source_id'])
            if source is None or selection['version_hash'] != source['version_hash']:
                continue
            try:
                ref = resolver.resolve({k:selection[k] for k in ('source_id','locator')})
            except JTError:
                continue
            if ref not in refs:
                refs.append(ref)
        current = grounds_observation({**observation, 'source_refs':refs}, records, index)
        size = sum(len(ref['quote'].encode('utf-8')) for ref in current['source_refs'])
        if size + quote_bytes <= 96_000:
            projected.append(current)
            quote_bytes += size
    return projected
