"""Same-reviewer contrast of saved initial decisions from a current practice run."""
import re
from copy import deepcopy
from types import SimpleNamespace

from action_disposition import disposition
from adapters.evidence import validate_ref
from core.models import JTError, check, digest
from service import ident, now

ORIGIN = 'SAME_EXPERT_CONTRAST'
ACTIONS = {'PROCEED', 'HOLD'}
ANGLES = {'CONDITION', 'MISSING_EVIDENCE', 'NEXT_STEP'}
COPY = {
    'en': {
        'CONDITION': 'What led the reviewer to proceed with case {proceed} and hold case {hold}{focus}?',
        'MISSING_EVIDENCE': 'Given the unrecorded values for {missing}, what did the reviewer verify when proceeding with case {proceed} and holding case {hold}?',
        'NEXT_STEP': 'What should the next reviewer check{focus} to distinguish cases that can proceed like {proceed} from cases to hold like {hold}?',
        'focus': ' when reviewing {fields}',
        'missing': '{fields} in case {label}',
        'why': 'The person recording the pair reported two different responses by the same reviewer at the start of the workflow. The reviewer’s reason is still open.',
    },
    'ja': {
        'CONDITION': '担当者は{focus}何を確認して案件{proceed}を進め、案件{hold}を保留しましたか。',
        'MISSING_EVIDENCE': '{missing}は記録にありません。担当者は何を確認して案件{proceed}を進め、案件{hold}を保留しましたか。',
        'NEXT_STEP': '案件{proceed}のように進められる場合と案件{hold}のように保留する場合を見分けるため、次の担当者は{focus}何を確認しますか。',
        'focus': '「{fields}」について',
        'missing': '案件{label}の「{fields}」',
        'why': '同じ担当者が手順開始時に異なる対応を取ったと、入力者が記録しました。担当者がその理由を説明するための質問です。',
    },
}


def stale():
    return JTError('STALE', 'The comparison evidence changed. Select current completed practice cases again. / 比較の記録が更新されました。現在の完了案件を選び直してください。', 409)


def trial_decision(domain, action_id, recorded=None):
    if any(action['action_id'] == action_id for action in domain['actions']):
        outcome = recorded if recorded in ('HOLD','PROPOSE') else disposition(domain, action_id)
        return {'action_id':action_id, 'outcome':outcome or 'UNKNOWN'}
    return None


def observed_pair(body):
    if body.get('same_expert_confirmed') is not True:
        raise JTError('CONFIRMATION_REQUIRED', 'Confirm that the same reviewer handled both cases. / 2件とも同じ担当者の対応だったことを確認してください。', 409)
    rows = body.get('observations')
    if (not isinstance(rows, list) or len(rows) != 2 or
            any(not isinstance(row, dict) or set(row) != {'case_id', 'action'} or
                not isinstance(row['case_id'], str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,63}', row['case_id']) or
                not isinstance(row['action'], str) or row['action'] not in ACTIONS for row in rows) or
            len({row['case_id'] for row in rows}) != 2 or {row['action'] for row in rows} != ACTIONS):
        raise JTError('INVALID_INPUT', 'Select two different cases and record one observed proceed and one observed hold. / 異なる2件を選び、担当者が進めた案件と保留した案件を記録してください。')
    return rows


