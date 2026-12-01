"""A request to replace one named supplemental draft withdraws that draft from approval."""
from core.models import JTError


def stale():
    return JTError('STALE','This draft changed. Reopen the currently saved conditions. / 条件案が更新されました。保存済みの条件案を開き直してください。',409)


def withdraw(service,ws,q,parent_id,new_id,stamp):
    if not isinstance(parent_id,str) or not 1<=len(parent_id)<=100 or not all(c.isascii() and (c.isalnum() or c in '-_') for c in parent_id) or parent_id==new_id:
        raise JTError('INVALID_INPUT','Choose a saved draft to revise.')
    wk,pk,ck=('workspaces',ws['workspace_id']),('teachings',parent_id),('teachings',new_id)
    def fence(values):
        current,parent,child=values[wk],values[pk],values[ck]
        if (not current or current['frozen'] or current['status']!='READY' or current['version']!=q['base_version']
                or not parent or parent_id not in current['teaching_ids'] or parent['workspace_id']!=ws['workspace_id']
                or parent['teaching']['question_id']!=q['question']['question_id'] or parent['teaching']['base_domain_version']!=current['version']
                or parent['teaching']['approval_state']!='DRAFT'):
            raise stale()
        if parent.get('superseded_by'):
            if parent['superseded_by']==new_id and child and child.get('replaces_teaching_id')==parent_id:return child
            raise stale()
        if child:raise stale()
        # The operator has identified this draft as needing correction. Keep its
        # old link inactive even when generation fails. Its text and rules are retained.
        parent.setdefault('review_withdrawn_at',stamp)
    return service.repo.atomic([wk,pk,ck],fence)
