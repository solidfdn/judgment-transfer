"""Compact, constrained transport for a single grounded branch on the local CPU."""
import json

from adapters.local_ov import OPERATORS, array, obj


def options(numbers):
    return '(' + '|'.join(str(n) for n in numbers) + ')'


def json_list(item, maximum):
    return r'\[(' + item + '(,' + item + '){0,' + str(maximum - 1) + r'})?\]'


def wire_schema(field_count, action_count, first, last, allowed=()):
    fields = list(range(1, field_count + 1)) or [1]
    actions = [0,*allowed] if allowed else list(range(action_count + 1))
    evidence = list(range(first + 1, last + 1))
    operators = list(range(1, len(OPERATORS) + 1))
    # Preserve quoted text and numeric types. The validated domain determines whether a literal is admissible.
    quoted = r'"([^"\\\x00-\x1f]|\\["\\/bfnrt]|\\u[0-9a-fA-F]{4}){1,96}"'
    number = r'-?(0|[1-9][0-9]{0,14})(\.[0-9]{1,12})?([eE][+-]?[0-9]{1,3})?'
    scalar = '(' + quoted + '|' + number + '|true|false)'
    predicate = r'\[' + options(fields) + ',' + options(operators) + ',' + scalar + r'\]'
    pattern = (r'\{"a":' + options(actions) + ',"c":' + json_list(predicate, 12) + ',"e":' +
               json_list(options(evidence), 3) + r',"m":(0|1)\}')
    condition = {'type':'array','minItems':3,'maxItems':3,'prefixItems':[
        {'enum':fields}, {'enum':operators}, {'type':['string','boolean','number']}], 'items':False}
    shape = obj(a={'enum':actions}, c=array(condition,12), e=array({'enum':evidence},3), m={'enum':[0,1]})
    shape['x-jt-compact-regex'] = pattern
    return shape


def generate_branch(adapter, scope, fields, actions, known):
    from adapters.source_catalog import linked_action_numbers
    selected=linked_action_numbers(scope,scope.left+1,actions)
    shape = wire_schema(len(fields),len(actions),scope.first,scope.last,selected)
    vocabulary = {'fields':[[n,v['key'],v['name'],v['type']] for n,v in enumerate(fields,1)],
                  'actions':[[n,v['name']] for n,v in enumerate(actions,1)]}
    prompt = (f'Read primary passage [{scope.left+1}]. Return its next distinct decision branch. '
              'Use other passages only to qualify that branch. Split OR alternatives into separate answers. '
              'The field and action numbers are ' + json.dumps(vocabulary,ensure_ascii=False,separators=(',',':')) + '. '
              'Already captured branches: ' + json.dumps(known,ensure_ascii=False,separators=(',',':')) + '. '
              'Output {"a":ACT,"c":[[F,OP,V]],"e":[N],"m":0}. '
              'ACT is one action number, F a field number, and OP an operator number: '
              + ', '.join(f'{i}={op}' for i,op in enumerate(OPERATORS,1)) + '. '
              'Use "@N" for a second field, or a quoted literal, number or boolean from the policy. '
              'e is an array of additional evidence numbers. Set m=1 only if another explicit branch remains. '
              'For background or no additional branch return {"a":0,"c":[],"e":[],"m":0}.')
    value, trace = adapter.generate('draft_rules_section',prompt,shape,scope,460)
    if value['a'] == 0:
        if value['c'] or value['e'] or value['m']:
            raise adapter.invalid(trace, 'A no-branch response cannot include conditions, evidence or continuation.')
        return {'r':[], 'more':False},trace
    if not value['c']:
        raise adapter.invalid(trace, 'An action must have a grounded condition.')
    conditions = [{'f':field,'o':OPERATORS[operator - 1],'v':operand} for field,operator,operand in value['c']]
    return {'r':[{'a':value['a'],'c':conditions,'e':value['e']}],'more':bool(value['m'])},trace
