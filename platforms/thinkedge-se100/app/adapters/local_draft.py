"""Build an unapproved local draft in independently verifiable inference steps."""
import json
import re
from jsonschema import Draft202012Validator, ValidationError

from core.models import JTError, validate_condition


def groups(evidence, *, characters, passages, first=0, last=None):
    """Keep whole stored passages together and keep global reference numbers stable."""
    size = 0
    last = len(evidence.entries) if last is None else last
    for i in range(first, last):
        sid, locator, text = evidence.entries[i]
        row_size = len(text) + len(evidence.visual.get((sid, locator.removesuffix('#1')), ''))
        if i > first and (size + row_size > characters or i - first >= passages):
            yield first, i
            first, size = i, 0
        size += row_size
    if first < last:
        yield first, last


class Scope:
    def __init__(self, evidence, first, last):
        self.evidence, self.first, self.last = evidence, first, last

    def prompt(self):
        return self.evidence.prompt(self.first, self.last)


class TargetScope(Scope):
    """Keep qualifying context available but put the exact primary passages last."""
    def __init__(self, section, left, right):
        super().__init__(section.evidence, section.first, section.last)
        self.left, self.right = left, right

    def prompt(self):
        context = [self.evidence.prompt(start, stop) for start, stop in
                   ((self.first, self.left), (self.right, self.last)) if start < stop]
        primary = self.evidence.prompt(self.left, self.right)
        if not context:
            return 'Primary passages:\n' + primary
        return 'Qualifying context only:\n' + '\n'.join(context) + '\nPrimary passages:\n' + primary


def recover_sectional_steps(repo, trace_id, plans):
    """Replay the .22 traversal using its recorded inference traces, never its draft ID."""
    if not trace_id:
        return {}
    saved = {}
    with repo.read_snapshot():
        failed = repo.get('traces', trace_id) or {}
        if (failed.get('mode') != 'LOCAL_OV' or failed.get('purpose') != 'draft_domain'
                or failed.get('settings', {}).get('method') != 'sectional'
                or failed.get('output_diagnostics', {}).get('stage') != 'domain_validation'):
            return {}
        traces = iter(failed.get('stage_trace_ids', []))

        def take(purpose):
            key = next(traces)
            trace = repo.get('traces', key)
            if (not trace or trace.get('trace_id') != key or trace.get('mode') != 'LOCAL_OV'
                    or trace.get('purpose') != purpose):
                raise ValueError('Unmatched inference trace')
            return trace.get('result'), trace

        def section(first, last, left, right, retry=False):
            raw, trace = take('draft_rules_section')
            multiple = right - left > 1
            if raw is None:
                stage = trace.get('output_diagnostics', {}).get('stage')
                if trace.get('error') != 'MODEL_UNVERIFIED' or stage not in ('json_parse', 'json_schema') or retry:
                    raise ValueError('Unmatched sectional retry')
                raw = {'split' if multiple else 'retry':True}
            elif multiple and len(raw['r']) == 3:
                raw = {'split':True}
            saved[(first, last, left, right, retry)] = (raw, trace)
            if raw.get('split'):
                middle = (left + right) // 2
                section(first, last, left, middle)
                section(first, last, middle, right)
            if raw.get('retry'):
                section(first, last, left, right, True)

        try:
            for first, last, rows in plans:
                raw, trace = take('draft_catalog')
                if not isinstance(raw, dict):
                    raise ValueError('Missing catalog')
                saved[(first, last)] = (raw, trace)
                for left, right in rows:
                    section(first, last, left, right)
            if next(traces, None) is not None:
                return {}
        except (StopIteration, KeyError, TypeError, ValueError):
            return {}
    return saved


