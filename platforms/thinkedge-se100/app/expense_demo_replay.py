"""Recheck a revised fictional attachment against the demo's reference rules."""
from functools import lru_cache
import json
from pathlib import Path

from core.models import digest, permitted, validate_case, validate_domain

FIXTURE = Path(__file__).parent / 'fixtures' / 'expense_review_usd139'
SOURCE_HASH = '8f1a28de183aebad5e19d97bcfab8b67366b30c61b9394db1a553fe3491e415b'
HUMAN_HASH = '007a095c5ede5d7031504f792dc299b855a2af39781f6da459776ff3472d7400'
PUBLISHED_DRAFT_TRACE_ID = 'trace_52eacc5eecd444069f584491418499c9'
EXHIBIT = Path(__file__).parent / 'web' / 'demo' / 'evidence.js'


@lru_cache(maxsize=1)
def archived_expense():
    """Use the published exhibit bundled with JT, including its original run IDs."""
    assignment = EXHIBIT.read_text(encoding='utf-8')
    prefix = 'window.JT_DEMO_EVIDENCE = '
    if not assignment.startswith(prefix):
        raise ValueError('The bundled expense exhibit could not be read.')
    record, _ = json.JSONDecoder().raw_decode(assignment[len(prefix):])
    if (record.get('source_hash'), record.get('human_hash')) != (SOURCE_HASH, HUMAN_HASH):
        raise ValueError('The bundled expense exhibit points to unexpected source versions.')
    for field, version in (('source', SOURCE_HASH), ('human_text', HUMAN_HASH)):
        if digest(record[field].encode()) != version:
            raise ValueError('The bundled expense exhibit failed its source check.')
    return {**record, 'archive_origin': 'GOOGLE_CLOUD'}


@lru_cache(maxsize=1)
def booking_only():
    from expense_demo import EXPENSE_RECORD_FIELDS

    revised = json.loads((FIXTURE / 'booking_only.json').read_text())
    case, document = revised['case'], revised['document']
    outcomes = {}
    domain_hashes = {}
    for stage, filename in (('before', 'domain_v0.json'), ('after', 'rules_v1_reference.json')):
        domain = validate_domain(json.loads((FIXTURE / filename).read_text()))
        validate_case(case, domain)
        action, rules, _ = permitted(domain, {**case['facts'], **case['initial_state']})
        if domain['source_hashes'].get('expense_sop') != SOURCE_HASH or action != 'hold_case' or rules:
            raise ValueError('The booking-only claim must wait for a receipt under both reference rule versions.')
        outcomes[stage] = action
        domain_hashes[stage] = digest(domain)
    return {
        'id': case['case_id'], 'split': 'dev', 'title': 'No receipt attached',
        'facts': {key: case['facts'][field] for key, field in EXPENSE_RECORD_FIELDS.items()},
        **outcomes, 'rule_ids': [], 'decision_origin': 'REFERENCE_RULE_REPLAY',
        'replay': {'kind': 'BOOKING_CONFIRMATION_ONLY', 'document': document,
                   'case_hash': digest(case), 'domain_hashes': domain_hashes},
    }


def revised_record(record):
    """Return the exhibit view; the saved runs and their evidence stay intact."""
    if (record.get('scenario_id'), record.get('source_hash'), record.get('human_hash')) != (
        'PERSONAL_RECEIPT_139', SOURCE_HASH, HUMAN_HASH
    ):
        return record
    case = booking_only()
    cards = [case if item['id'] == case['id'] else item for item in record['cases']]
    return {**record, 'cases': cards}


def published_draft(repo, record):
    """Read only the model's rule statements for the already published expense example."""
    if (record.get('scenario_id') != 'PERSONAL_RECEIPT_139' or
            record.get('kind') != 'RECORDED_LIVE_EXECUTION' or
            record.get('source_hash') != SOURCE_HASH or record.get('human_hash') != HUMAN_HASH or
            record.get('guidance_trace_id') != PUBLISHED_DRAFT_TRACE_ID):
        return None
    trace = repo.get('traces', PUBLISHED_DRAFT_TRACE_ID) or {}
    payload = trace.get('payload') or {}
    question = payload.get('question') or {}
    attempts = trace.get('attempts') or []
    if (trace.get('trace_id') != record['guidance_trace_id'] or trace.get('mode') != 'LIVE' or
            trace.get('purpose') != 'draft_rules' or trace.get('error') or
            not attempts or attempts[-1].get('status') != 'OK' or
            question.get('question_id') != record.get('question_id') or
            question.get('text') != record.get('question') or
            payload.get('human_text') != record.get('human_text') or
            digest((payload.get('human_text') or '').encode()) != HUMAN_HASH or
            set((trace.get('source_hashes') or {}).values()) != {HUMAN_HASH} or
            (payload.get('domain') or {}).get('source_hashes') != {'expense_sop': SOURCE_HASH}):
        return None
    rules = (trace.get('result') or {}).get('rules')
    if not isinstance(rules, list) or not rules or any(
            not isinstance(rule, dict) or not isinstance(rule.get('statement'), str) or
            not rule['statement'].strip() for rule in rules):
        return None
    return {'trace_id': trace['trace_id'], 'statements': [rule['statement'] for rule in rules]}