class Evidence:
    """Re-read the same records before generation, at save, and at approval."""

    def __init__(self, wid, run_id, version, domain_hash, source_hashes, trials):
        self.wk = ('workspaces', wid)
        self.rk = ('runs', run_id)
        self.dk = ('domains', wid+'-v'+str(version))
        self.wid = wid
        self.run_id = run_id
        self.version = version
        self.domain_hash = domain_hash
        self.source_hashes = source_hashes
        self.trials = trials
        self.sks = {('sources', wid+'-'+sid): (sid, hashed, None) for sid, hashed in source_hashes.items()}
        for row in trials:
            for ref in row.get('source_refs', []):
                self.sks[('sources', wid+'-'+ref['source_id'])] = (ref['source_id'], ref['version_hash'], row['case_id'])
        self.keys = [self.wk, self.rk, self.dk, *self.sks]
        for row in trials:
            self.keys.extend((('cases', wid+'-'+row['case_id']), ('tasks', row['task_id']),
                              ('receipts', row['receipt_id'])))
            if row.get('decision_trace_id'):
                self.keys.append(('traces', row['decision_trace_id']))

    def check(self, values):
        ws, run, approved = values[self.wk], values[self.rk], values[self.dk]
        if not ws or ws['status'] != 'READY' or ws['frozen'] or ws['version'] != self.version:
            raise stale()
        if (not run or run.get('workspace_id') != self.wid or self.run_id not in ws['run_ids'] or
                run.get('split') != 'dev' or run.get('arm') != 'C_JT_RULES' or run.get('cancelled') or
                run.get('active_version') != self.version or run.get('domain_hash') != self.domain_hash or
                digest(run.get('domain')) != self.domain_hash or run.get('source_hashes') != self.source_hashes or
                not approved or not approved.get('approved_at') or not approved.get('reviewer_name') or
                digest(approved['domain']) != self.domain_hash or approved['domain']['source_hashes'] != self.source_hashes):
            raise stale()
        for key, (sid, hashed, cid) in self.sks.items():
            source = values[key]
            if not source or source.get('workspace_id') != self.wid or source.get('source_id') != sid or source.get('version_hash') != hashed:
                raise stale()
            if cid and (sid not in ws.get('case_source_ids', []) or source.get('case_id') != cid or source.get('split') != 'dev'):
                raise stale()
        for row in self.trials:
            cid, tid, rid = row['case_id'], row['task_id'], row['receipt_id']
            case, task, receipt = values['cases', self.wid+'-'+cid], values['tasks', tid], values['receipts', rid]
            if (not case or cid not in ws['case_ids'] or cid not in run['case_ids'] or
                    case['case_id'] != cid or case['split'] != 'dev' or case['domain_id'] != approved['domain']['domain_id'] or
                    digest(case) != row['case_hash'] or not task or tid not in run['task_ids'] or
                    task.get('task_id') != tid or task.get('run_id') != self.run_id or task.get('arm') != 'C_JT_RULES' or
                    task.get('workspace_id') != self.wid or task.get('case_id') != cid or task.get('status') != 'COMPLETED' or
                    task.get('receipt_ids', [])[:1] != [rid] or not receipt or digest(receipt) != row['receipt_hash'] or
                    receipt.get('receipt_id') != rid or receipt.get('run_id') != self.run_id or receipt.get('case_id') != cid or
                    receipt.get('task_id') != tid or receipt.get('domain_hash') != self.domain_hash or
                    receipt.get('case_hash') != row['case_hash'] or receipt.get('before_state') != case['initial_state']):
                raise stale()
            tid = row.get('decision_trace_id')
            if tid and (task.get('trace_ids', [])[:1] != [tid] or digest(values['traces', tid]) != row['decision_trace_hash']):
                raise stale()
        return approved['domain']


def saved_evidence(question):
    if (question or {}).get('origin') != ORIGIN:
        return None
    return Evidence(question['workspace_id'], question['run_id'], question['base_version'],
                    question['domain_hash'], question['source_hashes'], question['comparison']['cases'])


def case_refs(service, wid, case):
    """Use only exact observation citations that still support the reviewed inputs."""
    evidence = service.repo.get('case_evidence', wid+'-'+case['case_id'])
    if not evidence or evidence.get('status') != 'CONFIRMED' or evidence.get('case_hash') != digest(case):
        return {}, []
    refs_by_field, sources, contents = {}, {}, {}
    blobs = SimpleNamespace(get=contents.__getitem__)
    for observation in evidence['observations']:
        fid = observation['field_id']
        if observation['status'] != 'OBSERVED' or case['facts'].get(fid) is None or observation['value'] != case['facts'][fid]:
            continue
        for ref in observation['source_refs']:
            sid = ref['source_id']
            if sid not in sources:
                sources[sid] = service.source(wid, sid)
            source = sources[sid]
            if (source.get('case_id') != case['case_id'] or source.get('split') != 'dev' or
                    evidence['source_hashes'].get(ref['source_id']) != ref['version_hash']):
                raise stale()
            blob_id = source['blob_id']
            if blob_id not in contents:
                data = service.blobs.get(blob_id)
                if digest(data) != source['version_hash']:
                    raise stale()
                contents[blob_id] = data
            validate_ref(ref, source, blobs)
            refs_by_field.setdefault(fid, []).append(ref)
    public = [{k:s[k] for k in ('source_id','name','version_hash')} for s in sources.values()]
    return refs_by_field, public