def compile_section(adapter, result, evidence, fields, actions):
    from adapters.local_ov import FIELD_REFERENCE
    field_defs = [{'field_id':field['key'], 'type':field['type']} for field in fields]
    field_map = {field['field_id']:field for field in field_defs}
    action_defs = [{'action_id':str(i), 'label':action['name'],
                    'disposition':'HOLD' if action['route']=='hold' else 'PROPOSE'}
                   for i, action in enumerate(actions, 1)]
    for row in result['r']:
        if not 1 <= row['a'] <= len(actions) or any(not 1 <= item['f'] <= len(fields) for item in row['c']):
            raise JTError('INVALID_INPUT', 'Use only the numbered fields and actions in this section.')
        for item in row['c']:
            value = item['v']
            if isinstance(value, str) and re.fullmatch(r'@[0-9]+', value) and not FIELD_REFERENCE.fullmatch(value):
                # A document can literally use "@01" as a category. Otherwise it is an invalid field number.
                token = re.compile(r'(?<![\w@])' + re.escape(value) + r'(?!\w)')
                if (fields[item['f'] - 1]['type'] != 'string' or
                        not any(token.search(evidence.ref(n)['quote']) for n in [row['p'], *row['e']])):
                    raise JTError('INVALID_INPUT', 'Use a declared field reference such as @1 or quote an exact source value.')
        local = {'action':row['a'], 'evidence':[row['p'], *row['e']],
                 'conditions':[{'field':item['f'], 'op':item['o'], 'value':item['v']} for item in row['c']]}
        try:
            rules = adapter.rules([local], field_defs, action_defs, evidence)
        except IndexError as error:
            raise JTError('INVALID_INPUT', 'A field comparison refers to an undeclared field.') from error
        for rule in rules:
            for condition in rule['when']['all'] + rule['when']['any']:
                validate_condition(condition, field_map)


def normalise_recovered_exists(result):
    def normalise(item):
        value = item['v']
        if item['o'] == 'exists' and isinstance(value, str) and value.strip().casefold() in ('true', 'false'):
            return {**item, 'v':value.strip().casefold() == 'true'}
        return item
    return {'r':[{**row, 'c':[normalise(item) for item in row['c']]} for row in result['r']]}


def condition_schema(fields, literal_tags=()):
    from adapters.local_ov import OPERATORS, REF, obj

    indexed = list(enumerate(fields, 1))
    choices = [obj(f={'enum':[n for n, _ in indexed]} if fields else REF,
                   o={'enum':['exists']}, v={'type':'boolean'})]
    for number, field in indexed:
        kind = field['type']
        operators = [op for op in OPERATORS if op != 'exists'] if kind == 'number' else ['eq', 'ne']
        # Enforce distinct operands in the decoding grammar, including for string comparisons.
        targets = [f'@{n}' for n, other in indexed if other['type'] == kind and n != number]
        literal = {'type':kind}
        if kind == 'string':
            literal = {'type':'string', 'pattern':r'^[^@].*$'}
            targets.extend(literal_tags)
        operand = {'anyOf':[literal, {'enum':targets}]} if targets else literal
        choices.append(obj(f={'enum':[number]}, o={'enum':operators}, v=operand))
    return {'anyOf':choices}


def row_properties(fields, actions, scope, primary=None):
    from adapters.source_catalog import linked_action_numbers
    from adapters.local_ov import FIELD_REFERENCE, REF, array

    # Literal @ tags, such as @0, are allowed only if the source uses them.
    tags = sorted({tag for n in range(scope.first+1, scope.last+1)
                   for tag in re.findall(r'@[A-Za-z0-9_]+', scope.evidence.ref(n)['quote'])
                   if not FIELD_REFERENCE.fullmatch(tag)})
    ids=linked_action_numbers(scope,primary,actions) or list(range(1,len(actions)+1))
    return dict(a={'enum':ids} if ids else REF,
                c=array(condition_schema(fields, tags), 12, 1),
                e=array({'enum':list(range(scope.first + 1, scope.last + 1))}, 3))


def recoverable_output(error):
    trace = getattr(error, 'trace', None) or {}
    stage = (trace.get('output_diagnostics') or {}).get('stage')
    return (error.code == 'MODEL_FAILED' and error.status == 422 and trace.get('trace_id')
            and stage in ('json_parse', 'json_schema', 'rule_validation'))


