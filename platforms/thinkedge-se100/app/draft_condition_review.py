"""Semantic defects whose presence can be established from a draft's own evidence."""
import re
import unicodedata

from core.models import JTError

CONFLICT_PREFIX = ('同じ条件に複数の対応案があります（', 'The draft proposes different actions for the same conditions (')
MESSAGES = {
    'self_comparison': ('Select the other field to compare. Both sides currently use the same field.',
                        '左右に同じ項目が指定されています。原文にある別の比較対象を指定してください。'),
    'ungrounded_operand': ('Replace the placeholder or field key with a cited value or a different field.',
                           '比較値が原文に見当たりません。原文の値、または比較先の項目を指定してください。'),
    'conflicting_actions': ('The same conditions led to competing actions. Set the deciding condition for each action.',
                            '同じ条件から異なる対応が提案されました。原文を確認し、各対応に進む条件を分けてください。'),
}
PLACEHOLDER = re.compile(r'@(?:[0-9]+|n|number)|key|field(?:_id)?|value|placeholder', re.I)


def cited_token(value, quotes):
    token = unicodedata.normalize('NFKC', value)
    pattern = re.compile(r'(?<![A-Za-z0-9_@])' + re.escape(token) + r'(?![A-Za-z0-9_])')
    return any(pattern.search(unicodedata.normalize('NFKC', text)) for text in quotes)


def issues(domain, rules=None):
    keys = {field['field_id'] for field in domain['input_fields'] + domain['state_fields']}
    findings = []
    for rule in domain['rules'] if rules is None else rules:
        refs = rule['source_refs']
        codes = {}
        if (rule['priority'] == 0 and rule['action_id'] == domain['default_action_id']
                and rule['statement'].startswith(CONFLICT_PREFIX)):
            codes['conflicting_actions'] = []
        for condition in rule['when']['all'] + rule['when']['any']:
            field = condition['field_id']
            value = condition.get('value')
            if field == condition.get('rhs_field_id'):
                code = 'self_comparison'
            elif (isinstance(value, str) and (value in keys or PLACEHOLDER.fullmatch(value))
                  and not cited_token(value, [ref['quote'] for ref in refs])):
                code = 'ungrounded_operand'
            else:
                continue
            affected = codes.setdefault(code, [])
            if field not in affected:
                affected.append(field)
        for code, fields in codes.items():
            en, ja = MESSAGES[code]
            findings.append({'rule_id':rule['rule_id'], 'code':code, 'field_ids':fields,
                             'message':en, 'message_ja':ja, 'source_refs':refs})
    return findings


def require_review(domain, rules=None):
    found = issues(domain, rules)
    if found:
        first = found[0]
        raise JTError('CONDITION_REVIEW_REQUIRED',
                      f"{first['rule_id']}: {first['message_ja']} / {first['message']}", 422)