def read_cases(service, ws, run, rows):
    wid = ws['workspace_id']
    ids = {row['case_id'] for row in rows}
    if not ids <= set(run['case_ids']) or not ids <= set(ws['case_ids']):
        raise JTError('HOLDOUT_ISOLATION', 'Select practice cases from this run. / この試行の練習案件を選んでください。', 403)
    tasks = {}
    for tid in run['task_ids']:
        task = service.repo.get('tasks', tid)
        if task and task['case_id'] in ids and task['status'] == 'COMPLETED' and task.get('receipt_ids'):
            tasks.setdefault(task['case_id'], task)
            if len(tasks) == 2:
                break
    if set(tasks) != ids:
        raise JTError('NOT_READY', 'Both selected practice cases must have a completed result. / 完了した試行案件を2件選んでください。', 409)
    trials = []
    for row in rows:
        cid = row['case_id']
        case = service.case(wid, cid)
        task = tasks[cid]
        receipt = service.repo.get('receipts', task['receipt_ids'][0])
        if not case or case.get('split') != 'dev' or not receipt:
            raise stale()
        trace_ids = task.get('trace_ids', [])
        trace = service.repo.get('traces', trace_ids[0]) if trace_ids else None
        recorded = None
        trace_binding = {}
        if trace and trace.get('purpose') == 'approved_rule_execution':
            result, payload = trace.get('result', {}), trace.get('payload', {})
            if (trace.get('trace_id') != trace_ids[0] or result.get('case_id') != cid or
                    result.get('action_id') != receipt.get('action_id') or digest(payload.get('case')) != digest(case) or
                    payload.get('state') != receipt.get('before_state') or payload.get('approved_version') != run['domain']['version']):
                raise stale()
            recorded = result.get('outcome')
            trace_binding = {'decision_trace_id':trace_ids[0], 'decision_trace_hash':digest(trace)}
        decision = trial_decision(run['domain'], receipt.get('action_id'), recorded)
        if not decision:
            raise stale()
        refs, sources = case_refs(service, wid, case)
        unique_refs = {digest(ref): ref for values in refs.values() for ref in values}
        trials.append({'case_id':cid, 'observed_action':row['action'], 'task_id':task['task_id'],
                       'case_hash':digest(case), 'receipt_id':receipt['receipt_id'], 'receipt_hash':digest(receipt),
                       'recorded_trial_action_id':decision['action_id'], 'recorded_trial_outcome':decision['outcome'],
                       'initial_state':case['initial_state'], 'facts':case['facts'], 'source_refs':list(unique_refs.values()),
                       'source_refs_by_field':refs, 'sources':sources, **trace_binding})
    if trials[0]['initial_state'] != trials[1]['initial_state']:
        raise JTError('INCOMPARABLE_CASES', 'Choose cases with the same starting workflow state. / 手順開始時の状態が同じ案件を選んでください。', 409)
    if trials[0]['recorded_trial_action_id'] != trials[1]['recorded_trial_action_id']:
        raise JTError('INCOMPARABLE_CASES', 'Choose cases where JT recorded the same initial action. / 最初にJTが同じ対応を記録した案件を選んでください。', 409)
    return trials


def compose(qid, language, plan, trials, fields, trace):
    focus = plan.get('focus_field_ids') if isinstance(plan, dict) else None
    angle = plan.get('angle') if isinstance(plan, dict) else None
    allowed = {field['field_id']: field for field in fields}
    valid = (isinstance(plan, dict) and set(plan) == {'angle','focus_field_ids'} and
             isinstance(focus, list) and len(focus) <= 3 and bool(focus) == bool(allowed) and
             all(isinstance(fid, str) and fid in allowed for fid in focus) and len(set(focus)) == len(focus) and
             isinstance(angle, str) and angle in ANGLES)
    missing = [fid for fid in focus if any(case['facts'].get(fid) is None for case in trials)] if valid else []
    if not valid or angle == 'MISSING_EVIDENCE' and not missing:
        error = JTError('MODEL_FAILED', 'The comparison question could not be grounded in both saved cases. Retry using the same pair. / 2件の記録に基づく質問を作れませんでした。同じ案件で再試行してください。', 422, True)
        error.trace = trace
        raise error
    copy = COPY[language]
    separator = '、' if language == 'ja' else ', '
    from comparison_questions import JA_LABELS
    display = {fid: JA_LABELS.get(allowed[fid]['label'], allowed[fid]['label']) if language == 'ja'
               else allowed[fid]['label'] for fid in focus}
    labels = separator.join(display.values())
    case_labels = {case['observed_action']: label for label, case in zip(('A','B'),trials)}
    gaps = []
    for case in trials:
        missing_labels = [display[fid] for fid in missing if case['facts'].get(fid) is None]
        if missing_labels:
            gaps.append(copy['missing'].format(fields=separator.join(missing_labels), label=case_labels[case['observed_action']]))
    text = copy[angle].format(proceed=case_labels['PROCEED'], hold=case_labels['HOLD'],
                              focus=copy['focus'].format(fields=labels) if labels else '',
                              missing=('と' if language == 'ja' else ' and ').join(gaps))
    if not fields:
        text = (f"保存された案件情報は同じです。案件{case_labels['PROCEED']}を進め、案件{case_labels['HOLD']}を保留した時点で、ほかに参照した資料や確認した事情はありましたか。"
                if language == 'ja' else
                f"The saved facts are the same. What other evidence or circumstances, if any, did the reviewer check when proceeding with case {case_labels['PROCEED']} and holding case {case_labels['HOLD']}?")
    refs = {digest(ref): ref for case in trials for fid in focus for ref in case['source_refs_by_field'].get(fid, [])}
    question = {'question_id':qid, 'text':text, 'affected_dev_case_ids':[case['case_id'] for case in trials],
                'missing_field_ids':missing, 'source_refs':list(refs.values()), 'why_needed':copy['why']}
    check('Question',question)
    return question, focus