def batch_rules(adapter, instruction, scope, left, right, fields, actions):
    from adapters.local_ov import array, obj

    # Every target owns one required entry. Empty and deferred passages are explicit.
    # At saturation only its owner needs further inference; accepted neighbors are retained.
    entry_limit = 2
    numbers = range(left + 1, right + 1)
    entries_by_number={n:{'anyOf':[array(obj(**row_properties(fields,actions,scope,n)),entry_limit),{'type':'null'}]} for n in numbers}
    schema = obj(**{str(n):entry for n,entry in entries_by_number.items()})
    instruction += (
        f' Primary evidence range: {left+1} to {right}. '
        'For each primary passage return its number as a JSON object key. Its value is an array of grounded '
        'branches from that passage. Use [] for background or no explicit branch. Use null if the passage needs '
        'individual analysis or has more than two branches. Each branch has a, c, e. The key supplies its '
        'primary citation. Context alone cannot create a branch at a target. Do not repeat a branch under other keys.')
    try:
        result, trace = adapter.generate('draft_rules_section', instruction, schema,
                                         TargetScope(scope, left, right), 460)
    except JTError as error:
        if not recoverable_output(error):
            raise
        trace = error.trace
        diagnostics = trace.get('output_diagnostics', {})
        if diagnostics.get('stage') != 'json_schema':
            return {'r':[], 'individual':list(numbers)}, trace
        # One rejected passage must not invalidate its already generated neighbours.
        # Re-open only a complete, uniquely keyed object, then validate each entry.
        from adapters.local_ov import unique_json_keys
        try:
            result = json.loads(diagnostics.get('raw_preview', ''), object_pairs_hook=unique_json_keys)
        except (TypeError, ValueError):
            return {'r':[], 'individual':list(numbers)}, trace
        if not isinstance(result, dict) or set(result) != set(schema['properties']):
            return {'r':[], 'individual':list(numbers)}, trace
    accepted, individual = [], []
    for n in numbers:
        entry_validator = Draft202012Validator(entries_by_number[n])
        entries = result[str(n)]
        if entries is None or not entry_validator.is_valid(entries):
            individual.append(n)
            continue
        rows = [{**row, 'p':n} for row in entries]
        try:
            compile_section(adapter, {'r':rows}, scope.evidence, fields, actions)
        except JTError:
            individual.append(n)
            continue
        accepted.extend(rows)
        if len(entries) == entry_limit:
            individual.append(n)
    trace['draft_progress'] = {'passages':[n for n in numbers if n not in individual],
                               'total_passages':len(scope.evidence.entries)}
    return {'r':accepted, 'individual':individual}, trace


def rule_chunk(adapter, instruction, scope, left, right, fields, actions, *, retry=False, recovered=None):
    from adapters.local_ov import array, obj

    multiple = right - left > 1
    rule_limit = 3 if multiple else 6
    schema = obj(r=array(obj(p={'enum':list(range(left + 1, right + 1))},
                             **row_properties(fields, actions, scope, right if not multiple else None)), rule_limit))
    if recovered is not None:
        previous, trace = recovered
        if previous.get('split') or previous.get('retry'):
            return previous, trace
        result = normalise_recovered_exists(previous)
        try:
            Draft202012Validator(schema).validate(result)
            compile_section(adapter, result, scope.evidence, fields, actions)
        except (ValidationError, JTError):
            if multiple or not retry:
                return {'split' if multiple else 'retry':True}, trace
        else:
            if multiple or len(result['r']) < rule_limit:
                return result, trace
            if not retry:
                return {'retry':True, 'r':result['r']}, trace
            # Re-evaluate an old saturated retry before using it for a new draft.
    instruction += (f' Primary evidence range: {left+1} to {right}. '
                    'Return {"r":[]} when the primary passage only gives background. '
                    'In each rule p is its primary evidence number.')
    if retry:
        instruction = (
            f'Check the target passage [{left+1}] first. Emit a rule only when it states a decision branch. '
            'A title, scope description, or list of fields alone yields {"r":[]}. '
            'Return a single complete JSON object. Close every string, list and object. '
            'Copy any literal values from the numbered text exactly. '
            'Use strings for text, unquoted numbers for amounts, and unquoted true or false for booleans. '
            'A second field uses "@N" and must have the same type. Use exists with false for an explicit absence. '
            'Never use null in a comparison. ' + instruction
        )
    try:
        result, trace = adapter.generate('draft_rules_section', instruction, schema,
                                         TargetScope(scope, left, right), 460 if retry else 360)
        try:
            compile_section(adapter, result, scope.evidence, fields, actions)
        except JTError as error:
            trace['output_diagnostics'] = {'stage':'rule_validation','exception':type(error).__name__,
                                           'message':error.message[:500]}
            raise adapter.invalid(trace) from error
    except JTError as error:
        if recoverable_output(error) and (multiple or not retry):
            return {'split' if multiple else 'retry':True}, error.trace
        if recoverable_output(error) and retry:
            return {'one_at_a_time': True}, error.trace
        raise
    if multiple and len(result['r']) == rule_limit:
        return {'split':True}, trace
    if not multiple and len(result['r']) == rule_limit:
        if not retry:
            return {'retry':True, 'r':result['r']}, trace
        trace['output_diagnostics'] = {'stage':'rule_validation', 'exception':'JTError',
            'message':'One passage reached the rule limit. Split its independent branches into separate source passages.'}
        raise adapter.invalid(trace, trace['output_diagnostics']['message'])
    trace['draft_progress'] = {'passages':list(range(left + 1, right + 1)),
                               'total_passages':len(scope.evidence.entries)}
    return result, trace


