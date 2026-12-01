"""Resolve only case names recorded in the selected, owner-authorized pair of runs."""
import re
import unicodedata
from pathlib import PurePosixPath
from core.models import digest


def text(value):
    return isinstance(value, str) and bool(value.strip())


def upload_identity(service, workspace_id, case, case_hash):
    """A human confirmation binds file metadata to the exact immutable case used by both receipts."""
    cid = case['case_id']
    evidence = service.repo.get('case_evidence',workspace_id+'-'+cid) or {}
    if (evidence.get('workspace_id')!=workspace_id or evidence.get('case_id')!=cid or
        evidence.get('status')!='CONFIRMED' or evidence.get('case_hash')!=case_hash or
        evidence.get('reviewed_case')!=case or not text(evidence.get('case_draft_id')) or not text(evidence.get('record_id'))):
        return None
    draft = service.repo.get('case_drafts',evidence['case_draft_id']) or {}
    if (draft.get('status')!='CONFIRMED' or any(draft.get(k)!=evidence.get(k) for k in
            ('workspace_id','case_id','case_draft_id','trace_id','source_ids','source_hashes','split','domain_hash'))):
        return None
    record=service.repo.get('history',evidence['record_id']) or {}
    if (record.get('kind')!='case_confirmation' or record.get('workspace_id')!=workspace_id or
        record.get('record_id')!=evidence['record_id'] or record.get('snapshot',{}).get('case')!=case or
        record['snapshot'].get('trace_id')!=draft.get('trace_id') or
        record.get('record_hash')!=digest({k:v for k,v in record.items() if k!='record_hash'}) or
        record.get('source_hashes')!=evidence.get('source_hashes') or len(draft.get('source_ids',[]))!=1):
        return None
    sid=draft['source_ids'][0]
    sources=record.get('source_metadata',[])
    if len(sources)!=1:
        return None
    src=sources[0]
    if (src.get('workspace_id')!=workspace_id or src.get('case_id')!=cid or src.get('split')!=case['split'] or
        src.get('source_id')!=sid or src.get('version_hash')!=draft['source_hashes'].get(sid) or
        not text(src.get('name'))):
        return None
    return {'filename':src['name'],'source_id':sid,'version_hash':src['version_hash'],
            'record_id':record['record_id'],'draft_id':draft['case_draft_id'],'case_hash':case_hash}


def names(case, identity):
    title=case.get('title')
    stem=''
    labels=[title] if text(title) else []
    if identity:
        filename=identity['filename']
        stem=PurePosixPath(filename).stem
        labels.extend((filename,stem))
    return list(dict.fromkeys(labels)),stem


def norm(value):
    return unicodedata.normalize('NFKC',value).casefold()


def alias_scope(cards, question, selection=None):
    """The longest literal at a span wins; duplicate names require explicit selection."""
    lookup={}
    active=False
    query=norm(question)
    for c in cards:
        for token in c.get('aliases',[]):
            if text(token):
                lookup.setdefault(norm(token),set()).add(c['case_id'])
        if c.get('aliases'):
            active=True
    if not active:
        return None,None
    matches=[]
    for key,case_ids in lookup.items():
        before=r'(?<![a-z0-9_-])' if key[0].isascii() and key[0].isalnum() else ''
        after=r'(?![a-z0-9_-])' if key[-1].isascii() and key[-1].isalnum() else r'(?=$|[\s\W]|と|や|の|が|を|で|に|へ|は|も|から|について)'
        extension_guard = r'(?!\.[a-z0-9]{1,8}\b)' if '.' not in key else ''
        for hit in re.finditer(before+re.escape(key)+after+extension_guard,query):
            matches.append((hit.start(),hit.end(),key,case_ids))
    longest=[m for m in matches if not any(o[0]<=m[0] and o[1]>=m[1] and (o[0],o[1])!=(m[0],m[1]) for o in matches)]
    if not longest:
        return None,None
    resolved=set()
    # A selected case or unambiguously named literal can resolve duplicate stems.
    exact_ids={c['case_id'] for c in cards if re.search(r'(?<![a-z0-9_-])'+re.escape(norm(c['case_id']))+r'(?![a-z0-9_-])',query)}
    unique=exact_ids.union(*(ids for _,_,_,ids in longest if len(ids)==1))
    for _,_,alias,ids in longest:
        if len(ids)>1:
            candidates=ids & ({selection} if selection else unique)
            if len(candidates)!=1:
                return set(),('ambiguous',alias)
            resolved.update(candidates)
        else:
            resolved.update(ids)
    resolved.update(exact_ids)
    if selection:
        if selection not in resolved:
            return set(),('selected',None)
        return {selection},None
    return resolved,None
