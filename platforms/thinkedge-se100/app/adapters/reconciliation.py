"""Compile explicitly worded, source-cited comparisons for documentary prechecks.

The compiler consumes the uploaded policy and the model's field vocabulary. It
never reads case documents, domain reference files, or an existing workflow.
Unrecognized or additional conditions stay on the general drafting path.
"""
import re
from dataclasses import dataclass

from adapters.source_catalog import linked_action_numbers


def single(items):
    items = list(items)
    return items[0] if len(items) == 1 else None


@dataclass
class Plan:
    fields: list
    actions: list
    rules: list
    anchors: list


def form_comparisons(scope, catalog):
    """Recognize independent field-pair checks with explicit outcomes.

    For example, staff can write "If counted stock differs from recorded stock,
    hold for the inventory lead." Both sides must be declared separately by the
    local model. Any unsupported operative sentence takes the general path.
    """
    pattern = re.compile(r'^(?:if|when) (?:the )?(.+?) (is greater than|exceeds|is below|is less than|'
                         r'differs from|does not match|matches|equals|is equal to) (?:the )?([^,]+), '
                         r'(?:then )?(.+?)[.!]?$',re.I)
    operators = {'is greater than':'gt','exceeds':'gt','is below':'lt','is less than':'lt',
                 'differs from':'ne','does not match':'ne','matches':'eq','equals':'eq','is equal to':'eq'}
    fields = catalog['f']
    def bind(phrase):
        norm = phrase.strip().casefold()
        return single(i for i,f in enumerate(fields,1) if norm in (f['k'].replace('_',' ').lower(),f['n'].casefold()))
    actions=[{'name':a['n'],'route':'hold' if a['h'] else 'proceed'} for a in catalog['a']]
    rules=[]
    for n in range(scope.first+1,scope.last+1):
        text=scope.evidence.entries[n-1][2].strip()
        match=pattern.fullmatch(text)
        if not match:
            if (n==scope.first+1 and re.fullmatch(r'[\w -]{2,75} (?:procedure|instructions|policy)\.?',text,re.I)):
                continue
            return None
        left, right = bind(match[1]), bind(match[3])
        op=operators[match[2].lower()]
        if (not left or not right or left==right or fields[left-1]['t']!=fields[right-1]['t']
                or op in ('gt','lt') and fields[left-1]['t']!='number'):
            return None
        literal=match[4].rstrip('.!').casefold()
        action=single(i for i,a in enumerate(actions,1) if a['name'].replace('_',' ').casefold()==literal)
        if action is None:
            return None
        rules.append({'action':action,'conditions':[{'field':left,'op':op,'value':'@'+str(right)}],'evidence':[n]})
    if not rules or len({r['action'] for r in rules})!=len(rules) or len(rules)>10:
        return None
    return Plan([{'key':f['k'],'name':f['n'],'type':f['t']} for f in fields],actions,rules,
                [(actions[r['action']-1]['name'],r['evidence'][0]) for r in rules])