def one_branch(adapter, instruction, scope, left, fields, actions, known, *, packed=False):
    from adapters.local_ov import array, obj

    n = left + 1
    previous = json.dumps(known, ensure_ascii=False, separators=(',', ':'))
    prompt = (f'{instruction} Primary evidence range: {n} to {n}. Return at most ONE additional '
              'complete decision branch for this passage. r is empty when no branch remains. '
              'Use more=true only if another distinct, explicit branch remains after this answer. '
              'Do not repeat a previous branch. Already captured: ' + previous)
    shape = obj(r=array(obj(**row_properties(fields, actions, scope, n)), 1), more={'type':'boolean'})
    target = TargetScope(scope, left, n)
    if packed:
        from adapters.packed_branch import generate_branch
        result, trace = generate_branch(adapter, target, fields, actions, known)
        if not Draft202012Validator(shape).is_valid(result):
            raise adapter.invalid(trace, 'The bounded branch does not match the current rule schema.')
    else:
        try:
            result, trace = adapter.generate('draft_rules_section', prompt, shape, target, 460)
        except JTError as error:
            if recoverable_output(error) and error.trace['output_diagnostics']['stage'] in ('json_parse','json_schema'):
                return {'retry_packed': True}, error.trace
            raise
    rows = [{**row, 'p': n} for row in result['r']]
    compile_section(adapter, {'r':rows}, scope.evidence, fields, actions)
    def signature(row):
        conditions = sorted(json.dumps(c, sort_keys=True, ensure_ascii=False) for c in row['c'])
        return row['a'], tuple(conditions)
    if ((result['more'] and not rows) or
            (rows and signature(rows[0]) in {signature(r) for r in known})):
        raise invalid_catalog('The compact response did not add a distinct branch.', None,
                              'rule_validation', (n, n))
    if not result['more']:
        trace['draft_progress'] = {'passages':[n], 'total_passages':len(scope.evidence.entries)}
    return {'r':rows, 'more':result['more']}, trace


