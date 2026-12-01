"""Validate the optional model handoff separately from the proposed decision rule."""
from copy import deepcopy
import re

from jsonschema import Draft202012Validator
from core.models import CONTRACT
from recorded_followup import FIELDS, linked


def mentions(label, text):
    if re.search(r'[a-z0-9]', label, re.I):
        return bool(re.search(r'(?<!\w)'+re.escape(label)+r'(?!\w)', text, re.I))
    return label in text


def teaching_projection(raw, human_text, domain):
    """Keep only literal, non-negated handoffs explicitly scoped to this action.

    A single-action sentence or the immediately following sentence may supply the
    literal. Ambiguity leaves the field for the human reviewer to enter explicitly.
    Other model fields are copied verbatim and must pass the normal full validator.
    """
    copy = deepcopy(raw)
    omitted = []
    if not isinstance(copy,dict) or not isinstance(copy.get('rules'),list):
        return copy, omitted
    labels = {a['action_id']: a['label'] for a in domain.get('actions', []) if a.get('label')}
    properties = CONTRACT['$defs']['Rule']['properties']
    paragraphs = human_text.splitlines()
    for i, rule in enumerate(copy['rules']):
        if not isinstance(rule,dict):
            continue
        for key in FIELDS:
            if key not in rule:
                continue
            value=rule[key]; constraint=next(Draft202012Validator(properties[key]).iter_errors(value),None)
            if constraint:
                reason = constraint.validator
            elif not linked(value, [{'quote':human_text}]):
                reason = 'not_in_source'
            elif not applies_to_action(value,rule.get('action_id'),labels,paragraphs):
                reason = 'unverified_scope'
            else:
                continue
            # Invalid rule IDs (and every other mandatory field) are handled
            # by full schema validation; no provider prose or value enters this audit.
            omitted.append({'rule_index':i,'rule_id':rule.get('rule_id'), 'field':key,'reason':reason})
            del rule[key]
    return copy, omitted


NEGATED = re.compile(r'ではな|で(?:は)?なく|ない|ません|禁止|行わず|せず|除く|\b(?:not|never|instead|except|without|mustn.t|don.t|doesn.t|won.t)\b',re.I)
TRANSITION = re.compile(r'^(?:一方|ただし|それ以外|別の場合|otherwise\b|however\b|if\b|unless\b|except\b|instead\b)',re.I)


def applies_to_action(value, action_id, labels, paragraphs):
    if not isinstance(action_id,str) or action_id not in labels:
        return False
    for paragraph in paragraphs:
        previous=set()
        for sentence in re.split(r'(?<=[。！？.!?])\s*',paragraph):
            if not sentence: continue
            actions={aid for aid,label in labels.items() if mentions(label,sentence)}
            if value in sentence and not NEGATED.search(sentence):
                if actions=={action_id} or (not actions and previous=={action_id} and not TRANSITION.match(sentence.strip())):
                    return True
            # An explicit instruction NOT to take an action cannot anchor the
            # next sentence's handoff. A conditional may negate an input fact.
            previous={aid for aid in actions if not re.search(
                r"(?:\b(?:do not|don.t|never|must not)\s+(?:(?:choose|select|use|mark|return|take)\s+)?[「『\"]?"+
                re.escape(labels[aid])+r"|[「『]?"+re.escape(labels[aid])+r"[」』]?(?:とはしない|にはしない|にしない|を選ばない|ではない))",
                sentence, re.I)}
    return False