def document_plan(scope, catalog):
    straightforward = form_comparisons(scope,catalog)
    if straightforward is not None:
        return straightforward

    lines = {n + 1: entry[2] for n, entry in enumerate(scope.evidence.entries)
             if scope.first <= n < scope.last}
    def locate(pattern):
        expression = re.compile(pattern, re.I)
        found = single((n, m) for n, text in lines.items() if (m := expression.search(text)))
        return found or (None, None)
    # Each expression recognizes a relationship. Values, actors, outcomes and
    # document roles are bound from the supplied material.
    names, pair = locate(r'\bthe (?:[\w-]+ ){0,2}([\w-]+) must match the ([\w-]+)\.')
    dates, interval = locate(r'\buse the (approved|authorized|scheduled|expected) (.+?) dates recorded [^.]*\.\s*If either [^.;]*? date differs,')
    basis, payment = locate(r'\bfor (?:a|an) ([a-z][a-z -]+?) addressed to ([^,;.!?]+), use the (?:explicitly stated )?([a-z]+)-paid amount marked (\w+)\.')
    amount, difference = locate(r'\bfor an accepted ([a-z][a-z -]+?) with an identified ([a-z]+) payment marked (\w+), a known amount mismatch is ([^.;]+)\.')
    complete, conjunction = locate(r'\bmark (?:the|this) [^.]+? complete only when ([^.;]+)\.')
    recipient, ambiguity = locate(r'\bacceptance conditions for (?:a|an) ([a-z -]+?) addressed to the ([a-z-]+) rather than ([^.]+?) are not recorded\b')
    missing, absent = locate(r'\bif a required value, [^.;]+? is missing, (?:hold|wait)\b')
    if not all((pair,interval,payment,difference,conjunction,ambiguity,absent)):
        return None
    artifact, party, payer, mark = payment.groups()
    if not (artifact.casefold() == difference[1].casefold() == ambiguity[1].casefold()
            and payer.casefold() == difference[2].casefold() == ambiguity[2].casefold()
            and party.casefold() == ambiguity[3].casefold() and mark == difference[3]):
        return None
    facts = catalog['f']
    def fact(words, kind):
        return single(f for f in facts if f['t'] == kind and
                      set(words.split()) <= set(f['k'].lower().split('_')))
    def key(key, kind):
        return single(f for f in facts if f['k'] == key and f['t'] == kind)
    left = fact(pair[1].lower(), 'string')
    right = fact(pair[2].lower(), 'string')
    stem = interval[2].strip().lower().replace(' ', '_')
    authorized = interval[1].lower() + '_' + stem
    endpoints = [(key(stem+'_'+s,'string'),key(authorized+'_'+s,'string')) for s in ('start','end')]
    paid = key(payer.lower()+'_paid_amount','number')
    status = key(payer.lower()+'_payment_status','string')
    addressee = fact(artifact.lower()+' address','string') or fact(artifact.lower()+' addressee','string')
    claimed = single(f for f in facts if f['t'] == 'number' and f['k'].endswith('_amount') and
                     re.search(r'\bcompare the '+re.escape(f['k'][:-7].replace('_',' '))+r' with that amount\b',lines[basis],re.I))
    if not all((left,right,paid,status,addressee,claimed,*[f for ab in endpoints for f in ab])):
        return None
    # The completion sentence must consist entirely of these recognized conjuncts.
    # An extra check, alternative, or a change of polarity requires general inference.
    entity_names = [re.escape(pair[1]),re.escape(pair[2])]
    names_clause = '(?:' + entity_names[0]+' and '+entity_names[1]+'|'+entity_names[1]+' and '+entity_names[0]+') match'
    range_clause = 'both '+re.escape(interval[2])+' dates match the '+re.escape(interval[1])+' dates'
    value_clause = r'(?:the )?'+re.escape(claimed['k'][:-7])+r'(?:ed)? amount equals the (?:stated )?'+re.escape(payer)+r'-paid amount marked '+re.escape(mark)
    complete_clauses = [x.strip() for x in re.split(r',\s*(?:and\s+)?',conjunction[1])]
    constraints = (names_clause,range_clause,'the '+re.escape(artifact)+' is accepted',value_clause)
    if len(complete_clauses)!=len(constraints) or not all(
            sum(bool(re.fullmatch(test,c,re.I)) for c in complete_clauses)==1 for test in constraints):
        return None
    # Preserve other instructions, including amendments: never silently collapse
    # an additional operative passage into a supported comparison.
    definition, defined = locate(r'\b[A-Z][A-Z_]+ means (?:only )?that (?:this|the) [^.]+ is complete\.')
    manager_note, exception = locate(r'\bexceptions to the [^.;]* remain (?:an?|the) [^.;]+ decision\.')
    if not (definition and exception): return None
    covered={names,dates,basis,amount,complete,recipient,missing,definition,manager_note}
    for n,line in lines.items():
        if n in covered: continue
        if ('|' in line and not re.search(r'\b(if|unless|except|must|only when)\b',line,re.I)
                or re.match(r'(?:fictional\b|scope\s*:|currency\s*:)',line,re.I)
                   and not re.search(r'\b(if|unless|except when|must|only when|provided that)\b',line,re.I)
                or re.fullmatch(r'Only update the isolated [^.]+\. Never [^.]+\.',line,re.I)):
            continue
        return None
    # A new sentence on a recognized line can introduce an exception. Receive
    # only the documented forms; the general adapter handles revised wording.
    permitted_counts={names:2,dates:2,basis:2,amount:1,complete:1,recipient:2,missing:2,definition:2,manager_note:2}
    if any(len([s for s in re.split(r'(?<=[.!?])\s+',lines[n].strip()) if s])!=v for n,v in permitted_counts.items()):
        return None
    if (not re.search(r'\bknown\b[^.;]*?mismatch is '+re.escape(difference[4])+r'\.',lines[names],re.I)
            or not re.search(r'\bdo not (?:subtract|infer|derive|calculate)\b',lines[missing],re.I)
            or not re.search(r'\bask\b.+\bbefore treating\b',lines[recipient],re.I)):
        return None
    # Positive identity of the addressed actor is needed; a third-party addressee
    # does not establish that the document was addressed to the submitting party.
    if not re.search(r'\b(?:claimant|requester|applicant|submitter)\b',pair[2],re.I):
        return None
    section_actions=[{'name':a['n'],'route':'hold' if a['h'] else 'proceed'} for a in catalog['a']]
    def number(n):
        return single(linked_action_numbers(scope,n,section_actions))
    routes={n:number(n) for n in (dates,names,amount,complete,recipient,missing)}
    if not all(routes.values()) or routes[names]!=routes[amount]: return None
    if section_actions[routes[complete]-1]['route']!='proceed' or any(
            section_actions[routes[n]-1]['route']!='hold' for n in (dates,recipient,missing)): return None
    participants=[left,right,*[f for ab in endpoints for f in ab],claimed,paid,addressee,status]
    if len({f['k'] for f in participants})!=len(participants):return None
    indices={f['k']:i for i,f in enumerate(participants,1)}
    def predicate(f,op,operand):
        return {'field':indices[f['k']],'op':op,'value':'@'+str(indices[operand['k']]) if isinstance(operand,dict) else operand}
    def row(primary,conditions,*refs):
        return {'action':routes[primary],'conditions':conditions,'evidence':list(dict.fromkeys((primary,*refs)))}
    accepted = [predicate(addressee,'eq',party),predicate(status,'eq',mark)]
    rules=[row(missing,[predicate(f,'exists',False)],complete,basis) for f in participants]
    rules += [row(dates,[predicate(a,'ne',b)],manager_note) for a,b in endpoints]
    rules += [row(names,[predicate(left,'ne',right)]),
              row(amount,[*accepted,predicate(claimed,'ne',paid)],basis),
              row(recipient,[predicate(addressee,'eq',right)],basis),
              row(complete,[predicate(left,'eq',right),*(predicate(a,'eq',b) for a,b in endpoints),
                            *accepted,predicate(claimed,'eq',paid)],basis,definition)]
    currency = single(m[1] for line in lines.values() if (m:=re.match(r'Currency:\s*([A-Z]{3})\.',line)))
    fields=[{'key':f['k'],'name':f['n'] + (' ('+currency+')' if currency and f['t']=='number' else ''),'type':f['t']} for f in participants]
    # A separate native selection must find the actual policy for each named route,
    # independently of case outcomes. Ambiguous and unsupported answers go back
    # to the sectional model, never directly to a positive decision.
    anchors=[(section_actions[routes[n]-1]['name'],n) for n in (complete,dates,recipient,missing)]
    return Plan(fields,section_actions,rules,anchors)


