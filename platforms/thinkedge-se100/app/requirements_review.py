"""Source-grounded requirements review; no business-specific execution logic."""
from copy import deepcopy
import re
from jsonschema import Draft202012Validator
from core.models import CONTRACT, JTError, check
from adapters.source_locations import LOCATION_SCHEMA, LOCATION_INSTRUCTION, SourceLocations
from review_grounding import (POLICY, SOURCE_MARKER, collect_records, competing_passages, grounds_check,
                              grounds_observation, mark_conflict, review_summary, scalar_fields, statement_id)
from service import now, required
from request_language import localized

ASPECTS = ('purpose_scope', 'required_information', 'steps_operations',
           'decision_conditions', 'exceptions_human_review', 'completion')

def expanded(name):
    def walk(value):
        if isinstance(value, dict):
            if '$ref' in value: return walk(CONTRACT['$defs'][value['$ref'].split('/')[-1]])
            return {k: walk(v) for k, v in value.items()}
        if isinstance(value, list): return [walk(v) for v in value]
        return value
    return walk(CONTRACT['$defs'][name])

def obj(properties):
    return {'type': 'object', 'properties': properties, 'required': list(properties), 'additionalProperties': False}

def words(maximum): return {'type': 'string', 'minLength': 1, 'maxLength': maximum}
REFS = {'type': 'array', 'maxItems': 8, 'items': LOCATION_SCHEMA}
OBSERVATION_SELECTION = expanded('Observation')
OBSERVATION_SELECTION['properties']['source_refs'] = REFS
REVIEW_SCHEMA = obj({
    'observations': {'type': 'array', 'maxItems': 60, 'items': OBSERVATION_SELECTION},
    'summary': words(400),
    'checks': {'type': 'array', 'minItems': 6, 'maxItems': 6, 'items': obj({
        'aspect': {'type': 'string', 'enum': list(ASPECTS)},
        'status': {'type': 'string', 'enum': ['documented', 'needs_clarification', 'not_provided']},
        'finding': words(500), 'source_refs': REFS})},
    'questions': {'type': 'array', 'maxItems': 5, 'items': obj({
        'question': words(250), 'why_needed': words(350),
        'aspect': {'type': 'string', 'enum': list(ASPECTS)}, 'source_refs': REFS})}
})

# The provider selects a topic, a status and source locations. Statement wording and
# summary are generated from stored source bytes after schema validation.
REVIEW_SELECTION_SCHEMA = deepcopy(REVIEW_SCHEMA)
for shape, field in ((REVIEW_SELECTION_SCHEMA, 'summary'),
                     (REVIEW_SELECTION_SCHEMA['properties']['checks']['items'], 'finding')):
    del shape['properties'][field]
    shape['required'].remove(field)

# Free-form instructions have no technical field identifier. Only an explicit record
# key can describe a scalar; its value is read from the cited source by the application.
REVIEW_OBSERVATION = obj({'status':OBSERVATION_SELECTION['properties']['status'], 'source_refs':REFS})
REVIEW_OBSERVATION['properties']['source_field'] = {'type':'string','maxLength':64}
REVIEW_SELECTION_SCHEMA['properties']['observations']['items'] = REVIEW_OBSERVATION
REVIEW_SELECTION_SCHEMA['required'].remove('observations')
OBSERVATION_VALIDATOR = Draft202012Validator(REVIEW_OBSERVATION)
ID = re.compile(r'[A-Za-z0-9][A-Za-z0-9_-]{0,63}')


def prepare_review_observations(raw):
    """Validate the optional observations independently of the six mandatory checks."""
    if not isinstance(raw, dict):
        return raw, {}
    items = raw.get('observations', [])
    if not isinstance(items, list):
        return {**raw, 'observations':[]}, {'unreadable_observations':1}
    valid, omitted, unbound = [], max(0, len(items)-60), 0
    for item in items[:60]:
        if not isinstance(item, dict):
            omitted += 1
            continue
        selected = {k:item[k] for k in ('status','source_refs') if k in item}
        label = item.get('source_field')
        if isinstance(label, str) and ID.fullmatch(label):
            selected['source_field'] = label
        if (label is not None and 'source_field' not in selected) or 'field_id' in item or 'value' in item:
            unbound += 1
        if (not OBSERVATION_VALIDATOR.is_valid(selected) or
                (selected['status'] != 'UNRESOLVED' and not selected['source_refs'])):
            omitted += 1
        else:
            valid.append(selected)
    notes = {k:v for k,v in [('omitted',omitted),('unbound',unbound)] if v}
    return {**raw, 'observations':valid}, notes


def source_observation(item, refs, sequence, records):
    # Only convert the model's source_field selection to a stored technical identifier
    # when the original key/value can be read at the selected location. Otherwise the
    # saved reference supplies text, with its own unique application-generated ID.
    label = item.get('source_field')
    value = None
    if label and ID.fullmatch(label):
        for ref in refs:
            for field, literal in scalar_fields(ref['quote']):
                if field == label:
                    if item['status'] == 'OBSERVED':
                        value = literal
                    return {'field_id':label, 'value':value,'status':item['status'],'source_refs':refs}
    return {'field_id':statement_id(records,sequence), 'value':value, 'status':item['status'],'source_refs':refs}