def propose(adapter, evidence, goal, checkpoint, revision, resume_trace_id=None):
    from adapters.local_ov import FIELD_KEY, FIELD_REFERENCE, STRING, array, obj
    from request_language import language

    sections = list(groups(evidence, characters=2800, passages=16))
    if not sections:
        raise JTError('SOURCE_REQUIRED', 'Add readable instructions before generating conditions.', 422)
    plans = []
    for start, stop in sections:
        rows = list(groups(evidence, characters=1800, passages=4, first=start, last=stop))
        plans.append((start, stop, rows))
    total = len(plans) + sum(len(rows) for _, _, rows in plans)
    recovered = recover_sectional_steps(adapter.repo, resume_trace_id, plans)

    heading = '判断条件案' if language() == 'ja' else 'Proposed conditions'
    catalog_schema = obj(t=STRING, f=array(obj(k=FIELD_KEY, t={'enum':['string','number','boolean']}, n=STRING), 16),
                         a=array(obj(n=STRING, h={'type':'boolean'}), 12))
    step = 0
    traces = []
    fields, actions, rules = [], [], []
    field_ids, action_ids, rule_keys = {}, {}, set()

    def run(purpose, instruction, shape, source, limit):
        def generate():
            previous = recovered.get((source.first, source.last))
            if previous and Draft202012Validator(shape).is_valid(previous[0]):
                return previous
            try:
                raw, trace = adapter.generate(purpose, instruction, shape, source, limit)
            except JTError as error:
                if purpose=='draft_catalog' and set(shape['properties'])=={'f'} and recoverable_output(error):
                    trace=error.trace
                    trace['optional_field_audit']='unusable_response'
                    adapter.repo.put('traces',trace['trace_id'],trace)
                    return {'f':[]},trace
                if purpose!='draft_catalog' or set(shape['properties'])!={'t','f','a'} or not recoverable_output(error):
                    raise
                from adapters.reconciliation import recover_catalog
                replacement=recover_catalog(adapter,source,goal or heading)
                if replacement is None:raise
                raw,trace=replacement
            trace['draft_progress'] = {'passages':[], 'total_passages':len(evidence.entries)}
            return raw, trace
        return save_step(generate)

    def save_step(generate):
        nonlocal step
        raw, trace = checkpoint(step, total, generate)
        traces.append(trace['trace_id'])
        step += 1
        return raw

    def section_rules(instruction, scope, left, right, fields, actions, *, legacy=False, known=()):
        nonlocal total
        def generate(retry=False, accepted=()):
            old = recovered.get((scope.first, scope.last, left, right, retry))
            try:
                if right - left > 1 and not legacy:
                    return batch_rules(adapter, instruction, scope, left, right, fields, actions)
                prompt = instruction
                if known or accepted:
                    covered = json.dumps([*known, *accepted], ensure_ascii=False, separators=(',',':'))
                    prompt += (' Already validated branches at this primary passage: ' + covered +
                               '. Return only additional distinct branches. Return {"r":[]} if none remain.')
                return rule_chunk(adapter, prompt, scope, left, right, fields, actions, retry=retry, recovered=old)
            except JTError as error:
                error.passage_range = (left+1, right)
                raise
        raw = save_step(generate)
        if raw.get('split'):
            # This marker belongs to a recovered pre-batch job. Its next saved steps
            # use the original bisection order, including in the right subtree.
            middle = (left + right) // 2
            total += 2
            yield from section_rules(instruction, scope, left, middle, fields, actions, legacy=True)
            yield from section_rules(instruction, scope, middle, right, fields, actions, legacy=True)
            return
        accepted = []
        if raw.get('retry'):
            total += 1
            accepted = raw.get('r', [])
            yield from ((left, right, row) for row in accepted)
            raw = save_step(lambda: generate(retry=True, accepted=accepted))
        if raw.get('one_at_a_time'):
            captured = list(known) + accepted
            packed = False
            for _ in range(6):
                total += 1
                try:
                    page = save_step(lambda: one_branch(adapter, instruction, scope, left,
                                                       fields, actions, captured, packed=packed))
                    if page.get('retry_packed'):
                        packed = True
                        total += 1
                        page = save_step(lambda: one_branch(adapter, instruction, scope, left,
                                                            fields, actions, captured, packed=True))
                except JTError as error:
                    error.passage_range = (left + 1, right)
                    raise
                yield from ((left, right, row) for row in page['r'])
                if not page['more']:
                    return
                captured.extend(page['r'])
            raise invalid_catalog('One passage exceeds the compact branch limit; review its original.',
                                  step - 1, 'rule_validation', (left + 1, right))
        yield from ((left, right, row) for row in raw['r'])
        individual = raw.get('individual', [])
        total += len(individual)
        for number in individual:
            known_rows = [row for row in raw['r'] if row['p'] == number]
            yield from section_rules(instruction, scope, number - 1, number, fields, actions, known=known_rows)

    for first, last, rows in plans:
        catalog = run(
            'draft_catalog',
            f'Goal: {goal or "infer it from the work instructions"}. '
            'Return concise JSON. t is the workflow title. '
            'In f, k is a concise ASCII field key, t its type, n a short label. '
            'List every distinct case fact needed by a decision. When two records are compared, declare each role '
            'as a separate field even if the expected values are equal. Use separate fields for each endpoint of '
            'a range, each amount with a different purpose, and any explicit status that qualifies a value. '
            'List reusable fields, not names, dates, amounts or IDs from example records. '
            'Keep explicit ASCII keys from the source. Amounts and counts are numbers. Dates are strings. '
            'Do not turn a comparison into an input flag. '
            'In a, n is the short next action; h is true only for waiting for more information or approval. '
            'List explicitly supported actions only. Do not list a generic default hold. '
            'Use empty arrays if no fields or actions are identifiable. Compact one-line JSON.',
            catalog_schema, Scope(evidence, first, last), 520 if last-first > 6 else 360)
        from adapters.source_catalog import review_catalog
        passages=[(n+1,evidence.entries[n][2]) for n in range(first,last)]
        lacked_completion = not any(not action['h'] for action in catalog['a'])
        catalog, declared = review_catalog(catalog,passages)
        needs_fact_audit = lacked_completion and any(not action['h'] for action in declared)
        if len(plans)==1 and not revision and not recovered and not getattr(checkpoint,'retained_rule_traversal',False):
            from adapters.reconciliation import plan_from_catalog, review_plan
            scope=Scope(evidence,first,last)
            plan=plan_from_catalog(scope,catalog,passages)
            if plan is not None:
                total += 1
                from adapters.reconciliation import explicit_binding
                initial=save_step(lambda: review_plan(adapter,scope,plan))
                reviewed=list(initial['correct'])
                selected=list(initial['selected'])
                for i, agreed in enumerate(reviewed):
                    if not agreed:
                        total += 1
                        checked=save_step(lambda: review_plan(adapter,scope,plan,i))
                        reviewed[i],selected[i]=checked['correct'][0],checked['selected'][0]
                evidence_checks=[explicit_binding(scope,plan,i) for i in range(len(reviewed))]
                # One ambiguous citation must not erase other verified source rules.
                # Require both native interpretation and a separate source proof for
                # every disagreement. All proposals still require human approval.
                if any(reviewed) and all(a or b for a,b in zip(reviewed,evidence_checks)):
                    total += 1
                    def confirmed():
                        bindings=[{'action':name,'directive':n,'model_selected':selected[i],
                                   'basis':'native_and_source' if reviewed[i] else 'literal_source'}
                                  for i,(name,n) in enumerate(plan.anchors)]
                        trace=adapter.starter_trace('draft_rules_section',{'method':'source_comparisons',
                                    'source_passages':list(range(first+1,last+1)),'bindings':bindings})
                        trace['settings']['method']='source_comparisons'
                        trace['settings']['native_agreements']=sum(reviewed)
                        trace['settings']['literal_resolutions']=len(reviewed)-sum(reviewed)
                        trace['draft_progress']={'passages':list(range(first+1,last+1)),
                                                 'total_passages':len(evidence.entries)}
                        adapter.repo.put('traces',trace['trace_id'],trace)
                        return {'compiled':True},trace
                    save_step(confirmed)
                    return {'title':catalog['t'],'fields':plan.fields,'actions':plan.actions,'rules':plan.rules,
                            'grounding_method':'source_comparisons'},traces
        if needs_fact_audit:
            # A proved omission triggers a second, source-cited check of the case facts.
            recovered = {key:value for key,value in recovered.items() if len(key)==2}
            total += 1
            current = {f['k']:f for f in catalog['f']}
            schema = obj(f=array(obj(k=FIELD_KEY,t={'enum':['string','number','boolean']},n=STRING,
                                     p={'enum':list(range(first+1,last+1))},q=STRING),10))
            prompt = ('Audit observable input facts used by this procedure. The existing key/label list is '
                + json.dumps([[f['k'],f['n']] for f in current.values()],ensure_ascii=False,separators=(',',':'))
                + '. Add only missing case facts used in a decision. Include the status that qualifies a value and '
                  'which party supplied a value when a separate source states it. Keep separate roles of each physical '
                  'or financial quantity. Never add the result of this workflow as an input. Each entry has k=short ASCII '
                  'key, t=data type, n=short label, p=source number, q=an exact short quotation containing the fact. '
                  'Do not repeat a field or create a new field for a synonym. Use an empty f if nothing is missing.')
            extra = run('draft_catalog',prompt,schema,Scope(evidence,first,last),420)
            for field in extra['f']:
                if field['k'] not in current and field['q'].strip() and field['q'] in evidence.entries[field['p']-1][2]:
                    current[field['k']]={k:field[k] for k in ('k','t','n')}
            catalog={**catalog,'f':list(current.values())}
        if not fields and catalog['t'].strip():
            heading = catalog['t'].strip()
        section_fields, section_actions = [], []
        section_keys = set()
        for field in catalog['f']:
            key = field['k']
            if key == 'jt_case_state' or key in section_keys:
                raise invalid_catalog('Field keys must be unique and may not use the reserved state key.', step-1,
                                      passage_range=(first+1, last))
            section_keys.add(key)
            proposed = {'key':key, 'name':field['n'], 'type':field['t']}
            found = field_ids.get(key)
            if found is not None and fields[found-1]['type'] != proposed['type']:
                raise invalid_catalog('The same field has different types in different source sections.', step-1,
                                      passage_range=(first+1, last))
            if found is None:
                fields.append(proposed)
                field_ids[key] = len(fields)
            section_fields.append(proposed)
        for action in catalog['a']:
            name = action['n'].strip()
            proposed = {'name':name, 'route':'hold' if action['h'] else 'proceed'}
            if not name or (name in action_ids and actions[action_ids[name]-1]['route'] != proposed['route']):
                raise invalid_catalog('An action has conflicting meanings in the source sections.', step-1,
                                      passage_range=(first+1, last))
            if name not in action_ids:
                actions.append(proposed)
                action_ids[name] = len(actions)
            section_actions.append(proposed)

        vocabulary = json.dumps({
            'fields':[[n,f['key'],f['name'],f['type']] for n, f in enumerate(section_fields, 1)],
            'actions':[[n,a['name'],a['route']] for n, a in enumerate(section_actions, 1)]},
            ensure_ascii=False, separators=(',',':'))
        guidance = (
            f'Goal: {goal or heading}. Fields [number,key,label,type], actions [number,label,route]: {vocabulary}. '
            'a=action number, c=AND conditions (OR uses separate branches), e=other numbered evidence for '
            'qualifiers or exceptions. f=left field number, o=operator, v=literal copied from the policy or an '
            'actual different field number prefixed with @, e.g. "@2". Never copy the key, a placeholder, '
            'or the left field as its own operand. Presence does not establish equality or authorization. '
            'Use only explicit branches in the primary passages. Include all qualifiers for their action. '
            'Use policy thresholds/categories, never facts from individual example cases. '
            'exists uses true for presence or false for absence. If the policy explicitly assigns missing information to a particular recipient, include that missing-value branch. Compact JSON.')
        if revision and revision.get('input_review_issues'):
            guidance += ' Address these reported input issues: ' + json.dumps(revision['input_review_issues'],ensure_ascii=False)[:1200]
        if declared:
            guidance += ' The following action labels are quoted from the corresponding source. For any explicit handoff, select its specific action, not a generic waiting status: ' + json.dumps([[v['passage'],v['n']] for v in declared],ensure_ascii=False) + '.'
        scope = Scope(evidence, first, last)
        for left, right in rows:
            for start, stop, row in section_rules(guidance, scope, left, right, section_fields, section_actions,
                                                  legacy=bool(recovered)):
                citations = list(dict.fromkeys([row['p'], *row['e']]))
                passage_range = (start+1, stop)
                if not start < citations[0] <= stop or not all(first < n <= last for n in citations):
                    raise invalid_catalog('A condition points outside its source section.', step-1, 'rule_merge', passage_range)
                if not 1 <= row['a'] <= len(section_actions):
                    raise invalid_catalog('A condition refers to an undeclared action.', step-1, 'rule_merge', passage_range)
                action_id = action_ids[section_actions[row['a']-1]['name']]
                conditions = []
                for item in row['c']:
                    field_id = field_number(item['f'], section_fields, field_ids, step-1, passage_range)
                    value = item['v']
                    reference = FIELD_REFERENCE.fullmatch(value) if isinstance(value, str) else None
                    if reference:
                        value = '@' + str(field_number(int(reference[1]), section_fields, field_ids, step-1, passage_range))
                    conditions.append({'field':field_id, 'op':item['o'], 'value':value})
                signature = tuple(sorted(json.dumps(c,sort_keys=True,ensure_ascii=False) for c in conditions))
                key = (action_id, signature, tuple(citations))
                if key not in rule_keys:
                    rules.append({'action':action_id, 'conditions':conditions, 'evidence':citations})
                    rule_keys.add(key)
    if not rules:
        raise invalid_catalog('No evidence-backed decision rules could be prepared from the saved sources.', 0, 'rule_coverage')
    return {'title':heading, 'fields':fields, 'actions':actions, 'rules':rules}, traces


