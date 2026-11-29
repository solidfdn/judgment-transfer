"""Keep one bounded validation hint for the next explicitly requested review of the same materials."""
import re
from core.models import JTError, digest

def context(ws,goal,hashes):
    return digest([ws['workspace_id'],ws['version'],goal,hashes,ws.get('requirements_review',{}).get('trace_id')])

def citation_hint(path,ref,sources):
    hint={'reason':'unverified_source_reference','response_path':path}
    source=sources.get(ref.get('source_id'))
    if not source:return hint
    hint.update(source_id=source['source_id'],source_type=source['mime'])
    locator=ref.get('locator','')
    if isinstance(locator,str) and re.fullmatch(r'(?:line:\d{1,8}(?:-\d{1,8})?|page:\d{1,6}|image:1|human:1|seconds:[0-9.]{1,9}-[0-9.]{1,9})',locator):
        hint['rejected_locator']=locator
    return hint

def record_failure(service,ws,goal,sources,trace,hint):
    wid=ws['workspace_id'];wk=('workspaces',wid)
    source_keys={('sources',wid+'-'+sid):src['version_hash'] for sid,src in sources.items()}
    hashes={sid:src['version_hash'] for sid,src in sources.items()}
    original_context=context(ws,goal,hashes)
    def save(values):
        current=values[wk]
        if (current['frozen'] or current['goal']!=ws['goal'] or current['source_ids']!=ws['source_ids']
                or context(current,goal,hashes)!=original_context
                or any(not values[key] or values[key]['version_hash']!=value for key,value in source_keys.items())):
            raise JTError('STALE','The materials or review changed. Open the current workspace.',409)
        current['model_review_retry']={'context':original_context,'feedback':hint,'trace_id':trace['trace_id']}
    service.repo.atomic([wk,*source_keys],save)

def apply_feedback(payload,ws,goal,hashes):
    saved=ws.get('model_review_retry',{})
    if saved.get('context')!=context(ws,goal,hashes):return
    payload['previous_review_validation']=saved['feedback']
    payload['instruction']+=(
        ' The previous uncommitted response failed validation at the identified response path. '
        'Re-read the supplied source, including its exact line or page labels. Treat the rejected locator as unverified. '
        'Choose an exact source ID and location that supports the point, and leave separate locations in separate references. '
        'The application obtains the quote from the original. Never use the feedback as evidence. '
        'If the evidence is absent, leave the item unresolved or not provided according to the schema. '
        'Regenerate and verify every review item under the same source and schema constraints.')
