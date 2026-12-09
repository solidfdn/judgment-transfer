"""Open an expert's teaching question against selected, completed practice cases."""
import re
import config

from core.models import JTError, check, digest
from service import ident, now

COPY = {
    'ja': ('この案件について、元の手順で補う条件は何ですか。',
           '担当者が試行結果を確認し、選んだ案件に補足する条件を記録するためです。'),
    'en': ('Which conditions should be added to the original procedure for the selected cases?',
           'The reviewer selected these practice results to explain an additional condition.')
}


def open_question(service, body, ctx, run, ws):
    wid, run_id = ws['workspace_id'], run['run_id']
    ids = body.get('case_ids')
    if (not isinstance(ids,list) or not 1<=len(ids)<=config.case_limit(service.adapter.mode)
            or any(not isinstance(cid,str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,63}',cid) for cid in ids)
            or len(set(ids))!=len(ids)):
        raise JTError('INVALID_INPUT','Choose one or more distinct practice cases from this run.')
    language = body.get('language','en')
    text = body.get('question_text','')
    if language not in ('ja','en') or not isinstance(text,str) or len(text)>600 or any(ord(c)<32 and c not in '\n\r\t' for c in text):
        raise JTError('INVALID_INPUT','Choose Japanese or English and enter a question of up to 600 characters.')
    default, why = COPY[language]
    text = text.strip() or default
    qid = ident('question',ctx)
    signature = digest([wid,run_id,ids,language,text])
    wk,rk,qk = ('workspaces',wid),('runs',run_id),('questions',qid)
    ak = ('domains',wid+'-v'+str(ws['version']))

    def existing(doc):
        if doc.get('request_hash')!=signature:
            raise JTError('IDEMPOTENCY_CONFLICT','This request already identifies a different question.',409)
        return doc

    stored = service.repo.get(*qk)
    if stored:
        return existing(stored)
    if run.get('arm')!='C_JT_RULES' or run.get('split')!='dev':
        raise JTError('HOLDOUT_ISOLATION','Select a practice run of the approved conditions.',403)
    if not set(ids)<=set(run.get('case_ids',())):
        raise JTError('INVALID_INPUT','Select cases from this practice run.')
    task_keys=[('tasks',tid) for tid in run['task_ids']]
    case_keys=[('cases',wid+'-'+cid) for cid in ids]

    def commit(values):
        if values[qk]:
            return existing(values[qk])
        current, saved, approved = values[wk], values[rk], values[ak]
        if current['frozen']:
            raise JTError('FROZEN','Teaching is closed after evaluation freeze.',409)
        if (current['status']!='READY' or current['version']!=ws['version'] or not approved
                or not approved.get('approved_at') or not approved.get('reviewer_name')
                or saved.get('domain',{}).get('version')!=current['version'] or saved.get('domain_hash')!=digest(approved['domain'])):
            raise JTError('VERSION_CONFLICT','Choose a run that used the current approved conditions.',409)
        if (saved['workspace_id']!=wid or run_id not in current['run_ids'] or saved['split']!='dev'
                or saved['arm']!='C_JT_RULES' or saved['task_ids']!=run['task_ids']):
            raise JTError('HOLDOUT_ISOLATION','The cases must belong to this workspace and practice run.',403)
        cases = {}
        for key in case_keys:
            case=values[key]
            if not case or case['split']!='dev' or case['case_id'] not in current['case_ids']:
                raise JTError('HOLDOUT_ISOLATION','Teaching can use only practice cases in this workspace.',403)
            cases[case['case_id']] = case
        selected = []
        for key in task_keys:
            task=values[key]
            if not task or task['status']!='COMPLETED' or task['case_id'] not in cases:
                continue
            decision=task['decision']
            if (task['run_id']!=run_id or task['workspace_id']!=wid or task['arm']!='C_JT_RULES'
                    or not task.get('receipt_ids') or decision['case_id']!=task['case_id']):
                raise JTError('STALE','A completed case has no matching saved result.',409)
            selected.append({'task_id':task['task_id'], 'case_id':task['case_id'], 'repeat':task['repeat'],
                             'case_hash':digest(cases[task['case_id']]), 'decision_hash':digest(decision),
                             'receipt_ids':list(task['receipt_ids']), 'action_id':decision['action_id']})
        if {t['case_id'] for t in selected}!=set(ids):
            raise JTError('NOT_READY','Each selected case must have a completed trial.',409)
        # References on an expert-created question must not imply that an
        # existing policy already supports the expert's forthcoming exception.
        question={'question_id':qid,'text':text,'affected_dev_case_ids':ids,
                  'missing_field_ids':[],'source_refs':[],'why_needed':why}
        check('Question',question)
        doc={'workspace_id':wid,'question':question,'trace_id':None,'base_version':current['version'],
             'origin':'EXPERT_INITIATED','created_at':now(),'actor_session_hash':digest(ctx['owner'])[:24],
             'run_id':run_id,'domain_hash':saved['domain_hash'],'source_hashes':saved['source_hashes'],
             'selected_trials':selected,'request_hash':signature}
        values[qk]=doc
        current['question_ids'].append(qid)
        return doc
    return service.repo.atomic([wk,rk,ak,qk]+case_keys+task_keys,commit)
