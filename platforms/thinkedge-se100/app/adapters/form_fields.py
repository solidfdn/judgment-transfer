"""Read unambiguous labelled facts from original forms using their actual value and location."""
import re
import unicodedata


ROW = re.compile(r'\s*([^:：\n]{1,72})\s*[:：]\s*(.*?)\s*$')
ABSENT = re.compile(r'^(?:not (?:stated|provided|recorded|available)|missing|unknown|n/?a|未記載|不明|記載なし|なし)?$', re.I)
UNIT = re.compile(r'\s*\(([A-Z]{3})\)\s*$')
PAYMENT = re.compile(r'([a-z]+) (?:(?:credit |debit )?card |cash |bank )?(?:payment|paid amount)( status)?$')
PREVIOUS = re.compile(r'\b(?:previous|former|superseded|example|estimated|forecast|void|cancelled)\b|以前|仮定|取消', re.I)


def form_key(name):
    name = unicodedata.normalize('NFKC', name).strip().lower()
    return ' '.join(re.sub(r'[_-]+', ' ', name).split())


def key_variants(name):
    key = form_key(name)
    yield key
    if key.endswith(' name'):
        yield key.removesuffix(' name')
    if key.endswith(' amount'):
        yield re.sub(r'\bclaimed\b', 'claim', key)
    if key in ('bill to', 'billed to', 'receipt address', 'receipt addressee', 'invoice addressee',
               'invoice address', 'document addressee', 'addressed to'):
        yield 'document addressee'
    payment = PAYMENT.fullmatch(key)
    if payment and payment[1] not in ('companywide', 'total'):
        yield payment[1] + (' payment status' if payment[2] else ' paid amount')


def read_form(evidence, fields):
    from adapters.case_units import UNIT as known_units,unit_for
    from adapters.local_ov import case_label_value
    from adapters.narrative_fields import unresolved_field

    if any(s.get('human') or s['mime'] not in ('text/plain', 'application/pdf')
           for s in evidence.resolver.sources.values()):
        return None
    aliases = {}
    for field in fields:
        for name in (field['field_id'], field['label']):
            for alias in key_variants(name):
                aliases.setdefault(alias,set()).add(field['field_id'])
    choices = {f['field_id']:{} for f in fields}
    units = {key:set() for key in choices}
    definitions = {f['field_id']:f for f in fields}
    hits = set()
    labels = 0
    # Mixed narrative and structured forms still use the existing reader, including
    # its checks for revised, hypothetical, conflicting and contextual statements.
    for number, (_, _, line) in enumerate(evidence.entries, 1):
        if PREVIOUS.search(line):
            return None
        row = ROW.fullmatch(line)
        if not row:
            # Page titles, company headings and ordinary footers carry no field values.
            if ':' in line or '：' in line or (len(line.split()) > 6 and
                    any(re.search(r'(?<!\w)' + re.escape(key) + r'(?!\w)', form_key(line))
                        for key in aliases if len(key) >= 4)):
                return None
            continue
        labels += 1
        unit = UNIT.search(row[1])
        label = row[1][:unit.start()] if unit else row[1]
        ids = {key for alias in key_variants(label) for key in aliases.get(alias, ())}
        if len(ids) != 1:
            continue
        key = next(iter(ids))
        field = definitions[key]
        if unit:
            if field['type'] != 'number':
                continue
            units[key].add(unit[1])
        value = None if ABSENT.fullmatch(row[2]) else case_label_value(row[2],field['type'])
        hits.add(key)
        choices[key].setdefault(value,number)
    if labels < 3 or len(hits) < 2:
        return None
    direct = {}
    for key in hits:
        values = choices[key]
        obs = unresolved_field(definitions[key])
        refs = [evidence.ref(n) for n in values.values()][:4]
        if len(values) == 1 and len(units[key]) <= 1 and next(iter(values)) is not None and (
                not units[key] or not unit_for(definitions[key]) or
                known_units.get(next(iter(units[key])).lower())==unit_for(definitions[key])):
            obs.update(value=next(iter(values)),status='OBSERVED',source_refs=refs)
        else:
            obs['source_refs'] = refs
        direct[key] = obs
    return direct


def compatible_form_row(field, quote):
    """A different labelled cell cannot establish the value of a named form role."""
    row=ROW.fullmatch(quote.strip())
    if not row:
        return True
    raw=UNIT.sub('',row[1])
    label=form_key(raw)
    # Notes and descriptions are original narrative; they have their usual
    # independent quotation checks. Numeric and identity cells are field-specific.
    if re.search(r'\b(?:note|description|comment|explanation)\b|備考|説明',label,re.I):
        return True
    field_keys={v for n in (field['field_id'],field['label']) for v in key_variants(n)}
    source_keys=set(key_variants(raw))
    return bool(field_keys & source_keys)


AWAITED_DOCUMENT = re.compile(
    r'\b(?:we (?:issue|send|provide)|(?:will|can) (?:only )?(?:issue|send|provide))\s+(?:the|an?)\s+'
    r'[^.;:]{1,48}?\s+(?:only )?(?:after|once|when)\s+|'
    r'\b(?:will be (?:issued|provided|sent)|has not (?:yet )?been (?:issued|provided|attached))\b',
    re.I)


def pending_form(evidence,fields,form):
    """Use quoted form cells and leave unanswered fields open on a pending document."""
    if not form or len(form)<3 or not any(AWAITED_DOCUMENT.search(text) for _,_,text in evidence.entries):
        return False
    unbound=[f for f in fields if f['field_id'] not in form]
    if not unbound:return False
    # A row with a different label can still have a narrative statement in its
    # value. Preserve the normal reader whenever one could supply a missing fact.
    aliases={alias for f in fields for name in (f['field_id'],f['label']) for alias in key_variants(name)}
    for _,_,line in evidence.entries:
        row=ROW.fullmatch(line)
        if row and set(key_variants(UNIT.sub('',row[1]))) & aliases:
            continue
        text=row[2] if row else line
        if AWAITED_DOCUMENT.search(text):
            # Do not discard another assertion before/after the prospective sentence.
            text=' '.join(s for s in re.split(r'(?<=[.!?])\s+',text) if not AWAITED_DOCUMENT.search(s))
        if not text or (not row and '|' in text):continue
        words=set(re.findall(r'[a-z]+',text.casefold()))
        for field in unbound:
            terms=set(form_key(field['field_id']).split())
            if len(words&terms)>=min(2,len(terms)):
                return False
        if re.search(r'\b(?:actually|already|personally|paid by|paid with|was paid|have paid)\b',text,re.I):
            return False
    return True