def normalized_review(raw):
    if Draft202012Validator(REVIEW_SELECTION_SCHEMA).is_valid(raw):
        return {**raw, 'observations':raw.get('observations', []), 'summary':'', 'checks':[{**item, 'finding':SOURCE_MARKER} for item in raw['checks']]}
    # Clients with retained provider responses or test adapters can supply the
    # previous explicit-claim schema. A supplied claim must still be supported.
    if Draft202012Validator(REVIEW_SCHEMA).is_valid(raw):
        return raw
    raise JTError('INVALID_INPUT', 'The requirements review did not match the response contract.')


def copy_text(en, ja):
    from request_language import language
    return ja if language() == 'ja' else en


def verified_review(result, resolver):
    """A finding with an invalid reference supplies no material for a decision."""
    verified = {**result, 'observations': [], 'checks': [], 'questions': []}
    issues = []
    quote_bytes = 0
    records = collect_records(resolver, result['observations'])
    conflicts = competing_passages(resolver, result['checks'])
    for section in ('observations', 'checks', 'questions'):
        for i, item in enumerate(result[section]):
            refs = []
            selected = None
            path = f'{section}[{i}]'
            try:
                for j, selected in enumerate(item['source_refs']):
                    ref = resolver.resolve(selected)
                    if ref not in refs:
                        refs.append(ref)
                selected = None
                current = {**item, 'source_refs': refs}
                if section == 'observations':
                    if 'field_id' not in current:
                        current = source_observation(item, refs, i + 1, records)
                    check('Observation', current)
                    current = grounds_observation(current, records, i + 1)
                if section == 'checks':
                    if item['status'] == 'documented' and not refs:
                        raise JTError('INVALID_EVIDENCE', 'A documented finding needs source evidence.')
                    current = mark_conflict(grounds_check(current, resolver), conflicts)
                item_bytes = sum(len(ref['quote'].encode('utf-8')) for ref in current['source_refs'])
                if quote_bytes + item_bytes > 96_000:
                    raise JTError('INVALID_EVIDENCE', 'Choose a shorter source passage.')
            except JTError as failure:
                if failure.code not in ('INVALID_INPUT', 'INVALID_EVIDENCE'):
                    raise
                from requirements_feedback import citation_hint
                hint = citation_hint(f'{path}.source_refs[{j}]' if selected else path, selected or {}, resolver.sources)
                issues.append({**hint, 'section': section, **({'aspect': item['aspect']} if 'aspect' in item else {})})
                if section == 'checks':
                    verified[section].append({'aspect': item['aspect'], 'status': 'needs_clarification',
                        'finding': copy_text('Confirm where the original material establishes this point.',
                            'この点を判断できる箇所を原文で確認してください。'), 'source_refs': []})
            else:
                verified[section].append(current)
                quote_bytes += item_bytes
    verified['summary'] = review_summary(verified['checks'])
    if issues:
        # A generated summary can repeat an omitted finding. Use a factual status instead.
        verified['summary'] = copy_text(
            'Some points need checking against the original materials. You can prepare test conditions with the saved materials.',
            '原文の確認が必要な項目があります。保存した資料から検証用の判断条件案を作れます。')
    return verified, issues