def plan_from_catalog(scope,catalog,passages):
    from adapters.source_catalog import document_vocabulary
    plan=document_plan(scope,catalog)
    if plan is not None or not any(f['t']=='number' for f in catalog['f']):
        return plan
    # The model can call the same input by different keys in two cold runs.
    observed={word for f in catalog['f'] for word in f['k'].lower().split('_')}
    terms=document_vocabulary(passages,catalog['t'])
    shared={word for f in terms['f'] for word in f['k'].split('_')} & observed
    if len(shared-{'amount','status','date','start','end','name'})>=2:
        return document_plan(scope,terms)
    return None


def review_plan(adapter,scope,plan,only=None):
    from adapters.local_ov import obj
    import json
    rows = list(enumerate(plan.anchors,1))
    if only is not None:
        rows = [rows[only]]
    # A definition names an outcome but supplies no conditional branch. All
    # material directive passages are choices for every action, including the
    # corrective branches. Zero remains an explicit unsupported response.
    primary_numbers = sorted({r['evidence'][0] for r in plan.rules})
    choices = [0,*primary_numbers]
    ids = '(' + '|'.join(map(str,choices)) + ')'
    keys = ['a'+str(i) for i,_ in rows]
    shape = obj(**{key:{'enum':choices} for key in keys})
    shape['x-jt-compact-regex'] = r'\{' + ','.join('"'+k+'":'+ids for k in keys) + r'\}'
    instruction = ('For each action, select the primary passage that tells the operator WHEN to take it. '
        'Return one number per action. Eligible directive passages are ' + ', '.join(map(str,primary_numbers)) +
        '. Choose 0 for an unsupported action. The question concerns an actual condition, not the definition '
        'of a status. The status for a completed precheck requires the clause with its conditions for completion. '
        'Actions: ' + json.dumps({k:name for k,(_,(name,_)) in zip(keys,rows)},ensure_ascii=False) + '.')
    if only is not None:
        instruction += ' Review these alternatives independently: ' + ' '.join(
            '['+str(n)+'] '+scope.evidence.entries[n-1][2] for n in primary_numbers)
    response,trace = adapter.generate('draft_rules_section',instruction,shape,scope,96)
    correct = [response[k]==n for k,(_,(name,n)) in zip(keys,rows)]
    trace['draft_progress']={'passages':[],'total_passages':len(scope.evidence.entries)}
    trace['source_comparison']={'selected':response,'matched':correct}
    adapter.repo.put('traces',trace['trace_id'],trace)
    return {'correct':correct,'selected':[response[k] for k in keys]},trace


