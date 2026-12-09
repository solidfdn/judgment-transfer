"""Read the opt-in, isolated device benchmark. The application repository is never opened here."""
import json
from pathlib import Path
import re

from flask import jsonify

import config
from core.models import JTError

POLICY_HASH = '8f1a28de183aebad5e19d97bcfab8b67366b30c61b9394db1a553fe3491e415b'
COUNTERS = (
    'started_at', 'updated_at', 'completed', 'total', 'elapsed_seconds', 'inferences',
    'rules', 'field_comparison_rules', 'explicit_hold_rules', 'priority_zero_holds',
    'input_issues', 'action_issues', 'stage_count', 'model_ms', 'output_chars',
    'baseline_seconds', 'baseline_stages', 'baseline_rules', 'baseline_field_comparison_rules',
    'baseline_explicit_hold_rules', 'semantic_cases', 'semantic_matched', 'semantic_unmapped',
    'semantic_mismatched', 'reviewed_passages', 'total_passages', 'reused_outputs',
    'new_inferences', 'recovered_parse_outputs', 'case_read_seconds', 'total_elapsed_seconds',
)
OUTCOMES = {
    'draft_save': {'PASS', 'FAIL'},
    'timing': {'FASTER', 'UNCHANGED', 'SLOWER', 'RESUMED'},
    'behavior': {'PASS', 'MISMATCH', 'INCONCLUSIVE'},
}


def read_object(path, limit):
    try:
        with path.open('rb') as stream:
            content = stream.read(limit + 1)
        if len(content) <= limit:
            obj = json.loads(content)
            if isinstance(obj, dict):
                return obj
    except (OSError, UnicodeError, ValueError, RecursionError):
        pass
    return {}


def latest_check(directory):
    value = read_object(directory / 'latest.json', 8192)
    if (value.get('code_hash') != config.CODE_HASH or not isinstance(value.get('run_id'), str)
            or not re.fullmatch(r'[a-f0-9]{32}', value['run_id'])
            or value.get('status') not in ('RUNNING', 'PASS', 'FAIL')
            or value.get('stage') not in ('preflight', 'review', 'draft', 'verify')):
        return None
    result = {key: value[key] for key in ('code_hash', 'run_id', 'status', 'stage')}
    result.update({key: value[key] for key in COUNTERS
                   if type(value.get(key)) is int and 0 <= value[key] <= 2**53})
    for key, allowed in OUTCOMES.items():
        if isinstance(value.get(key), str) and value[key] in allowed:
            result[key] = value[key]
    for key, limit in (('error_code', 64), ('error_stage', 64), ('error_message', 320)):
        if isinstance(value.get(key), str):
            result[key] = value[key][:limit]
    if type(value.get('details_available')) is bool:
        result['details_available'] = value['details_available']
    return result


def register(app, on_device):
    def directory():
        if not on_device:
            raise JTError('NOT_FOUND', 'Device verification is unavailable.', 404)
        return Path.home() / '.local/state/jt-se100-verification'

    @app.get('/api/v1/device-draft-check')
    def device_draft_check():
        return jsonify(check=latest_check(directory()))

    @app.get('/api/v1/device-draft-check/evidence')
    def device_draft_evidence():
        folder = directory()
        check = latest_check(folder)
        if check and check['status'] in ('PASS', 'FAIL') and check.get('details_available'):
            detail = read_object(folder / ('detail-' + check['run_id'] + '.json'), 4 * 1024 * 1024)
            if (detail.get('schema') == 1 and detail.get('synthetic_only') is True
                    and detail.get('policy_hash') == POLICY_HASH and detail.get('code_hash') == config.CODE_HASH
                    and detail.get('run_id') == check['run_id']):
                keys = ('schema', 'run_id', 'code_hash', 'policy_hash', 'synthetic_only',
                        'draft', 'traces', 'cases', 'field_bindings', 'unbound_fields', 'summary', 'error')
                return jsonify(evidence={key: detail[key] for key in keys if key in detail})
        return jsonify(evidence=None)