def reconcile_section_rules(rules, actions, hold_action_id, japanese):
    """Hold identical compiled conditions with competing proposed outcomes for review."""
    def predicate_key(condition):
        normalized = dict(condition)
        left, right = condition['field_id'], condition.get('rhs_field_id')
        if right and left > right:
            normalized.update(field_id=right, rhs_field_id=left,
                              operator={'eq':'eq', 'ne':'ne', 'lt':'gt', 'lte':'gte',
                                        'gt':'lt', 'gte':'lte'}[condition['operator']])
        value = normalized.get('value')
        if type(value) is float and value.is_integer():
            normalized['value'] = int(value)
        return json.dumps(normalized, ensure_ascii=False, sort_keys=True)

    groups = {}
    for rule in rules:
        signature = tuple(frozenset(predicate_key(c) for c in rule['when'][mode]) for mode in ('all', 'any'))
        groups.setdefault(signature, []).append(rule)
    labels = {action['action_id']:action['label'] for action in actions}
    holds, replaced = [], set()
    for group in groups.values():
        alternatives = list(dict.fromkeys(rule['action_id'] for rule in group))
        if len(alternatives) < 2:
            continue
        names = [labels[alternative] for alternative in alternatives]
        if japanese:
            statement = '同じ条件に複数の対応案があります（' + '／'.join(names) + '）。根拠の原文を確認し、適用する対応が決まるまで保留します。'
        else:
            statement = 'The draft proposes different actions for the same conditions (' + ' / '.join(names) + '). Hold and review the cited passages to determine which action applies.'
        references = {}
        for rule in group:
            replaced.add(rule['rule_id'])
            for ref in rule['source_refs']:
                references.setdefault((ref['source_id'], ref['version_hash'], ref['locator'], ref['quote']), ref)
        holds.append({**group[0], 'action_id':hold_action_id, 'priority':0, 'statement':statement,
                      'source_refs':list(references.values())})
    return holds + [rule for rule in rules if rule['rule_id'] not in replaced]


def field_number(index, fields, global_ids, checkpoint, passage_range):
    if not 1 <= index <= len(fields):
        raise invalid_catalog('A condition refers to an undeclared field.', checkpoint, 'rule_merge', passage_range)
    return global_ids[fields[index-1]['key']]


def invalid_catalog(message, checkpoint, stage='catalog_validation', passage_range=None):
    error = JTError('MODEL_DRAFT_RULE_INVALID', message, 422, True)
    error.checkpoint_index = checkpoint
    error.stage = stage
    error.passage_range = passage_range
    return error
