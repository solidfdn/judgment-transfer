"""Voluntary follow-up fields carried by individual, human-approved rules."""
from copy import deepcopy


FIELDS = ('followup_step', 'followup_owner')


def linked(value, references):
    return isinstance(value, str) and bool(value.strip()) and any(
        isinstance(ref.get('quote'), str) and value in ref['quote'] for ref in references)


def retain_quoted(rule):
    # A model may paraphrase or invent an optional item. Drop the item before human
    # review; do not alter the raw model trace or the actual decision conditions.
    for field in FIELDS:
        if field in rule and not linked(rule[field], rule.get('source_refs', [])):
            del rule[field]


def proposed_domain(raw):
    clean = deepcopy(raw)
    for rule in clean.get('rules', []):
        retain_quoted(rule)
    return clean


def coordinates(ref):
    return tuple(ref.get(k) for k in ('source_id', 'version_hash', 'locator', 'quote'))


def from_rules(rules, sources):
    """Use only passages actually verified for these applied rules in this execution."""
    source_index = {coordinates(ref): ref for ref in sources if ref.get('source_id') and ref.get('quote')}
    result = {}
    for field in FIELDS:
        matches = {}
        for rule in rules:
            value = rule.get(field)
            for ref in rule.get('source_refs', []):
                actual = source_index.get(coordinates(ref))
                if actual and linked(value, [actual]):
                    refs = matches.setdefault(value, [])
                    if actual not in refs:
                        refs.append(actual)
        if len(matches) == 1:
            value, refs = next(iter(matches.items()))
            result[field] = {'value': value, 'sources': refs}
        elif len(matches) > 1:
            result[field] = {'conflict': True}
    return result