def review_requirements(service, body, ctx):
    wid = required(body, 'workspace_id'); ws = service.workspace(wid, ctx)
    if ws['frozen']: raise JTError('FROZEN', 'This evaluation is frozen.', 409)
    sources = service.sources(ws)
    if not sources: raise JTError('SOURCE_REQUIRED', 'Add a file or explanation first.')
    goal = str(body.get('goal') or ws['goal'])[:2000]
    hashes = {s['source_id']: s['version_hash'] for s in sources}
    payload = {'instruction': localized(
        'Review the supplied materials for the stated job, in any business domain. '
        'Separate source observations from inference. Review exactly the six listed aspects once each. '
        'Identify what the material actually establishes and what remains missing or contradictory. '
        'Documented findings require exact source references. Missing information is not evidence of a negative fact. '
        + LOCATION_INSTRUCTION + ' Ask at most five specific questions: identify the situation, what the owner must clarify, and why it changes the work. '
        'Prioritize the questions that prevent a correct decision. Avoid generic checklists, invented company policies, '
        'invented integrations, approvals or claims of automation readiness. If the job cannot yet be represented as a '
        'bounded practice workflow, still provide a useful requirements review. These are review findings, not numerical scores. '
        'Use OBSERVED for explicit content only, INFERRED for interpretation and UNRESOLVED with null for unavailable/conflicting facts. '
        'Keep at most 60 observations. Use at most 8 source references per check or question. '
        'Character limits: each question 250, each why_needed 350. '
        'Never use hidden cases, expected answers or reference rules.', default='en'), 'goal': goal, 'aspects': list(ASPECTS), 'source_reference_mode': 'locations'}
    payload['review_observations'] = 'source_selections'
    payload['instruction'] += (
        ' Each check consists only of aspect, status and source_refs. Select the PRIMARY complete passage as the '
        'FIRST source reference. JT displays that passage verbatim. Do not generate a finding or a summary. '
        'Set documented when the source explicitly identifies the applicable condition or action, including a '
        'requirement to WAIT for human approval. A defined hold or handoff IS a documented process. Whether '
        'one particular transaction has already met a condition is a separate question from whether the '
        'procedure states it. Other uncovered situations can be raised separately in questions. '
        'For completion select a passage giving the conditions to close or hand over the work. For exceptions '
        'select a passage stating when work must stop, who reviews it, or where to hand it over. '
        'Choose only a passage that establishes the aspect. Cite qualifying passages after the primary one. '
        'Read the other sources for conflicts; when the documents disagree, use needs_clarification with BOTH references '
        'and ask a neutral question presenting the choices. Use not_provided only for missing material. '
        'For images/video, identify the exact location for human confirmation. '
        'Do not repeat observations that the six findings already cover. For additional procedure statements, '
        'select status and the original source location only; JT inserts the original wording. Omit source_field '
        'for all narrative procedures. Only for an original explicit key/value record, optionally set '
        'source_field to that exact technical key. JT reads its value. Do not generate field IDs or values. '
        'Never use a question to assert a policy or assume a decision; ask for the applicable condition.'
    )
    from requirements_feedback import apply_feedback, context, record_failure
    source_map = {item['source_id']: item for item in sources}
    if body.get('retry_review') is True:
        apply_feedback(payload, ws, goal, hashes)
    if not hasattr(service.adapter, 'invoke'): raise JTError('LIVE_REQUIRED', 'Requirements review needs LIVE mode. No synthetic review was substituted.', 409)
    result, trace = service.adapter.invoke('extract', payload, REVIEW_SELECTION_SCHEMA, sources, ctx['owner'], ctx['admin'])
    path = 'response_contract'
    try:
        result = normalized_review(result)
        path = 'checks'
        if {x['aspect'] for x in result['checks']} != set(ASPECTS):
            raise JTError('INVALID_INPUT', 'Each review perspective must appear exactly once.')
    except JTError as error:
        hint = {'reason':'invalid_review_structure','response_path':path}
        record_failure(service, ws, goal, source_map, trace, hint)
        failure = JTError('MODEL_REVIEW_INVALID','The generated review did not meet the required review format.',422,True)
        failure.trace = trace
        failure.validation = {'stage':'requirements_validation','path':path,'reason':hint['reason']}
        raise failure from error
    checked, issues = verified_review(result, SourceLocations(sources, service.blobs))
    review = {**checked, 'source_hashes': hashes, 'goal': goal, 'trace_id': trace['trace_id'],
              'created_at': now(), 'citation_resolutions': [], 'evidence_policy': POLICY}
    attempts = trace.get('attempts') or [{}]
    notes = trace.get('observation_projection') or attempts[-1].get('observation_projection', {})
    if notes:
        review['observation_projection'] = notes
        if notes.get('omitted') or notes.get('unreadable_observations'):
            review['summary'] += copy_text(' Additional AI observations that could not be verified were omitted.',
                ' 資料と照合できない補足情報は整理結果に含めていません。')
    if issues:
        review['review_status'] = 'partial'
        review['reference_issues'] = issues
    wk = ('workspaces', wid)
    source_keys = [('sources', wid + '-' + sid) for sid in hashes]
    def commit(values):
        current = values[wk]
        if current['frozen']: raise JTError('FROZEN', 'This evaluation is frozen.', 409)
        if current['version'] != ws['version'] or current['goal'] != ws['goal'] or current['source_ids'] != ws['source_ids']:
            raise JTError('STALE', 'The work changed during review. Review the current materials.', 409)
        if any(not values[k] or values[k]['version_hash'] != hashes[k[1][len(wid)+1:]] for k in source_keys):
            raise JTError('STALE', 'A source changed during review.', 409)
        previous = current.get('requirements_review') or {}
        if previous != (ws.get('requirements_review') or {}):
            raise JTError('STALE', 'Another review was saved. Reopen the current review.', 409)
        if issues and previous.get('evidence_policy') == POLICY and previous['source_hashes'] == hashes and previous['goal'] == goal and previous.get('review_status') != 'partial':
            return {**previous, 'retained_previous': True}
        if current['version'] >= 0 and current['goal'] != goal: current['status'] = 'STALE'
        current['goal'] = goal
        current.pop('model_review_retry',None)
        current['requirements_review'] = review
        if issues:
            current['model_review_retry'] = {'context': context(current,goal,hashes), 'feedback': issues[0],
                                             'trace_id': trace['trace_id']}
        current['extraction'] = {'observations': review['observations'], 'source_hashes': hashes, 'trace_id': trace['trace_id']}
        current['shared_trace_ids'].append(trace['trace_id'])
        return review
    return getattr(service, 'commit_review', service.repo.atomic)([wk] + source_keys, commit)
