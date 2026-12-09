import copy
import datetime as dt
import json
import time
import uuid
from pathlib import Path
import config
from decision_progress import CYCLE_MESSAGE, decision_fields, state_key
from workflow_review import input_issues
from adapters.evidence import inspect_file, validate_ref
from core.models import ROOT, JTError, check, digest, execute, score, validate_case, validate_domain

ARMS = ('A_SOURCE_ONLY', 'B_TEXT_ADDED', 'C_JT_RULES')
def now(): return dt.datetime.now(dt.timezone.utc).isoformat()
def ident(prefix, ctx, suffix=''): return prefix + '_' + digest([ctx['owner'], ctx['operation'], suffix])[:32]
def required(body, name):
    if name not in body: raise JTError('INVALID_INPUT', 'Missing '+name)
    return body[name]

class Service:
    def __init__(self, repo, blobs, adapter): self.repo, self.blobs, self.adapter = repo, blobs, adapter
    def workspace(self, wid, ctx):
        ws = self.repo.get('workspaces', wid)
        if not ws or ws['owner'] != ctx['owner']: raise JTError('NOT_FOUND', 'Workspace not found.', 404)
        return ws
    def owned(self, kind, identifier, ctx):
        doc = self.repo.get(kind, identifier)
        if not doc: raise JTError('NOT_FOUND', 'Item not found.', 404)
        self.workspace(doc['workspace_id'], ctx)
        return doc
    def domain(self, ws, version=None):
        version = ws['version'] if version is None else version
        if version < 0: raise JTError('WORKFLOW_REQUIRED', 'Review and approve a workflow first.', 409)
        return self.repo.get('domains', ws['workspace_id']+'-v'+str(version))['domain']
    def source(self, wid, sid):
        value = self.repo.get('sources', wid+'-'+sid)
        if not value: raise JTError('INVALID_EVIDENCE', 'Evidence refers to an unknown source.')
        return value
    def sources(self, ws, human=False):
        return [self.source(ws['workspace_id'], sid) for sid in ws['source_ids'] + (ws['human_source_ids'] if human else [])]
    def source_check(self, wid, ref): return validate_ref(ref, self.source(wid, ref['source_id']), self.blobs)
    def case(self, wid, cid): return self.repo.get('cases', wid+'-'+cid)

    def matches_approved_materials(self, ws, source_hashes, *, allow_earlier_notes=False):
        current = set(ws['source_ids'])
        approved = set(source_hashes)
        if not (approved - current).issubset(ws['human_source_ids']):
            return False
        if not allow_earlier_notes and current - approved:
            return False
        for sid in current | approved:
            source = self.repo.get('sources', ws['workspace_id']+'-'+sid)
            if not source:
                return False
            if sid in approved:
                if source['version_hash'] != source_hashes[sid]:
                    return False
            elif not source.get('condition_turn_id'):
                return False
        return True

    def require_approved_materials(self, ws, domain, *, allow_earlier_notes=False):
        if not self.matches_approved_materials(ws, domain['source_hashes'],
                                               allow_earlier_notes=allow_earlier_notes):
            raise JTError('STALE', 'The approved conditions do not match the current work materials.', 409)

    def verify_local_draft_sources(self, ws, draft):
        if self.adapter.mode == 'LOCAL_OV':
            from draft_condition_review import require_review
            require_review(draft['domain'])
        if draft.get('origin') == 'LOCAL_OV':
            from adapters.source_locations import SourceLocations
            from review_grounding import require_agreeing_actions
            require_agreeing_actions(SourceLocations(self.sources(ws), self.blobs))

    def create_workspace(self, body, ctx):
        wid = ident('ws',ctx); old = self.repo.get('workspaces',wid)
        if old: return self.summary(wid,ctx)
        pack = body.get('sample',body.get('sample_id'))
        if pack not in (None, 'invoice_routing', 'support_triage'): raise JTError('INVALID_INPUT','Unknown sample.')
        ws = {'workspace_id':wid, 'owner':ctx['owner'], 'created_at':now(), 'mode':self.adapter.mode,
              'goal':str(body.get('goal',''))[:2000], 'version':-1, 'status':'EMPTY', 'source_ids':[], 'human_source_ids':[],
              'case_ids':[], 'run_ids':[], 'teaching_ids':[], 'question_ids':[], 'leases':{}, 'sample':pack,
              'frozen':False, 'approved_count':0, 'shared_trace_ids':[]}
        if body.get('approval_process') == 'review_then_approve':
            ws['approval_process'] = 'review_then_approve'
        self.repo.put('workspaces',wid,ws)
        if pack:
            folder=ROOT/'fixtures'/pack
            domain=json.loads((folder/'domain_v0.json').read_text())
            sid=next(iter(domain['source_hashes']))
            self.add_source(wid,'source_sop.txt',(folder/'source_sop.txt').read_bytes(),'text/plain',ctx,source_id=sid)
            for rule in domain['rules']: rule['approved_by']=None
            draft_id=ident('draft',ctx)
            self.repo.put('drafts',draft_id,{'draft_id':draft_id,'workspace_id':wid,'base_version':-1,'domain':domain,'origin':'SOURCE_TEMPLATE','trace_ids':[]})
            cases=json.loads((folder/'cases.json').read_text())
            expected=json.loads((folder/'expected_private_to_scorer.json').read_text())
            for case in cases: self.repo.put('cases',wid+'-'+case['case_id'],case)
            for item in expected: self.repo.put('expected',wid+'-'+item['case_id'],item)
            ws=self.workspace(wid,ctx); ws.update(goal=domain['goal'],case_ids=[c['case_id'] for c in cases],draft_id=draft_id,status='DRAFT')
            self.repo.put('workspaces',wid,ws)
        return self.summary(wid,ctx)

    def prepare_source_media(self, wid, sid, blob_id, metadata, data):
        if self.adapter.mode != 'LOCAL_OV' or metadata['mime'] in ('text/plain', 'application/pdf'):
            return
        stored = self.repo.get('sources', wid+'-'+sid)
        if stored and stored['version_hash'] == metadata['version_hash'] and stored.get('local_media'):
            metadata['local_media'] = stored['local_media']
            return
        if not hasattr(self.adapter, 'media'):
            from adapters.local_media import unavailable
            raise unavailable()
        media = self.adapter.media.extract(data, metadata)
        recognized = json.dumps({'source_version': metadata['version_hash'], 'media': media},
                                ensure_ascii=False).encode('utf-8')
        recognized_hash = digest(recognized)
        media_blob = digest([blob_id, recognized_hash])
        self.blobs.put(media_blob, recognized, 'application/json')
        metadata['local_media'] = {'blob_id': media_blob, 'digest': recognized_hash}

    def add_source(self,wid,name,data,mime,ctx,source_id=None):
        ws=self.workspace(wid,ctx)
        if ws['frozen']: raise JTError('FROZEN','This evaluation workspace is frozen. Create a new workspace to change it.',409)
        local = self.adapter.mode == 'LOCAL_OV'
        max_files, max_mib, pdf_pages = (30, 100, 100) if local else (5, 20, 10)
        metadata,_=inspect_file(name,data,mime,pdf_pages=pdf_pages)
        sid=source_id or ident('src',ctx)
        if not all(c.isalnum() or c in '_-' for c in sid) or len(sid)>64: raise JTError('INVALID_INPUT','Invalid source ID.')
        def check_capacity(count, size):
            if count > max_files or size > max_mib*1024*1024:
                raise JTError('INPUT_TOO_LARGE', f'Maximum {max_files} source files and {max_mib} MiB per workspace.', 413)

        current=[s for s in self.sources(ws) if s['source_id']!=sid]
        check_capacity(len(current)+1, sum(s['size'] for s in current)+len(data))
        blob_id=digest([wid,sid,metadata['version_hash']])
        self.prepare_source_media(wid, sid, blob_id, metadata, data)
        self.blobs.put(blob_id,data,metadata['mime'])
        source={**metadata,'source_id':sid,'workspace_id':wid,'blob_id':blob_id,'human':False}
        wk,sk=('workspaces',wid),('sources',wid+'-'+sid)
        source_keys={s['source_id']:('sources',wid+'-'+s['source_id']) for s in current}

        def commit(values):
            w=values[wk]
            if w['frozen']: raise JTError('FROZEN','Workspace is frozen.',409)
            others=[existing for existing in w['source_ids'] if existing!=sid]
            missing=[existing for existing in others if existing not in source_keys]
            if missing:
                return missing
            check_capacity(len(others)+1, sum(values[source_keys[i]]['size'] for i in others)+len(data))
            if sid not in w['source_ids']: w['source_ids'].append(sid)
            old=values[sk]
            if source.get('local_media') and old and old['version_hash'] == source['version_hash'] and old.get('local_media'):
                return old
            if w['version']>=0 and (old is None or old['version_hash']!=source['version_hash']): w['status']='STALE'
            values[sk]=source
            return source

        # Firestore reads must be declared before a write. Include any new file
        # registered by another tab, then recheck every current size atomically.
        while True:
            result=self.repo.atomic([wk,sk,*source_keys.values()],commit)
            if isinstance(result,dict):
                return result
            source_keys.update({i:('sources',wid+'-'+i) for i in result})

    def summary(self,wid,ctx):
        ws=self.workspace(wid,ctx)
        value={k:v for k,v in ws.items() if k not in ('owner','leases')}
        value['sources']=[{k:v for k,v in s.items() if k!='blob_id'} for s in self.sources(ws)]
        value['domain']=self.domain(ws) if ws['version']>=0 else None
        value['draft']=copy.deepcopy(self.repo.get('drafts',ws['draft_id'])) if ws.get('draft_id') else None
        if value['draft']:
            if value['draft'].get('repair_baseline_run_id'):
                value['draft']['recovery_sources'] = [{k:v for k,v in self.source(wid,sid).items() if k!='blob_id'}
                    for sid in ws['human_source_ids'] if sid in value['draft']['domain']['source_hashes']]
            value['draft']['input_review_issues']=self.draft_input_issues(ws, value['draft'])
            if self.adapter.mode == 'LOCAL_OV' and value['draft']['base_version'] == ws['version']:
                from draft_condition_review import issues
                value['draft']['condition_review_issues'] = issues(value['draft']['domain'])
        value['dev_cases']=[self.case(wid,cid) for cid in ws['case_ids'] if self.case(wid,cid)['split']=='dev']
        value['questions']=[self.repo.get('questions',qid) for qid in ws['question_ids']]
        value['teachings']=[self.repo.get('teachings',tid) for tid in ws['teaching_ids']]
        value['budget']=self.repo.get('budget',digest(ctx['owner'])[:40]) or {'decisions':0,'calls':0}
        if ws['sample']:
            value['example_answer']=(ROOT/'fixtures'/ws['sample']/'expert_teaching_reference.txt').read_text()
        return value

    def input_record_refs(self, ws, domain, instruction_source_ids=None):
        from workflow_review import record_evidence

        def literal_sources():
            from io import BytesIO
            from pypdf import PdfReader
            from pypdf.errors import PdfReadError
            for source in self.sources(ws):
                sid = source['source_id']
                if (domain['source_hashes'].get(sid) != source['version_hash']
                        or (instruction_source_ids is not None and sid not in instruction_source_ids)):
                    continue
                mime = source['mime']
                if mime not in ('text/plain', 'application/pdf'):
                    continue
                data = self.blobs.get(source['blob_id'])
                if mime == 'text/plain':
                    parts = enumerate(data.decode('utf-8-sig').splitlines(), 1)
                    kind = 'line'
                else:
                    try:
                        pages = PdfReader(BytesIO(data)).pages
                        parts = ((i, page.extract_text() or '') for i, page in enumerate(pages, 1))
                    except (PdfReadError, ValueError):
                        continue
                    kind = 'page'
                try:
                    for number, text in parts:
                        yield {'source_id':sid, 'version_hash':source['version_hash'],
                               'locator':kind+':'+str(number), 'quote':text}
                except (PdfReadError, ValueError):
                    continue

        extraction = ws.get('extraction') or {}
        observations = extraction.get('observations', ())
        if instruction_source_ids is not None:
            observations = [item for item in observations if item['source_refs'] and all(
                ref['source_id'] in instruction_source_ids for ref in item['source_refs'])]
        return record_evidence(domain, observations, literal_sources)

    def draft_input_issues(self, ws, draft):
        refs = draft.get('input_record_refs')
        if refs is None:
            refs = self.input_record_refs(ws, draft['domain'], draft.get('instruction_source_ids'))
        return input_issues(draft['domain'], refs)

    def draft_domain(self,body,ctx,*,checkpoint=None,job_commit=None,resume_trace_id=None,instruction_source_ids=None):
        wid=required(body,'workspace_id'); ws=self.workspace(wid,ctx)
        if ws['frozen']: raise JTError('FROZEN','Workspace is frozen.',409)
        sources=self.sources(ws)
        if not sources: raise JTError('SOURCE_REQUIRED','Add source material first.')
        draft_id=ident('draft',ctx); old=self.repo.get('drafts',draft_id)
        if old:return old
        traces=[]; observations=[]; revision=None
        if body.get('revise_draft_id') is not None:
            if body.get('domain') is not None:
                raise JTError('INVALID_INPUT','Choose either a model revision or an edited draft.')
            prior=self.owned('drafts',body['revise_draft_id'],ctx)
            if (prior['workspace_id']!=wid or prior['draft_id']!=ws.get('draft_id') or prior['base_version']!=ws['version'] or
                    prior['domain']['source_hashes']!={s['source_id']:s['version_hash'] for s in sources}):
                raise JTError('STALE','Open the current unapproved draft before revising it.',409)
            findings=self.draft_input_issues(ws, prior)
            if not findings:raise JTError('INVALID_INPUT','This draft has no flagged input issues to revise.')
            revision={'draft_id':prior['draft_id'],'domain':copy.deepcopy(prior['domain']),'input_review_issues':findings}
        correction = None
        from baseline_recovery import materials as recovery_materials, materials_match
        recovery_id = body.get('repair_baseline_run_id')
        if 'workflow_file' in body:
            if (self.adapter.mode != 'LOCAL_OV' or revision or checkpoint is not None or
                    any(key in body for key in ('domain','guided_edit','repair_baseline_run_id'))):
                raise JTError('INVALID_INPUT','Choose one method for creating the draft.')
            from condition_files import import_draft
            domain = import_draft(body['workflow_file'], sources)
            origin = 'HUMAN_IMPORT'
        elif 'repair_baseline_run_id' in body:
            from baseline_recovery import draft as recovery_draft
            domain = recovery_draft(self, ws, body, ctx)
            sources = recovery_materials(self, ws, domain)
            origin = 'HUMAN_EDIT'
        elif 'guided_edit' in body:
            from guided_edit import prepare
            if not isinstance(body['guided_edit'],dict) or revision or body.get('domain') is not None:
                raise JTError('INVALID_INPUT','Choose one draft correction.')
            prior=self.owned('drafts',required(body,'edit_draft_id'),ctx)
            if prior['workspace_id']==wid and prior.get('repair_baseline_run_id'):
                sources=recovery_materials(self, ws, prior['domain'])
            if (prior['workspace_id']!=wid or prior['draft_id']!=ws.get('draft_id') or prior['base_version']!=ws['version'] or
                    prior['domain']['source_hashes']!={s['source_id']:s['version_hash'] for s in sources}):
                raise JTError('STALE','The draft changed. Reopen the current draft. / 条件案が更新されました。開き直してください。',409)
            domain,correction=prepare(prior,body['guided_edit'],lambda ref:self.source_check(wid,ref),not ws['case_ids'] and not ws['run_ids'])
            recovery_id = prior.get('repair_baseline_run_id')
            revision={'draft_id':prior['draft_id']}
            observations=copy.deepcopy(prior.get('observations',[]))
            origin='HUMAN_EDIT'
        elif body.get('domain') is not None:
            domain=copy.deepcopy(body['domain']); origin='HUMAN_EDIT'
        else:
            extracted=ws.get('extraction')
            if not extracted or extracted['source_hashes']!={s['source_id']:s['version_hash'] for s in sources}:
                raise JTError('EXTRACTION_REQUIRED','Read the current source material before drafting the workflow.',409)
            instructions = sources if instruction_source_ids is None else [
                source for source in sources if source['source_id'] in instruction_source_ids]
            observations=extracted['observations']
            for observation in observations:
                check('Observation',observation)
                for ref in observation['source_refs']: self.source_check(wid,ref)
            if instruction_source_ids is not None:
                observations = [item for item in observations if item['source_refs'] and all(
                    ref['source_id'] in instruction_source_ids for ref in item['source_refs'])]
            domain_id=self.domain(ws)['domain_id'] if ws['version']>=0 else ws['sample'] or ident('workflow',ctx)
            goal = str(body.get('goal') or ws['goal'])[:2000]
            options = {'revision': revision} if revision else {}
            if checkpoint is not None:
                options['checkpoint'] = checkpoint
                if resume_trace_id:
                    options['resume_trace_id'] = resume_trace_id
            if self.adapter.mode == 'LIVE' and not revision:
                from draft_rule_feedback import context, read
                feedback = read(ws, context(ws, goal, sources))
                if feedback:
                    options['rule_feedback'] = feedback
            domain,trace=self.adapter.draft_domain(goal,domain_id,ws['version']+1,instructions,observations,ctx['owner'],ctx['admin'],**options)
            domain=copy.deepcopy(domain)  # Keep the provider answer unchanged in its trace.
            traces.append(trace['trace_id']); origin=self.adapter.mode
            if instruction_source_ids is not None:
                instruction_hashes = {source['source_id']:source['version_hash'] for source in instructions}
                if domain['source_hashes'] != instruction_hashes or any(
                    ref['source_id'] not in instruction_hashes for rule in domain['rules'] for ref in rule['source_refs']
                ):
                    raise JTError('INVALID_EVIDENCE', 'Proposed conditions must cite the selected instruction materials.')
                domain['source_hashes'] = {source['source_id']:source['version_hash'] for source in sources}
        domain['version']=ws['version']+1
        for rule in domain['rules']: rule['approved_by']=None
        try:
            validate_domain(domain,lambda ref:self.source_check(wid,ref))
            if domain['source_hashes']!={s['source_id']:s['version_hash'] for s in sources}: raise JTError('INVALID_EVIDENCE','The proposed workflow must identify every current source version.')
            if ws['version']>=0 and domain['domain_id']!=self.domain(ws)['domain_id']:raise JTError('INVALID_INPUT','Workflow ID is immutable.')
        except JTError as error:
            shape_issue = getattr(error, 'rule_shape_issue', None)
            if traces and origin == 'LIVE' and shape_issue:
                # The user supplied source material, while the model authored the defective draft.
                from draft_rule_feedback import context, record
                goal = str(body.get('goal') or ws['goal'])[:2000]
                if not revision:
                    record(self, ws, context(ws, goal, sources), trace, shape_issue, error.rejected_rule_id, error.rejected_action_id, domain)
                failure = JTError('MODEL_DRAFT_RULE_INVALID',
                    'The AI draft contains a rule without a declared action or supported condition. '
                    'The draft was discarded. You can generate a new draft from the saved materials.', 422, True)
                failure.trace = trace
                failure.validation = {'stage':'workflow_validation','path':'domain.rules','reason':shape_issue}
                raise failure from error
            if traces:
                error.trace=trace
                error.validation={'stage':'workflow_validation','path':'domain'}
            raise
        input_record_refs = self.input_record_refs(ws, domain, instruction_source_ids)
        draft={'draft_id':draft_id,'workspace_id':wid,'base_version':ws['version'],'domain':domain,'observations':observations,'origin':origin,'trace_ids':traces,
               'input_record_refs':input_record_refs, 'input_review_issues':input_issues(domain, input_record_refs),'revision_of':revision['draft_id'] if revision else None}
        if self.adapter.mode == 'LOCAL_OV':
            from draft_condition_review import issues
            draft['condition_review_issues'] = issues(domain)
        if instruction_source_ids is not None:
            draft['instruction_source_ids'] = instruction_source_ids
        from action_completion import nonprogress
        draft['check_action_completion']=True
        draft['action_completion_issues']=nonprogress(domain)
        if recovery_id:
            draft['repair_baseline_run_id'] = recovery_id
        if origin in ('LIVE','LOCAL_OV','HUMAN_IMPORT') or (correction and prior.get('review_dispositions')):
            draft['review_dispositions']=True
        if correction:
            corrections=dict(prior.get('guided_corrections',{}))
            corrections[correction['field_id']]=correction
            draft['guided_corrections']=corrections
        wk,dk=('workspaces',wid),('drafts',draft_id)
        file_sources = {('sources',wid+'-'+s['source_id']):s['version_hash'] for s in sources} if origin == 'HUMAN_IMPORT' else {}
        def commit(values):
            if origin == 'HUMAN_IMPORT' and (
                    values[wk]['frozen'] or values[wk].get('draft_id') != ws.get('draft_id') or
                    set(values[wk]['source_ids']) != set(domain['source_hashes']) or
                    any(not values[key] or values[key]['version_hash'] != hashed for key,hashed in file_sources.items())):
                raise JTError('VERSION_CONFLICT','The workspace changed. Reopen the current materials.',409)
            if recovery_id and (values[wk].get('draft_id') != ws.get('draft_id') or values[wk]['frozen'] or
                    values[wk]['status'] != 'READY' or not materials_match(values[wk],domain,recovery_id)):
                raise JTError('VERSION_CONFLICT','The workspace changed. Reopen the saved test.',409)
            if correction and (values[wk].get('frozen') or not materials_match(values[wk],domain,recovery_id) or
                    (correction['kind'] in ('compare','add') and (values[wk]['case_ids'] or values[wk]['run_ids']))):
                raise JTError('VERSION_CONFLICT','The sources or cases changed. Reopen the draft. / 資料または案件が更新されました。開き直してください。',409)
            if values[wk]['version']!=ws['version']:raise JTError('VERSION_CONFLICT','The workflow changed; reopen it.',409)
            if revision and values[wk].get('draft_id')!=revision['draft_id']:
                raise JTError('VERSION_CONFLICT','Another draft replaced this one. Reopen the latest draft.',409)
            values[wk].pop('model_rule_retry',None)
            if job_commit:
                job_commit[1](values)
            values[dk]=draft;values[wk]['draft_id']=draft_id;values[wk]['shared_trace_ids']+=traces
            return draft
        keys = list(dict.fromkeys([wk, dk, *file_sources, *(job_commit[0] if job_commit else [])]))
        return self.repo.atomic(keys,commit)

    def extract_sources(self,body,ctx):
        wid=required(body,'workspace_id');ws=self.workspace(wid,ctx);sources=self.sources(ws)
        if ws['frozen']:raise JTError('FROZEN','This evaluation is frozen.',409)
        if not sources:raise JTError('SOURCE_REQUIRED','Add source material first.')
        result,trace=self.adapter.extract(sources,ctx['owner'],ctx['admin'])
        for observation in result['observations']:
            check('Observation',observation)
            for ref in observation['source_refs']:self.source_check(wid,ref)
        result.update(source_hashes={s['source_id']:s['version_hash'] for s in sources},trace_id=trace['trace_id'])
        def commit(values):
            values[('workspaces',wid)]['extraction']=result
            values[('workspaces',wid)]['shared_trace_ids'].append(trace['trace_id'])
            return result
        return self.repo.atomic([('workspaces',wid)],commit)

    def approve_domain(self,body,ctx):
        draft=self.owned('drafts',required(body,'draft_id'),ctx);wid=draft['workspace_id'];ws=self.workspace(wid,ctx)
        from action_disposition import verify_approval
        verify_approval(draft)
        self.verify_local_draft_sources(ws, draft)
        from baseline_recovery import materials_match
        repaired_run = self.owned('runs',draft['repair_baseline_run_id'],ctx) if draft.get('repair_baseline_run_id') else None
        base=required(body,'base_version');domain=copy.deepcopy(draft['domain'])
        if input_issues(domain, self.input_record_refs(ws, domain, draft.get('instruction_source_ids'))):
            raise JTError('INVALID_INPUT','Revise the flagged input fields before approving these conditions.')
        if base!=draft['base_version']:raise JTError('VERSION_CONFLICT','The draft is based on a different version.',409)
        domain['version']=base+1
        for rule in domain['rules']:rule['approved_by']='human:'+digest(ctx.get('signing_session', ctx['owner']))[:12]
        validate_domain(domain,lambda ref:self.source_check(wid,ref))
        for cid in ws['case_ids']:validate_case(self.case(wid,cid),domain)
        source_keys=[('sources',wid+'-'+sid) for sid in domain['source_hashes']]
        wk,dk=('workspaces',wid),('domains',wid+'-v'+str(base+1))
        from history import prepared
        hk,record,fix=prepared(self,ws,ctx,body,'workflow_approval',{'domain':domain,**({'repair_baseline_run_id':draft['repair_baseline_run_id']} if draft.get('repair_baseline_run_id') else {}),**({'input_corrections':draft['guided_corrections']} if draft.get('guided_corrections') else {})},[self.source(wid,sid) for sid in domain['source_hashes']])
        def commit(values):
            w=values[wk]
            if w['version']!=base or w.get('draft_id')!=draft['draft_id']:
                raise JTError('VERSION_CONFLICT','This draft is no longer current. Reopen the latest draft.',409)
            if not materials_match(w,domain,repaired_run):
                raise JTError('STALE','The set of work materials changed. Review all current materials and prepare a new draft.',409)
            if w['frozen']:raise JTError('FROZEN','Workspace is frozen.',409)
            for sid,hashed in domain['source_hashes'].items():
                if not values[('sources',wid+'-'+sid)] or values[('sources',wid+'-'+sid)]['version_hash']!=hashed:raise JTError('STALE','Source changed. Draft and review again.',409)
            fix(values)
            values[dk]={'domain':domain,'approved_at':record['recorded_at'],'origin':draft['origin'],'record_id':record['record_id'],'reviewer_name':record['reviewer_name'],'memo':record['memo']}
            if repaired_run:
                repair = {'run_id':repaired_run['run_id'], 'version':base+1, 'case_ids':repaired_run['case_ids']}
                if repaired_run.get('baseline_run_id'):
                    repair['baseline_run_id'] = repaired_run['baseline_run_id']
                    w['comparison_repair'] = repair
                else:
                    w['baseline_repair'] = repair
                values[dk]['repair_baseline_run_id'] = repaired_run['run_id']
            w.update(version=base+1,status='READY',goal=domain['goal'])
            return {'version':base+1,'domain':domain}
        return self.repo.atomic([wk,dk,hk]+source_keys,commit)

    def rollback(self,body,ctx):
        wid=required(body,'workspace_id');ws=self.workspace(wid,ctx)
        if ws['frozen']:raise JTError('FROZEN','Workspace is frozen.',409)
        target=required(body,'target_version');base=required(body,'base_version')
        if type(target) is not int or target<0 or target>ws['version']:raise JTError('INVALID_INPUT','Unknown historical version.')
        domain=copy.deepcopy(self.domain(ws,target));domain['version']=base+1
        self.require_approved_materials(ws, domain)
        if self.adapter.mode == 'LOCAL_OV':
            from draft_condition_review import require_review
            require_review(domain)
        validate_domain(domain,lambda ref:self.source_check(wid,ref))
        wk,dk=('workspaces',wid),('domains',wid+'-v'+str(base+1))
        from history import prepared
        hk,record,fix=prepared(self,ws,ctx,body,'workflow_reuse',{'domain':domain,'reused_version':target},[self.source(wid,sid) for sid in domain['source_hashes']])
        source_keys={('sources',wid+'-'+sid):h for sid,h in domain['source_hashes'].items()}
        def commit(values):
            current=values[wk]
            if current['version']!=base:raise JTError('VERSION_CONFLICT','Reload the current version.',409)
            from baseline_recovery import materials_match
            if (current['status']=='STALE' or not materials_match(current,domain,True) or
                    any(not values[k] or values[k]['version_hash']!=h for k,h in source_keys.items())):
                raise JTError('STALE','Review changed sources before rollback.',409)
            fix(values)
            values[dk]={'domain':domain,'approved_at':record['recorded_at'],'origin':'HUMAN_ROLLBACK','cloned_from':target,'record_id':record['record_id'],'reviewer_name':record['reviewer_name'],'memo':record['memo']}
            current['version']=base+1
            return {'domain':domain,'version':base+1}
        return self.repo.atomic([wk,dk,hk,*source_keys],commit)

    def import_cases(self,body,ctx):
        wid=required(body,'workspace_id');ws=self.workspace(wid,ctx);domain=self.domain(ws)
        if ws['frozen'] or ws['run_ids']:raise JTError('FROZEN','Import cases before the first run. Use a new workspace for another dataset.',409)
        cases=required(body,'cases')
        limit = config.case_limit(self.adapter.mode)
        if not isinstance(cases,list) or not cases:raise JTError('INVALID_INPUT','Import at least one case.')
        if body.get('append') is True:cases=[self.case(wid,cid) for cid in ws['case_ids']]+cases
        if len(cases)>limit:raise JTError('INPUT_TOO_LARGE',f'Maximum {limit} cases.',413)
        if len({c['case_id'] for c in cases})!=len(cases):raise JTError('INVALID_INPUT','Duplicate case ID.')
        for case in cases:validate_case(case,domain)
        labels=body.get('expected',[])
        if labels and not ctx['admin']:raise JTError('ADMIN_REQUIRED','Only the evaluation administrator can import expected labels.',403)
        for item in labels:
            check('Expected',item)
            if item['case_id'] not in {c['case_id'] for c in cases}:raise JTError('INVALID_INPUT','Label has no case.')
        wk=('workspaces',wid);keys=[wk]+[('cases',wid+'-'+c['case_id']) for c in cases]+[('expected',wid+'-'+x['case_id']) for x in labels]
        from history import prepared
        hk,record,fix=prepared(self,ws,ctx,body,'manual_case_change',{'cases':body['cases'],'input_fields':domain['input_fields'],'append':body.get('append') is True},[])
        keys.append(hk)
        def commit(values):
            if values[wk]['run_ids'] or values[wk]['frozen']:raise JTError('FROZEN','Dataset already in use.',409)
            if values[wk]['case_ids']!=ws['case_ids'] or values[wk]['version']!=ws['version']:raise JTError('VERSION_CONFLICT','Cases or conditions changed. Reload before importing.',409)
            for case in cases:values[('cases',wid+'-'+case['case_id'])]=case
            for item in labels:values[('expected',wid+'-'+item['case_id'])]=item
            values[wk]['case_ids']=[c['case_id'] for c in cases]
            fix(values)
            return {'count':len(cases),'dataset_hash':digest(cases)}
        return self.repo.atomic(keys,commit)

    def question(self,body,ctx):
        run_id=body.get('run_id') or required(body,'dev_run_id')
        if body.get('initiation')=='contrast' and (not isinstance(run_id,str) or not run_id):
            raise JTError('INVALID_INPUT','Select a saved practice run.')
        run=self.owned('runs',run_id,ctx);ws=self.workspace(run['workspace_id'],ctx);wid=ws['workspace_id']
        if run['split']!='dev':raise JTError('HOLDOUT_ISOLATION','Teaching uses development cases only.',403)
        if body.get('initiation')=='contrast':
            from contrast_question import open_question
            return open_question(self,body,ctx,run,ws)
        if body.get('initiation')=='expert':
            from expert_question import open_question
            return open_question(self,body,ctx,run,ws)
        if 'initiation' in body and body['initiation']!='ai':
            raise JTError('INVALID_INPUT','Choose an automatic, expert-initiated, or case comparison question.')
        if {'case_ids','question_text','observations','same_expert_confirmed'} & body.keys():
            raise JTError('INVALID_INPUT','Choose expert initiation when selecting cases or entering a question.')
        failures=[]
        for task_id in run['task_ids']:
            task=self.repo.get('tasks',task_id)
            if task['status']=='COMPLETED' and (task['decision']['outcome']=='HOLD' and task.get('score',{}).get('correct') is not True or task.get('score',{}).get('correct') is False):
                case=self.case(wid,task['case_id']);failures.append({'case_id':case['case_id'],'facts':case['facts'],'decision':task['decision']})
        if not failures:raise JTError('NO_TEACHING_CASE','Complete a development run with held or incorrect cases first.',409)
        groups={}
        for failure in failures:
            key=tuple(sorted(failure['decision']['missing_fields']))
            groups.setdefault(key,[]).append(failure)
        # First resolve the condition shared by the largest number of blocked dev cases.
        # A tie prefers actual missing evidence, then a stable field order.
        failures=sorted(groups.values(),key=lambda group:(-len(group),-bool(group[0]['decision']['missing_fields']),group[0]['case_id']))[0]
        question,trace=self.adapter.propose_question(self.domain(ws),failures,self.sources(ws),ctx['owner'],ctx['admin'])
        question['question_id']=ident('question',ctx);check('Question',question)
        if not set(question['affected_dev_case_ids']).issubset({f['case_id'] for f in failures}):raise JTError('HOLDOUT_ISOLATION','Question refers to a case outside the development set.')
        for ref in question['source_refs']:self.source_check(wid,ref)
        doc={'workspace_id':wid,'question':question,'trace_id':trace['trace_id'],'base_version':ws['version']}
        wk,qk=('workspaces',wid),('questions',question['question_id'])
        def commit(values):
            values[qk]=doc
            if question['question_id'] not in values[wk]['question_ids']:values[wk]['question_ids'].append(question['question_id'])
            values[wk]['shared_trace_ids'].append(trace['trace_id'])
            return doc
        return self.repo.atomic([wk,qk],commit)

    def teach(self,body,ctx):
        q=self.owned('questions',required(body,'question_id'),ctx);wid=q['workspace_id'];ws=self.workspace(wid,ctx)
        if ws['frozen']:raise JTError('FROZEN','Teaching is closed after evaluation freeze.',409)
        if ws['approved_count']>=3:raise JTError('TEACHING_LIMIT','This experiment allows at most three expert corrections.',409)
        text=required(body,'human_text')
        if not isinstance(text,str) or not text.strip() or len(text)>6000:raise JTError('INVALID_INPUT','Use 1–6000 characters.')
        if q['base_version']!=ws['version']:raise JTError('VERSION_CONFLICT','Ask a new question against the current version.',409)
        if body.get('base_version',ws['version'])!=ws['version']:raise JTError('VERSION_CONFLICT','The answer refers to an older workflow.',409)
        from contrast_question import saved_evidence
        evidence=saved_evidence(q)
        if evidence:self.repo.atomic(evidence.keys,evidence.check)
        tid=ident('teaching',ctx);sid=ident('human',ctx)
        author = body.get('explanation_author_name', '')
        if not isinstance(author, str) or len(author.strip()) > 120 or any(not (c.isprintable() or c == '　') for c in author):
            raise JTError('INVALID_INPUT', 'Enter an optional explainer name of up to 120 characters.')
        author = author.strip()
        parent_id=body.get('replaces_teaching_id')
        if 'guidance_file' in body and (self.adapter.mode != 'LOCAL_OV' or parent_id is not None):
            raise JTError('INVALID_INPUT','Import guidance as a separate proposal in the local workspace.')
        if parent_id is not None:
            from teaching_revision import withdraw
            existing=withdraw(self,ws,q,parent_id,tid,now())
            if existing:
                if existing['teaching']['human_text']!=text:raise JTError('IDEMPOTENCY_CONFLICT','This operation already identifies a different correction.',409)
                return existing
        metadata,_=inspect_file('expert_answer.txt',text.encode(),'text/plain')
        source={**metadata,'source_id':sid,'workspace_id':wid,'blob_id':digest([wid,sid]),'human':True}
        if parent_id is not None:source['replaces_teaching_id']=parent_id
        if author:
            source['explanation_author_name'] = author
        if 'guidance_file' in body:
            from condition_files import import_guidance, guidance_trace
            result = import_guidance(body['guidance_file'], self.domain(ws), source)
        self.blobs.put(source['blob_id'],text.encode(),'text/plain');self.repo.put('sources',wid+'-'+sid,source)
        if 'guidance_file' in body:
            trace = guidance_trace(self.repo, result, source)
        else:
            result,trace=self.adapter.draft_rules(self.domain(ws),q['question'],text,source,ctx['owner'],ctx['admin'])
        return self.save_teaching(ws,q,text,source,result,trace,ctx)

    def save_teaching(self,ws,q,text,source,result,trace,ctx,recovery=None):
        from teaching_evidence import prepare_rules
        from contrast_question import saved_evidence
        evidence=saved_evidence(q)
        wid=ws['workspace_id'];sid=source['source_id'];tid=ident('teaching',ctx)
        try:
            rules,resolutions=prepare_rules(self,wid,copy.deepcopy(result['rules']))
            for rule in rules:rule['approved_by']=None
            teaching={'teaching_id':tid,'question_id':q['question']['question_id'],'human_text':text,'base_domain_version':ws['version'],'proposed_rules':rules,'approval_state':'DRAFT'}
            check('Teaching',teaching)
            merged=copy.deepcopy(self.domain(ws));merged['source_hashes'][sid]=source['version_hash']
            replaced={r['rule_id'] for r in rules};merged['rules']=[r for r in merged['rules'] if r['rule_id'] not in replaced]+rules
            validate_domain(merged,lambda ref:self.source_check(wid,ref))
        except JTError as error:
            error.trace=trace
            raise
        doc={'workspace_id':wid,'teaching':teaching,'source_id':sid,'trace_id':trace['trace_id'],'created_at':now()}
        if trace.get('mode') == 'HUMAN_IMPORT':
            doc['origin'] = 'HUMAN_IMPORT'
        if result.get('followup_omissions'):
            doc['followup_omissions']=copy.deepcopy(result['followup_omissions'])
        if result.get('application_source_binding'):
            doc['application_source_binding']=copy.deepcopy(result['application_source_binding'])
        if resolutions:doc['citation_resolutions']=resolutions
        if recovery:doc['recovery']=recovery
        wk,tk=('workspaces',wid),('teachings',tid)
        parent_id=source.get('replaces_teaching_id')
        parent_key=('teachings',parent_id) if parent_id is not None else None
        if parent_key:doc['replaces_teaching_id']=parent_id
        def commit(values):
            current=values[wk]
            if evidence:evidence.check(values)
            if current['version']!=ws['version'] or current['frozen'] or current['status']!=ws['status'] or current['approved_count']!=ws['approved_count']:
                raise JTError('VERSION_CONFLICT','The workflow changed while drafting.',409)
            if values[tk]:
                if values[tk].get('trace_id')!=trace['trace_id']:raise JTError('IDEMPOTENCY_CONFLICT','This draft belongs to another answer.',409)
                return values[tk]
            if parent_key:
                parent=values[parent_key]
                if (not parent or not parent.get('review_withdrawn_at') or parent.get('superseded_by') or
                    parent['workspace_id']!=wid or parent['teaching']['question_id']!=q['question']['question_id'] or
                    parent['teaching']['approval_state']!='DRAFT' or parent['teaching']['base_domain_version']!=current['version']):
                    from teaching_revision import stale
                    raise stale()
                parent['superseded_by']=tid
            values[tk]=doc
            if tid not in current['teaching_ids']:current['teaching_ids'].append(tid)
            if trace['trace_id'] not in current['shared_trace_ids']:current['shared_trace_ids'].append(trace['trace_id'])
            return doc
        return self.repo.atomic([wk,tk]+([parent_key] if parent_key else [])+(evidence.keys if evidence else []),commit)

    def approve_teaching(self,tid,body,ctx):
        doc=self.owned('teachings',tid,ctx);wid=doc['workspace_id'];ws=self.workspace(wid,ctx);base=required(body,'base_version')
        if base!=doc['teaching']['base_domain_version']:raise JTError('VERSION_CONFLICT','Teaching base version does not match.',409)
        domain=copy.deepcopy(self.domain(ws,base));rules=copy.deepcopy(doc['teaching']['proposed_rules'])
        if self.adapter.mode == 'LOCAL_OV':
            from draft_condition_review import require_review
            require_review(domain, rules)
        for rule in rules:rule['approved_by']='human:'+digest(ctx.get('signing_session', ctx['owner']))[:12]
        replacements={r['rule_id'] for r in rules};domain['rules']=[r for r in domain['rules'] if r['rule_id'] not in replacements]+rules
        human=self.source(wid,doc['source_id']);domain['source_hashes'][human['source_id']]=human['version_hash'];domain['version']=base+1
        validate_domain(domain,lambda ref:self.source_check(wid,ref))
        wk,tk,dk=('workspaces',wid),('teachings',tid),('domains',wid+'-v'+str(base+1))
        from contrast_question import saved_evidence
        q=self.repo.get('questions',doc['teaching']['question_id'])
        evidence=saved_evidence(q)
        from history import prepared
        hk,record,fix=prepared(self,ws,ctx,body,'teaching_approval',{'domain':domain,**({'handoff_corrections':doc['guided_corrections']} if doc.get('guided_corrections') else {}),'explanation':doc['teaching']['human_text'],'question':q},[self.source(wid,sid) for sid in domain['source_hashes']])
        def commit(values):
            w=values[wk]
            if evidence:evidence.check(values)
            if w['frozen']:raise JTError('FROZEN','Evaluation is frozen.',409)
            if values[tk].get('review_withdrawn_at'):
                from teaching_revision import stale
                raise stale()
            if w['version']!=base or values[tk]['teaching']['approval_state']!='DRAFT':raise JTError('VERSION_CONFLICT','This approval is no longer current.',409)
            if w['status']=='STALE':raise JTError('STALE','Re-approve current sources first.',409)
            fix(values)
            values[dk]={'domain':domain,'approved_at':record['recorded_at'],'origin':doc.get('origin',self.adapter.mode),'teaching_id':tid,'record_id':record['record_id'],'reviewer_name':record['reviewer_name'],'memo':record['memo']}
            values[tk]['record_id']=record['record_id']
            values[tk]['teaching'].update(approval_state='APPROVED',proposed_rules=rules)
            w.update(version=base+1,status='READY',approved_count=w['approved_count']+1);w['human_source_ids'].append(doc['source_id'])
            return {'version':base+1,'domain':domain}
        return self.repo.atomic([wk,tk,dk,hk]+(evidence.keys if evidence else []),commit)

    def freeze(self,body,ctx):
        if not ctx['admin']:raise JTError('ADMIN_REQUIRED','Evaluation freeze requires administrator access.',403)
        wid=required(body,'workspace_id');ws=self.workspace(wid,ctx)
        if ws['status']!='READY' or not ws['approved_count']:raise JTError('NOT_READY','Approve the workflow and at least one expert correction first.',409)
        cases=[self.case(wid,c) for c in ws['case_ids']]
        labels=[self.repo.get('expected',wid+'-'+c['case_id']) for c in cases]
        if any(x is None for x in labels):raise JTError('LABELS_REQUIRED','Expected labels must be frozen before the benchmark.',409)
        frozen={'frozen_at':now(),'dataset_hash':digest(cases),'label_hash':digest(labels),'version':ws['version'],'domain_hash':digest(self.domain(ws)),
                'source_hashes':{s['source_id']:s['version_hash'] for s in self.sources(ws,True)},'model_settings':config.SETTINGS,'code_hash':config.CODE_HASH}
        from history import prepared
        hk,record,fix=prepared(self,ws,ctx,body,'evaluation_lock',frozen,self.sources(ws,True))
        def commit(values):
            current=values[('workspaces',wid)]
            if current['version']!=ws['version'] or current['status']!='READY':raise JTError('VERSION_CONFLICT','Workspace changed.',409)
            if current['frozen']:return current['freeze']
            fix(values)
            current['frozen']=True;current['freeze']=frozen
            frozen.update(record_id=record['record_id'],reviewer_name=record['reviewer_name'],memo=record['memo'])
            return frozen
        return self.repo.atomic([('workspaces',wid),hk],commit)

    def run_inputs(self,body,ctx):
        wid=required(body,'workspace_id');ws=self.workspace(wid,ctx)
        if ws.get('recovery_study') and not ctx.get('_recovery111'):
            raise JTError('CONTROLLED_STUDY','This frozen study is advanced through its bounded controller only.',409)
        if ws['status']!='READY':raise JTError('STALE','Review the workflow and source changes before running.',409)
        if body.get('mode',self.adapter.mode)!=self.adapter.mode:raise JTError('MODE_MISMATCH','Requested mode does not match this deployment. Recorded exports are read-only.',409)
        arm=body.get('arm','C_JT_RULES');split=body.get('split','dev');repeats=body.get('repeats',1)
        if arm not in ARMS or split not in ('dev','holdout') or type(repeats) is not int or not 1<=repeats<=3:raise JTError('INVALID_INPUT','Invalid evaluation options.')
        if ws.get('approval_process') == 'review_then_approve' and arm != 'C_JT_RULES' and not ctx['admin']:
            raise JTError('ADMIN_REQUIRED','Research comparisons require administrator access. Use the approved conditions for this workspace.',403)
        if (split=='holdout' or repeats>1) and not ctx['admin']:raise JTError('ADMIN_REQUIRED','Formal evaluation is reserved for the administrator.',403)
        if split=='holdout' and not ws['frozen']:raise JTError('FREEZE_REQUIRED','Freeze cases, labels, prompts and rules before evaluation.',409)
        if split=='holdout' and (ws['freeze'].get('code_hash')!=config.CODE_HASH or ws['freeze'].get('model_settings')!=config.SETTINGS):
            raise JTError('FROZEN_EXPERIMENT','The frozen experiment uses a different code or model configuration. Saved results remain readable; do not reuse this holdout as a new unseen evaluation.',409)
        version=body.get('approved_version',ws['version'] if arm=='C_JT_RULES' else 0)
        if type(version) is not int or version<0 or version>ws['version'] or ('approved_version' in body and arm!='C_JT_RULES') or (split=='holdout' and version!=ws['version']):
            raise JTError('INVALID_INPUT','Select an existing approved workflow version.')
        approved=self.repo.get('domains',wid+'-v'+str(version))
        if not approved or not approved.get('approved_at') or not approved.get('reviewer_name'):
            raise JTError('APPROVAL_REQUIRED','This workflow version has no recorded human approval.',409)
        domain=approved['domain']
        self.require_approved_materials(ws, domain, allow_earlier_notes=version!=ws['version'])
        validate_domain(domain,lambda ref:self.source_check(wid,ref))
        cases=[self.case(wid,c) for c in ws['case_ids'] if self.case(wid,c)['split']==split]
        from run_capacity import select_cases
        cases=select_cases(self,body,ctx,ws,domain,cases,arm,split)
        if not cases:raise JTError('CASES_REQUIRED','Import cases first.')
        for case in cases:validate_case(case,domain)
        return ws,domain,cases,arm,split,repeats

    def plan_run(self,body,ctx):
        from run_capacity import plan
        return plan(self,body,ctx,self.run_inputs(body,ctx))

    def create_run(self,body,ctx):
        # Repeated successful requests remain readable even after their allowance
        # has been consumed or the workspace has moved to a later version.
        run_id=ident('run',ctx);old=self.repo.get('runs',run_id)
        if old:
            self.workspace(required(body,'workspace_id'),ctx)
            if old['workspace_id']!=body['workspace_id']:
                raise JTError('IDEMPOTENCY_CONFLICT','This request already identifies a different workspace.',409)
            return self.run_view(run_id,ctx)
        from history import actor
        person=actor(body)
        selected=self.run_inputs(body,ctx)
        ws,domain,cases,arm,split,repeats=selected;wid=ws['workspace_id']
        from run_capacity import plan
        capacity=plan(self,body,ctx,selected)
        if not capacity['can_start']:
            raise JTError('RUN_CAPACITY',capacity['message'],429)
        texts=[self.repo.get('teachings',tid)['teaching']['human_text'] for tid in ws['teaching_ids'] if self.repo.get('teachings',tid)['teaching']['approval_state']=='APPROVED']
        # B gets exactly the approved expert text, with its real citation metadata.
        # It still uses the v0 domain, never the approved v1 rule structure.
        sources=([self.source(wid,sid) for sid in domain['source_hashes']] if arm=='C_JT_RULES' else self.sources(ws,human=arm=='B_TEXT_ADDED'))
        if arm=='C_JT_RULES':texts=[]
        task_ids=[];tasks={}
        for repeat in range(1,repeats+1):
            for case in cases:
                task_id='task_'+digest([run_id,arm,case['case_id'],repeat])[:40];task_ids.append(task_id)
                tasks[('tasks',task_id)]={'task_id':task_id,'run_id':run_id,'workspace_id':wid,'case_id':case['case_id'],'arm':arm,'repeat':repeat,
                    'status':'PENDING','lease_token':None,'lease_until':0,'attempts':0,'state':copy.deepcopy(case['initial_state']),'step_index':0,'receipt_ids':[],'trace_ids':[]}
        run={**person,'run_id':run_id,'workspace_id':wid,'domain':domain,'domain_hash':digest(domain),'dataset_hash':digest(cases),'prompt_hash':digest({'settings':config.SETTINGS,'arm':arm}),
             'code_hash':config.CODE_HASH,'mode':self.adapter.mode,'model_settings':config.SETTINGS,'arm':arm,'split':split,'repeats':repeats,'case_ids':[c['case_id'] for c in cases],
             'baseline_run_id':body.get('baseline_run_id'),'task_ids':task_ids,'created_at':now(),'cancelled':False,'active_version':ws['version'],'human_text':'\n\n'.join(texts),'source_ids':[s['source_id'] for s in sources],
             'source_hashes':{s['source_id']:s['version_hash'] for s in (sources if arm=='C_JT_RULES' else self.sources(ws,True))},'evidence_sources_snapshot':copy.deepcopy(sources if arm=='C_JT_RULES' else self.sources(ws,True)),
             'human_inputs':(0 if domain['version']==0 else ws['approved_count']),'shared_trace_ids':([] if arm=='C_JT_RULES' and domain['version']==0 else list(ws['shared_trace_ids']))}
        if 'restart_of_run_id' in body:
            run['restart_of_run_id'] = body['restart_of_run_id']
        if arm == 'C_JT_RULES' and domain['version'] > 0 and (body.get('plan_comparison') or body.get('restart_of_run_id')):
            run['practice_role'] = 'baseline'
        if arm=='C_JT_RULES':
            from approved_execution import PROTOCOL
            run['execution_protocol']=PROTOCOL
        wk,rk=('workspaces',wid),('runs',run_id)
        case_keys=[('cases',wid+'-'+cid) for cid in run['case_ids']]
        def commit(values):
            current=values[wk]
            if current['version']!=ws['version'] or current['status']!='READY':raise JTError('VERSION_CONFLICT','Workflow changed before the run began.',409)
            if current['case_ids']!=ws['case_ids'] or digest([values[key] for key in case_keys])!=run['dataset_hash']:
                raise JTError('VERSION_CONFLICT','The cases changed before the run began. Review the current cases and retry.',409)
            values[rk]=run
            for key,value in tasks.items():values[key]=value
            current['run_ids'].append(run_id)
            return {'run_id':run_id,'total':len(task_ids),'mode':self.adapter.mode}
        return self.repo.atomic([wk,rk,*case_keys,*tasks],commit)

    def step(self,run_id,ctx):
        started=time.monotonic()
        run=self.owned('runs',run_id,ctx);wid=run['workspace_id'];ws=self.workspace(wid,ctx)
        if ws.get('recovery_study') and not ctx.get('_recovery111'):
            raise JTError('CONTROLLED_STUDY','Use the bounded study controller; saved exports remain readable.',409)
        opkey=('step_requests',digest([ctx['owner'],run_id,ctx['operation']]))
        cached=self.repo.get(*opkey)
        if cached and cached.get('receipt_id'):return {'receipt':self.repo.get('receipts',cached['receipt_id']),'duplicate':True}
        if cached and cached.get('done'):return cached['result']
        selected=cached.get('task_id') if cached else None
        if not selected and ws.get('recovery_study') and ctx.get('_recovery111'):
            selected=ctx.get('_recovery_task')
            if selected and selected not in run['task_ids']:
                raise JTError('INVALID_INPUT','Task is outside this run.')
        if not selected:
            for tid in run['task_ids']:
                task=self.repo.get('tasks',tid)
                if task['status']=='PENDING' or task['status']=='LEASED' and task['lease_until']<=time.time():selected=tid;break
        if not selected:return {'done':all(self.repo.get('tasks',tid)['status'] in ('COMPLETED','FAILED','CANCELLED') for tid in run['task_ids'])}
        # A saved run is an immutable experiment, including its implementation.
        # Cached receipts and read-only exports above remain available after upgrades.
        # Do not mark untouched tasks failed or dispatch a call under a new protocol.
        if run['code_hash']!=config.CODE_HASH or run['model_settings']!=config.SETTINGS or run['mode']!=self.adapter.mode:
            raise JTError('RUN_PROTOCOL_CHANGED','This saved run belongs to a different code or model configuration. Its results remain readable. Start a separate development run; do not mix new calls into this experiment.',409)
        wk,rk,tk=('workspaces',wid),('runs',run_id),('tasks',selected)
        lease=uuid.uuid4().hex
        def claim(values):
            w,r,t=values[wk],values[rk],values[tk];request=values[opkey]
            if request and request.get('receipt_id'):return {'cached':request}
            if request and request.get('done'):return {'finished':request['result']}
            # An interrupted request may have been resumed under another operation
            # key after its lease expired. Replay the original step in that case.
            if request and request['step_index'] < t['step_index']:
                receipt_id = t['receipt_ids'][request['step_index']]
                values[opkey] = {'task_id':selected, 'receipt_id':receipt_id, 'done':True}
                return {'cached':values[opkey]}
            if request and t['status'] == 'FAILED':
                result = {'task_id':selected, 'failed':True, 'error':t['error']}
                values[opkey] = {'done':True, 'result':result}
                return {'finished':result}
            if r['cancelled']:raise JTError('CANCELLED','This run was cancelled.',409)
            if w['status']!='READY' or w['version']!=r['active_version']:raise JTError('STALE','The workflow changed. Start a fresh run.',409)
            if t['status'] in ('COMPLETED','FAILED','CANCELLED'):return {'finished':{'done':True,'task_id':selected}}
            if t['status']=='LEASED' and t['lease_until']>time.time():raise JTError('BUSY','This case is still running. Resume after the lease expires.',409,True)
            w['leases']={k:v for k,v in w['leases'].items() if v>time.time() and k!=selected}
            if len(w['leases'])>=2:raise JTError('BUSY','Two cases are running. Wait for one to finish.',429,True)
            if t['attempts']>=2 and t['status']=='LEASED':
                t.update(status='FAILED',error={'code':'INTERRUPTED','message':'Two interrupted leases; preserved as a failed case.'})
                values[opkey]={'done':True,'result':{'task_id':selected,'failed':True}}
                return {'finished':values[opkey]['result']}
            t.update(status='LEASED',lease_token=lease,lease_until=time.time()+180,attempts=t['attempts']+1)
            w['leases'][selected]=t['lease_until'];values[opkey]={'task_id':selected,'step_index':t['step_index']}
            return {'task':copy.deepcopy(t)}
        claimed=self.repo.atomic([wk,rk,tk,opkey],claim)
        if 'cached' in claimed:return {'receipt':self.repo.get('receipts',claimed['cached']['receipt_id']),'duplicate':True}
        if 'finished' in claimed:return claimed['finished']
        task=claimed['task'];case=self.case(wid,task['case_id']);trace=None
        try:
            sources=[self.source(wid,sid) for sid in run['source_ids']]
            origin='MODEL'
            if run['arm']=='C_JT_RULES':
                from approved_execution import decision as approved_decision, PROTOCOL
                if run.get('execution_protocol')!=PROTOCOL:
                    raise JTError('RUN_PROTOCOL_CHANGED','Start a separate approved-workflow execution.',409)
                self.require_approved_materials(ws, run['domain'],
                                                allow_earlier_notes=run['domain']['version']!=ws['version'])
                validate_domain(run['domain'],lambda ref:self.source_check(wid,ref))
                raw=approved_decision(run['domain'],case,task['state'])
                origin='APPROVED_RULE' if raw['rule_ids'] else 'APPROVED_RULE_DEFAULT'
                trace={'trace_id':'trace_'+uuid.uuid4().hex,'mode':'RULE_ENGINE','purpose':'approved_rule_execution',
                    'settings':{'engine':PROTOCOL,'code_hash':config.CODE_HASH},
                    'source_hashes':copy.deepcopy(run['domain']['source_hashes']),
                    'payload':{'case':copy.deepcopy(case),'state':copy.deepcopy(task['state']),'approved_version':run['domain']['version']},
                    'attempts':[],'elapsed_ms':round((time.monotonic()-started)*1000),'result':copy.deepcopy(raw)}
                self.repo.put('traces',trace['trace_id'],trace)
            else:
                raw,trace=self.adapter.decide(run['domain'],case,task['state'],run['arm'],run['human_text'],sources,ctx['owner'],ctx['admin'])
            for ref in raw['source_refs']:self.source_check(wid,ref)
            decision,after,terminal=execute(run['domain'],case,task['state'],raw,run['arm']=='C_JT_RULES')
            progress_keys = []
            if not terminal:
                if run['arm'] == 'C_JT_RULES':
                    fields = decision_fields(run['domain'])
                    # The task identifies a fixed case, repeat, and approved domain.
                    # Small separate records allow constant-size lookups per step.
                    progress_keys = [('decision_states', selected + '-' + state_key(fields, case, state))
                                     for state in (task['state'], after)]
                elif task['step_index'] >= 7:
                    raise JTError('STEP_LIMIT', 'The model comparison reached its eight-step limit.', 422)
            expected=self.repo.get('expected',wid+'-'+case['case_id'])
            result_score=score(case,decision,after,expected,terminal)
            rid='receipt_'+digest([run_id,run['arm'],case['case_id'],task['repeat'],task['step_index']])[:40]
            receipt={'receipt_id':rid,'run_id':run_id,'case_id':case['case_id'],'task_id':selected,'action_id':decision['action_id'],'rule_ids':decision['rule_ids'],
                     'before_state':task['state'],'after_state':after,'domain_hash':run['domain_hash'],'case_hash':digest(case),'committed_at':now()}
            check('Receipt',receipt);receipt_key=('receipts',rid)
            def commit(values):
                t,w=values[tk],values[wk]
                if time.monotonic()-started>135:raise JTError('APP_DEADLINE','The application call window expired. No operation was committed.',503,True)
                if t['lease_token']!=lease or t['lease_until']<=time.time():raise JTError('LEASE_LOST','A later worker owns this case. Refresh the run.',409)
                if w['status']!='READY' or w['version']!=run['active_version']:raise JTError('STALE','Workflow changed during the model call. No operation was committed.',409)
                if progress_keys:
                    before_key, after_key = progress_keys
                    step_number = t['step_index'] + 1
                    if before_key == after_key or values[after_key] is not None:
                        first_step = step_number if before_key == after_key else values[after_key]['step']
                        error = {'code':'DECISION_CYCLE', 'message':CYCLE_MESSAGE, 'action_id':decision['action_id'],
                                 'rule_ids':decision['rule_ids'], 'first_step':first_step, 'attempted_step':step_number}
                        t.update(status='FAILED', error=error, lease_token=None, lease_until=0, attempts=0,
                                 score=score(case, {}, t['state'], expected, False))
                        t['trace_ids'].append(trace['trace_id'])
                        w['leases'].pop(selected, None)
                        result = {'task_id':selected, 'failed':True, 'error':error}
                        values[opkey] = {'done':True, 'result':result}
                        return result
                    values[before_key] = {'step':step_number}
                values[receipt_key]=receipt;t.update(state=after,decision=decision,raw_decision=raw,decision_origin=origin,score=result_score,
                    status='COMPLETED' if terminal else 'CANCELLED' if values[rk]['cancelled'] else 'PENDING',step_index=t['step_index']+1,lease_token=None,lease_until=0,attempts=0)
                t['receipt_ids'].append(rid);t['trace_ids'].append(trace['trace_id']);w['leases'].pop(selected,None)
                values[opkey]={'task_id':selected,'receipt_id':rid,'done':True}
                return {'receipt':receipt,'decision':decision,'score':result_score,'terminal':terminal}
            return self.repo.atomic([wk,rk,tk,receipt_key,opkey] + progress_keys,commit)
        except Exception as error:
            if not isinstance(error,JTError):error=JTError('INTERNAL_ERROR','This case could not complete. Use the saved run ID to resume.',500)
            trace=trace or getattr(error,'trace',None)
            # Load expected outside transactions; no model call is made on a failed task replay.
            expected=self.repo.get('expected',wid+'-'+case['case_id'])
            def fail_atomic(values):
                t=values[tk]
                if t['lease_token']!=lease:return
                t.update(status='FAILED',lease_token=None,lease_until=0,error={'code':error.code,'message':error.message},score=score(case,{},t['state'],expected,False))
                if trace:t['trace_ids'].append(trace['trace_id'])
                values[wk]['leases'].pop(selected,None);values[opkey]={'done':True,'result':{'task_id':selected,'failed':True,'error':t['error']}}
            self.repo.atomic([wk,tk,opkey],fail_atomic)
            return {'task_id':selected,'failed':True,'error':{'code':error.code,'message':error.message}}

    def cancel(self,run_id,ctx):
        run=self.owned('runs',run_id,ctx)
        rk=('runs',run_id);keys=[rk]+[('tasks',tid) for tid in run['task_ids']]
        def commit(values):
            values[rk]['cancelled']=True
            for tid in run['task_ids']:
                if values[('tasks',tid)]['status']=='PENDING':values[('tasks',tid)]['status']='CANCELLED'
            return {'cancelled':True,'in_flight':'An already leased case may finish once; no new case will start.'}
        return self.repo.atomic(keys,commit)

    def run_view(self,run_id,ctx,export=False):
        run=self.owned('runs',run_id,ctx);ws=self.workspace(run['workspace_id'],ctx)
        tasks=[self.repo.get('tasks',tid) for tid in run['task_ids']]
        counts={s:sum(t['status']==s for t in tasks) for s in ('PENDING','LEASED','COMPLETED','FAILED','CANCELLED')}
        n=len(tasks);labelled=all(self.repo.get('expected',run['workspace_id']+'-'+t['case_id']) is not None for t in tasks)
        historical_version=ws['version']!=run['domain']['version']
        metrics={'total':n,'unique_cases':len(run['case_ids']),'repeats':run['repeats'],'counts':counts,
                 'correct_completion_rate':sum(bool(t.get('score',{}).get('correct_completion')) for t in tasks)/n if labelled else None,
                 'correct_decision_rate':sum(bool(t.get('score',{}).get('correct')) for t in tasks)/n if labelled else None,
                 'critical_errors':sum(bool(t.get('score',{}).get('critical_error')) for t in tasks) if labelled else None,
                 'holds':sum(t.get('decision',{}).get('outcome')=='HOLD' for t in tasks),'human_inputs':run['human_inputs'],
                 'complete':not(counts['PENDING']+counts['LEASED']),'result_kind':'SIMULATION' if run['mode']=='MOCK' else 'MEASURED',
                 'stale':ws['status']=='STALE' or not self.matches_approved_materials(
                     ws, run['source_hashes'], allow_earlier_notes=historical_version),
                 'historical_rule_version':historical_version}
        trace_ids=[i for t in tasks for i in t['trace_ids']]
        traces=[record for i in trace_ids if (record:=self.repo.get('traces',i)) is not None]
        if len(traces)!=len(trace_ids): metrics['missing_trace_count']=len(trace_ids)-len(traces)
        metrics['cost_usd']=sum(a.get('cost_usd',0) for trace in traces for a in trace.get('attempts',[]))
        metrics['latency_ms']=sum(trace.get('elapsed_ms',0) for trace in traces)
        value={'run':{k:v for k,v in run.items() if k not in ('human_text','task_ids','shared_trace_ids')},'tasks':[{k:v for k,v in t.items() if k not in ('lease_token',)} for t in tasks],'metrics':metrics}
        # Reuse traces already loaded for metrics. Bind the displayed facts to the
        # particular task/repeat and its saved decision, even for historical runs.
        traces_by_id = {trace['trace_id']: trace for trace in traces}
        from contrast_question import trial_decision
        for task in value['tasks']:
            if task['status'] != 'COMPLETED' or not task['receipt_ids'] or not task['trace_ids']:
                continue
            trace = traces_by_id.get(task['trace_ids'][-1], {})
            recorded_case = trace.get('payload', {}).get('case') or {}
            if recorded_case.get('case_id') == task['case_id'] and isinstance(recorded_case.get('facts'), dict):
                task['recorded_facts'] = recorded_case['facts']
            if run['arm']=='C_JT_RULES' and run['split']=='dev':
                first = traces_by_id.get(task['trace_ids'][0], {})
                if first.get('purpose')=='approved_rule_execution' and first.get('result',{}).get('case_id')==task['case_id']:
                    decision = first['result']
                    if initial := trial_decision(run['domain'],decision.get('action_id'),decision.get('outcome')):
                        task['first_decision'] = initial
        if export:
            value.update(export_version='1.0',exported_at=now(),receipts=[self.repo.get('receipts',rid) for t in tasks for rid in t['receipt_ids']],
                traces=traces,shared_preparation_traces=[self.repo.get('traces',i) for i in run['shared_trace_ids']],
                frozen_evaluation=ws.get('freeze'),source_metadata=copy.deepcopy(run.get('evidence_sources_snapshot',self.sources(ws,True))),
                caveat='MOCK is synthetic and cannot support performance claims.' if run['mode']=='MOCK' else 'Results apply only to this frozen sample; no award or generalization is guaranteed.')
            from case_intake import case_evidence
            evidence=case_evidence(self,run['workspace_id'],run['case_ids'])
            if evidence:value['case_evidence']=evidence
        return value
