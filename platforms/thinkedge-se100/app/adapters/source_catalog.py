"""Retain outputs and handoffs explicitly declared in source text when building the local vocabulary."""
import re


NAMED_STATE = re.compile(r'\b([A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+)\b\s+(?:means|denotes|indicates)\s+([^.!?;\n]+)',re.ASCII)
FINISHED = re.compile(r'\b(?:is|was|has been|are)\s+(?:now\s+)?(?:complete|completed|ready|finished|closed)\b',re.I)
ROUTED_HOLD = re.compile(r"\b(hold\s+(?:and\s+(?:request|ask for|obtain)\s+|for\s+)[^;.,!?\n]+?)(?=\s+(?:on the|when|unless|before|after|while|if|because|although)\b|[.;,!?]|$)",re.I)
ASK_BEFORE = re.compile(r'\b(ask\s+[^.;,!?:\n]{2,75}?)\s+before\b',re.I)
PAIR = re.compile(r'\b(?:either|both|each)\b[^.;\n]{0,32}\b(?:dates?|endpoints?|ends?)\b|\bstart\s+(?:and|or)\s+end\b',re.I)
DATE_KEY = re.compile(r'^([a-z][a-z0-9_]*)_dates$')


def explicit_actions(passages):
    results = {}
    for n,text in passages:
        for match in NAMED_STATE.finditer(text):
            meaning=match[2]
            if FINISHED.search(meaning) and not re.search(r'\b(?:not|never|unless)\b',meaning,re.I):
                results.setdefault(match[1].casefold(), {'n':match[1],'h':False,'passage':n})
        for pattern in (ROUTED_HOLD, ASK_BEFORE):
            for match in pattern.finditer(text):
                label=' '.join(match[1].split())
                if len(label)<=100:
                    results.setdefault(label.casefold(),{'n':label,'h':True,'passage':n})
    return list(results.values())


def review_catalog(catalog,passages):
    declared=explicit_actions(passages)
    if not declared:
        return catalog,[]
    actions=[dict(a) for a in catalog['a']];positions={a['n'].strip().casefold():i for i,a in enumerate(actions)}
    additions=[]
    for candidate in declared:
        key=candidate['n'].casefold();action={'n':candidate['n'],'h':candidate['h']}
        if key in positions:
            if actions[positions[key]]['h'] != candidate['h']:
                actions[positions[key]]=action;additions.append(candidate)
        else:
            positions[key]=len(actions);actions.append(action);additions.append(candidate)
    fields=[dict(f) for f in catalog['f']]
    if additions and any(PAIR.search(text) for _,text in passages):
        by_key={f['k'] for f in fields};rebuilt=[]
        for field in fields:
            match=DATE_KEY.fullmatch(field['k']) if field['t']=='string' else None
            if not match or len(match[1])>33:
                rebuilt.append(field);continue
            for suffix in ('start','end'):
                key=match[1]+'_'+suffix
                if key not in by_key:
                    by_key.add(key)
                    label=key.replace('_',' ')
                    rebuilt.append({'k':key,'t':'string','n':label[0].upper()+label[1:]})
        fields=rebuilt
    # If a policy distinguishes a named payer, an unqualified payment amount would
    # also admit the total or a different party's share from a case document.
    payer_marks = {(m[1].lower(), m[2]) for _,line in passages for m in re.finditer(
        r'\b([a-zA-Z]+)-paid amount marked ([A-Z][A-Z0-9_]+)\b', line)}
    if len(payer_marks)==1 and additions:
        payer,mark = payer_marks.pop()
        amount_key=payer+'_paid_amount'
        for f in fields:
            if f['k'] in ('paid_amount','payment_amount') and f['t']=='number' and not any(x['k']==amount_key for x in fields):
                f.update(k=amount_key,n=payer.capitalize()+' paid amount')
        status_key=payer+'_payment_status'
        if any(f['k']==amount_key for f in fields) and not any(f['k']==status_key for f in fields):
            fields.append({'k':status_key,'t':'string','n':payer.capitalize()+' payment status'})
    return {**catalog,'f':fields,'a':actions},additions