def open_question(service, body, ctx, run, ws):
    if set(body)-{'run_id','dev_run_id','initiation','language','observations','same_expert_confirmed'}:
        raise JTError('INVALID_INPUT', 'Select a recorded case pair and its observed responses.')
    rows = observed_pair(body)
    language = body.get('language','en')
    if language not in ('en','ja'):
        raise JTError('INVALID_INPUT', 'Choose Japanese or English.')
    wid, run_id = ws['workspace_id'], run['run_id']
    qid = ident('question',ctx)
    qk = ('questions',qid)
    signature = digest([wid,run_id,language,rows])

    def existing(doc):
        if doc.get('origin') != ORIGIN or doc.get('request_hash') != signature:
            raise JTError('IDEMPOTENCY_CONFLICT', 'This request already identifies a different question.', 409)
        return doc

    if old := service.repo.get(*qk):
        return existing(old)
    if (run.get('arm') != 'C_JT_RULES' or run.get('split') != 'dev' or run.get('cancelled') or
            run.get('active_version') != ws['version'] or run.get('domain',{}).get('version') != ws['version'] or
            ws['status'] != 'READY' or ws['frozen'] or ws['approved_count'] >= 3):
        raise stale()
    trials = read_cases(service, ws, run, rows)
    evidence = Evidence(wid, run_id, ws['version'], run['domain_hash'], run['source_hashes'], trials)
    domain = service.repo.atomic(evidence.keys, evidence.check)
    fields = [f for f in domain['input_fields'] if trials[0]['facts'].get(f['field_id']) != trials[1]['facts'].get(f['field_id'])]
    cases = [{k:deepcopy(row[k]) for k in ('case_id','observed_action','recorded_trial_action_id',
                                          'recorded_trial_outcome','facts','initial_state')} for row in trials]
    plan, trace = service.adapter.propose_contrast(cases, fields, language, ctx['owner'], ctx['admin'])
    question, focus = compose(qid, language, plan, trials, fields, trace)
    doc = {'workspace_id':wid, 'question':question, 'trace_id':trace['trace_id'], 'base_version':ws['version'],
           'origin':ORIGIN, 'created_at':now(), 'actor_session_hash':digest(ctx['owner'])[:24], 'run_id':run_id,
           'domain_hash':run['domain_hash'], 'source_hashes':run['source_hashes'], 'request_hash':signature,
           'comparison':{'stage':'INITIAL_DECISION', 'same_expert_attestation':'USER_REPORTED',
                         'cases':trials, 'model_mode':service.adapter.mode, 'focus_fields':focus,
                         'question_angle':plan['angle'], 'language':language}}

    def commit(values):
        if values[qk]:
            return existing(values[qk])
        evidence.check(values)
        current = values[evidence.wk]
        if current['approved_count'] >= 3:
            raise JTError('TEACHING_LIMIT','This experiment allows at most three expert corrections.',409)
        values[qk] = doc
        current['question_ids'].append(qid)
        current['shared_trace_ids'].append(trace['trace_id'])
        return doc
    return service.repo.atomic([qk, *evidence.keys], commit)