def explicit_binding(scope,plan,index):
    """Check the actual directive and state declaration when a second reading differs.

    A model suggestion cannot override an unambiguous literal instruction.
    This proof applies only to an unapproved plan from the recognized grammar.
    """
    from adapters.source_catalog import explicit_actions
    name,n=plan.anchors[index]
    line=scope.evidence.entries[n-1][2].strip()
    action=single(i for i,a in enumerate(plan.actions,1) if a['name']==name)
    branches=[r for r in plan.rules if r['action']==action and r['evidence'][0]==n and r['conditions']]
    if not branches or re.search(r'\b(?:never|do not|shall not|must not)\s+(?:hold|ask|mark|release|return)\b',line,re.I):
        return False
    direct={a['n'].casefold() for a in explicit_actions([(n,line)])}
    conditional=re.search(r'\b(?:if|when|before|unless)\b',line,re.I)
    if conditional and name.casefold() in direct:
        return True
    if conditional and re.search(r',\s*(?:then\s+)?'+re.escape(name.replace('_',' '))+r'[.!]?$',line,re.I):
        return True
    linked=linked_action_numbers(scope,n,plan.actions)
    if not (linked==[action] and re.search(r'\bonly when\b',line,re.I)):
        return False
    return any(any(a['n'].casefold()==name.casefold() and not a['h']
                   for a in explicit_actions([(pos,scope.evidence.entries[pos-1][2])]))
               for rule in branches for pos in rule['evidence'] if pos!=n)


def recover_catalog(adapter,scope,goal):
    """On a failed large catalog, ask the device for the two actual operands from the original."""
    from adapters.local_ov import obj
    from adapters.source_catalog import document_vocabulary
    import json
    passages=[(i+1,scope.evidence.entries[i][2]) for i in range(scope.first,scope.last)]
    catalog=document_vocabulary(passages,goal)
    plan=document_plan(scope,catalog)
    if not plan:return None
    equalities=[(r,c) for r in plan.rules for c in r['conditions']
                if c['op']=='eq' and isinstance(c['value'],str) and c['value'].startswith('@')
                and plan.fields[c['field']-1]['type']=='number']
    if not equalities:return None
    rule,condition=equalities[-1]
    ids=list(range(0,len(plan.fields)+1));digits='('+ '|'.join(map(str,ids)) +')'
    shape=obj(left={'enum':ids},right={'enum':ids})
    shape['x-jt-compact-regex']=r'\{"left":'+digits+',"right":'+digits+r'\}'
    prompt=('Read the cited material independently. For the amount equality in passage ['+str(rule['evidence'][0])+'], '
            'select its two different input fields. Zero means insufficient evidence. Fields: '+
            json.dumps([[n,f['key']] for n,f in enumerate(plan.fields,1)])+'.')
    answer,trace=adapter.generate('draft_catalog',prompt,shape,scope,55)
    if {answer['left'],answer['right']}!={condition['field'],int(condition['value'][1:])}:return None
    trace['settings']['catalog_recovery']='source_operand_selection'
    adapter.repo.put('traces',trace['trace_id'],trace)
    return catalog,trace