MARK_COMPLETE = re.compile(r'\b(?:mark|declare|record)\s+(?:(?:the|this|an?)\s+)?([a-z][a-z -]{1,65}?)\s+(?:as\s+)?(complete|completed|finished|closed)\b',re.I)
SUBJECT_COMPLETE = re.compile(r'\b(?:this|the|an?)\s+([a-z][a-z -]{1,65}?)\s+(?:is|was|has been)\s+(complete|completed|finished|closed)\b',re.I)

def linked_action_numbers(scope,primary,actions):
    if primary is None:
        return []
    source=scope.evidence;line=source.entries[primary-1][2]
    if re.search(r'\b(?:otherwise|either action|or else)\b',line,re.I):return []
    labels={v['n'].casefold() for v in explicit_actions([(primary,line)])}
    mark=MARK_COMPLETE.search(line)
    if mark:
        subject=' '.join(mark[1].lower().split())
        for _,_,text in source.entries[scope.first:scope.last]:
            for definition in NAMED_STATE.finditer(text):
                meaning=SUBJECT_COMPLETE.search(definition[2])
                if meaning and ' '.join(meaning[1].lower().split())==subject and not re.search(r'\b(?:not|never|unless)\b',definition[2],re.I):
                    labels.add(definition[1].casefold())
    for action in actions:
        code=action['name']
        if re.fullmatch(r'[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+',code) and re.search(r'\b'+re.escape(code.replace('_',' '))+r'\b',line,re.I):
            labels.add(code.casefold())
    nums=[i for i,a in enumerate(actions,1) if a['name'].casefold() in labels]
    return nums if len(nums)==1 else []


def document_vocabulary(passages, title):
    """Read field names only from explicit roles, ranges, quantities, and status declarations."""
    fields = {}
    actions = {}
    def add(words, kind):
        key = re.sub(r'[^a-z0-9]+','_',words.casefold()).strip('_')
        if re.fullmatch(r'[a-z][a-z0-9_]{0,39}',key):
            fields.setdefault(key,{'k':key,'n':words.capitalize(),'t':kind})
    texts=[line for _,line in passages]
    for line in texts:
        for m in re.finditer(r'\bthe (?:[\w-]+ ){0,2}([\w-]+) must match the ([\w-]+)\.',line,re.I):
            qualifier = ' name' if re.search(r'\bname[- ]mismatch|\bname match',line,re.I) else ''
            add(m[1]+qualifier,'string');add(m[2]+qualifier,'string')
        for m in re.finditer(r'\buse the (approved|expected|authorized|scheduled) ([a-z -]+?) dates recorded',line,re.I):
            if PAIR.search(line):
                for prefix in (m[2],m[1]+' '+m[2]):
                    for boundary in ('start','end'):
                        add(prefix+' '+boundary,'string')
        for m in re.finditer(r'\b(?:a|an) ([a-z-]+) addressed to\b',line,re.I):
            add(m[1]+' address','string')
        for m in re.finditer(r'\b([a-z]+)-paid amount marked ([A-Z][A-Z0-9_]+)\b',line):
            add(m[1]+' paid amount','number')
            if any(re.search(r'\bpayment status\b',text,re.I) for text in texts):
                add(m[1]+' payment status','string')
        for m in re.finditer(r'\bcompare the ([a-z]+) with that amount\b',line,re.I):
            add(m[1]+' amount','number')
        for m in re.finditer(r'\b([A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+)\b',line):
            value=m[1]
            wording=value.replace('_',' ')
            if any(re.search(r'\bis '+re.escape(wording)+r'[.;]',text,re.I) for text in texts):
                actions[value]={'n':value,'h':True}
    for item in explicit_actions(passages):
        actions[item['n']]={'n':item['n'],'h':item['h']}
    return {'t':title,'f':list(fields.values()),'a':list(actions.values())}
