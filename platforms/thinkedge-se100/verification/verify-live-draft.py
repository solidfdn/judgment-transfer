"""Run the SE100's actual local model in an isolated store; publish fixture-only diagnostics."""
import argparse
import fcntl
import hashlib
import io
import json
import os
import re
import sys
import tempfile
import time
from grade_draft import score_originals
from device_resume import attach, recorded
from pathlib import Path
from uuid import uuid4

RELEASE = '1.0.98-se100.33'
RELEASE_HASH = 'bbee02e7c9b441efc5d9fed1ad11ba7fe7b8378cf1e88139500311de1dbab3a2'
PROTOCOL = 'SE100_33_DEVICE_ORIGINAL_CASES_V1'
POLICY_HASH = '8f1a28de183aebad5e19d97bcfab8b67366b30c61b9394db1a553fe3491e415b'
FIXTURE_HASHES = {
    'domain_v0.json': '536e75585b3365d2bb8a619055974072eef99c23272c35d03cac639bf1437ad8',
    'cases.json': '018c311e34f1a30a958937ace6114e42d007015e3a1c9d4cb6b1cfcea438e10c',
    'booking_only.json': '5bb79dad2e06e7cc3c782d52ce1b200e17e05ceb2a02eb055a8ea68e559ad806',
}
GOAL = '宿泊費精算の書類確認'
BASELINE = {
    'baseline_seconds': 1854, 'baseline_stages': 29, 'baseline_rules': 27,
    'baseline_field_comparison_rules': 13, 'baseline_explicit_hold_rules': 23,
}
DETAIL_LIMIT = 4 * 1024 * 1024


class CheckError(Exception):
    def __init__(self, message, code='VERIFY_ASSERTION', stage=None):
        super().__init__(message)
        self.code = code
        self.stage = stage


def require(condition, message, code='VERIFY_ASSERTION'):
    if not condition:
        raise CheckError(message, code)


def read_fixture(folder, filename):
    data = (folder / filename).read_bytes()
    require(hashlib.sha256(data).hexdigest() == FIXTURE_HASHES[filename],
            'The benchmark input fingerprint differs: ' + filename, 'FIXTURE_MISMATCH')
    return json.loads(data)


def atomic_json(path, value, limit=None):
    data = json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(',', ':')).encode()
    if limit is not None and len(data) > limit:
        raise CheckError('The fixture evidence exceeds the configured size.', 'EVIDENCE_TOO_LARGE')
    with tempfile.NamedTemporaryFile('wb', dir=path.parent, delete=False) as f:
        temporary = Path(f.name)
        try:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        except BaseException:
            temporary.unlink(missing_ok=True)
            raise
    try:
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


class Receipt:
    def __init__(self, install, enabled, directory=None):
        self.lock = None
        self.directory = None
        self.value = {'run_id': uuid4().hex, 'started_at': int(time.time()), 'stage': 'preflight',
                      'policy_hash': POLICY_HASH, 'code_hash': (install/'CODE_HASH').read_text().strip(), **BASELINE}
        self.detail = {'schema': 1, 'synthetic_only': True, 'policy_hash': POLICY_HASH,
                       'code_hash': self.value['code_hash'], 'run_id': self.value['run_id'], 'draft': None,
                       'traces': [], 'cases': [], 'field_bindings': {}, 'unbound_fields': [], 'summary': {}, 'error': None}
        self.raw = {}
        if enabled:
            directory = directory or Path.home()/'.local/state/jt-se100-verification'
            directory.mkdir(mode=0o700, parents=True, exist_ok=True)
            self.lock = (directory/'check.lock').open('ab')
            try:
                fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as exc:
                self.lock.close()
                raise CheckError('A verification is already running on this device.', 'CHECK_BUSY') from exc
            self.directory = directory

    def previous(self):
        if self.directory is None:
            return None
        try:
            prior = json.loads((self.directory/'latest.json').read_text())
            rid = prior['run_id']
            if (prior.get('status') not in ('PASS', 'FAIL') or prior.get('draft_save') != 'PASS'
                    or prior.get('policy_hash') != POLICY_HASH or prior.get('code_hash') != self.value['code_hash']
                    or prior.get('details_available') is not True or not re.fullmatch('[0-9a-f]{32}', rid)):
                return None
            detail = json.loads((self.directory/('detail-'+rid+'.json')).read_text())
            identifiers = ('run_id', 'code_hash', 'policy_hash')
            if (all(detail.get(k) == prior.get(k) for k in identifiers) and detail.get('schema') == 1
                    and detail.get('synthetic_only') is True and detail.get('summary',{}).get('verification_protocol') == PROTOCOL
                    and detail.get('summary',{}).get('semantic_cases') == 6
                    and detail.get('summary',{}).get('fresh_ai_quality') in ('PASS','FAIL')):
                return prior if prior.get('fresh_ai_quality')=='PASS' else None
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            pass
        return None

    def write(self, status, stage, **fields):
        self.value.update(status=status, stage=stage, updated_at=int(time.time()), **fields)
        if self.directory:
            atomic_json(self.directory/'latest.json', self.value)

    def finish(self, status, stage, **fields):
        self.detail['summary'] = {**BASELINE, **fields}
        if self.directory:
            rid = self.value['run_id']
            if self.raw:
                atomic_json(self.directory/('raw-'+rid+'.json'), self.raw)
            atomic_json(self.directory/('detail-'+rid+'.json'), self.detail, DETAIL_LIMIT)
        self.write(status, stage, details_available=self.directory is not None, **fields)

    def close(self):
        if self.lock is not None:
            self.lock.close()


def collect_state(directory, receipt):
    """The caller owns a fresh TemporaryDirectory; only project fields from its synthetic run."""
    datafile = Path(directory)/'state.json'
    if not datafile.is_file():
        return
    records = json.loads(datafile.read_bytes())
    traces = [v for key, v in records.items() if key.startswith('traces/') and v.get('mode')=='LOCAL_OV']
    drafts = [v for key, v in records.items() if key.startswith('drafts/') and v.get('origin')=='LOCAL_OV']
    selected = [{k: d[k] for k in ('domain', 'origin', 'base_version') if k in d} for d in drafts]
    if selected:
        receipt.detail['draft'] = selected[-1]
    trace_keys = ('trace_id', 'mode', 'purpose', 'settings', 'prompt_hash', 'attempts', 'result', 'source_checkpoint',
                  'error', 'elapsed_ms', 'output_diagnostics', 'stage_trace_ids')
    receipt.raw = {'run_id': receipt.value['run_id'], 'policy_hash': POLICY_HASH,
                   'drafts': selected, 'traces': [{k: t[k] for k in trace_keys if k in t} for t in traces]}
    brief = []
    for t in traces:
        settings = t.get('settings', {})
        diag = t.get('output_diagnostics') or {}
        brief.append({
            'trace_id': t['trace_id'], 'purpose': t['purpose'],
            'settings': {k:settings[k] for k in ('method','device','max_new_tokens') if k in settings},
            'attempts': [{k:step[k] for k in ('status','elapsed_ms','output_chars') if k in step} for step in t.get('attempts',[])],
            'diagnostic_stage': diag.get('stage'), 'error_position': diag.get('error_position'),
            'diagnostic_message': diag.get('message'), 'source_checkpoint': t.get('source_checkpoint'),
            'elapsed_ms': t.get('elapsed_ms')})
    receipt.detail['traces'] = brief


def check(install, directory, receipt):
    sys.path.insert(0, str(install / 'app'))
    package_hash = (install / 'CODE_HASH').read_text().strip()
    version = (install / 'VERSION').read_text().strip()
    require((version, package_hash) == (RELEASE, RELEASE_HASH),
            'The installed application must match the published .33 build.', 'VERSION_MISMATCH')
    fixture = install / 'app/fixtures/expense_review_usd139'
    policy = (fixture/'source_sop.txt').read_bytes()
    require(hashlib.sha256(policy).hexdigest() == POLICY_HASH, 'Unexpected source policy hash.', 'FIXTURE_MISMATCH')
    os.environ.update(JT_MODE='LOCAL_OV', JT_STORE='local', JT_DATA=directory, JT_BUCKET='', JT_CODE_HASH=package_hash)
    from main import app
    from adapters.local_ov import LocalModel
    from storage.repository import LocalRepository
    service = app.extensions['jt']
    require(isinstance(service.repo, LocalRepository) and service.repo.directory.resolve()==Path(directory).resolve(),
            'An isolated local store is required.', 'ISOLATION_REQUIRED')
    require(isinstance(service.adapter.processor, LocalModel) and service.adapter.processor.ready,
            'The local OpenVINO model is unavailable.', 'MODEL_UNAVAILABLE')
    # Historical outputs are replayed in the independent migration test. This
    # acceptance uses the normal current-model path for the policy and all cases.
    counts = attach(service.adapter,{})
    print('Cold verification. No prior inference output is reused.',flush=True)
    client = app.test_client()
    start = time.monotonic()

    def request(path, body=None, form=None):
        headers = {'X-JT-Language':'ja'}
        if body is None and form is None:
            response = client.get('/api/v1'+path, headers=headers)
        else:
            headers.update({'X-CSRF-Token':client.get('/api/v1/session').get_json()['csrf'],
                            'Idempotency-Key':uuid4().hex})
            payload = {'json':body} if form is None else {'data':form}
            response = client.post('/api/v1'+path, headers=headers, **payload)
        result = response.get_json()
        if response.status_code not in (200, 202):
            err = (result or {}).get('error', {})
            raise CheckError(f'API returned HTTP {response.status_code}. ' + str(err.get('message','')),
                             str(err.get('code','API_ERROR')))
        return result

    def wait(label, read):
        previous = ()
        while True:
            job = read()
            require(isinstance(job, dict), label+' job missing')
            state = (job['status'], job.get('completed'), job.get('total'),
                     job.get('reviewed_passages'), job.get('total_passages'))
            if state != previous:
                progress = {key:job[key] for key in ('completed','total','reviewed_passages','total_passages')
                            if type(job.get(key)) is int}
                receipt.write('RUNNING', label, elapsed_seconds=round(time.monotonic()-start), **counts, **progress)
                readable = job['status']
                if 'reviewed_passages' in progress:
                    readable += f" | policy passages {job['reviewed_passages']}/{job['total_passages']}"
                if 'completed' in progress:
                    readable += f" | completed inference steps {job['completed']}"
                print(f'{label}: {readable} ({time.monotonic()-start:.0f}s)', flush=True)
                previous = state
            if job['status'] == 'completed':
                return job
            if job['status'] not in ('running', 'queued', 'retrying'):
                err = job.get('error') or {}
                raise CheckError(str(err.get('message') or 'Isolated job ended with status '+job['status']),
                                 str(err.get('code') or 'JOB_FAILED'), err.get('stage') or label)
            time.sleep(2)

    try:
        health = request('/health')
        require((health['package_version'],health['code_hash'],health['mode'])==(version,package_hash,'LOCAL_OV'),
                'Installed version, code hash and runtime mode must match.')
        print('Checking', version, 'with a fresh local workspace.', flush=True)
        wid = request('/workspaces', {'goal':GOAL})['workspace_id']
        source = request('/sources', form={'workspace_id':wid,'file':(io.BytesIO(policy),'00_宿泊費精算_確認ルール.txt')})
        sid = source['source_id']
        require(source['version_hash'] == POLICY_HASH, 'Uploaded source fingerprint differs.')
        receipt.write('RUNNING','review')
        review = request('/requirements/review-jobs', {'workspace_id':wid,'goal':GOAL})
        wait('review', lambda: request('/requirements/review-jobs/'+review['job_id']))
        route = '/workspaces/'+wid+'/draft-job'
        receipt.write('RUNNING','draft')
        posted = request(route, {'instruction_source_ids':[sid]})
        job = wait('draft', lambda: request(route)['job'])
        require(job.get('reviewed_passages')==job.get('total_passages')==len(policy.decode().splitlines()),
                'The recorded coverage differs from the fixed policy passage count.', 'COVERAGE_INCOMPLETE')
        receipt.write('RUNNING','verify')
        view = request('/workspaces/'+wid)
        draft = view['draft']
        disk = LocalRepository(directory)
        require(job['id']==posted['id'] and job['draft_id']==draft['draft_id'] and
                job['completed']==job['total'] and job['completed']>0, 'Incomplete or unrelated draft job.')
        require(draft['origin']=='LOCAL_OV' and view['version']==-1 and draft['base_version']==-1 and
                draft['instruction_source_ids']==[sid], 'Origin, source selection or approval status differs.')
        require(disk.get('drafts',draft['draft_id'])['domain']==draft['domain'] and
                disk.get('workspaces',wid)['draft_id']==draft['draft_id'], 'New draft was not persisted.')
        rules = draft['domain']['rules']
        require(rules and all(rule['approved_by'] is None and rule['source_refs'] for rule in rules),
                'Missing rules, missing citations, or approved rules in an initial draft.')
        for rule in rules:
            for ref in rule['source_refs']:
                require(ref['source_id']==sid and ref['version_hash']==POLICY_HASH and ref['quote'],
                        'Rule points outside the uploaded policy.')
                service.source_check(wid,ref)
        traces = [disk.get('traces', tid) for tid in draft['trace_ids']]
        children = [disk.get('traces', tid) for trace in traces if trace and
                    trace.get('settings',{}).get('method')=='sectional' for tid in trace['stage_trace_ids']]
        successful = [trace for trace in children if trace and trace.get('mode')=='LOCAL_OV' and
                      trace.get('settings',{}).get('device')=='CPU' and any(
                          step.get('status') in ('SUCCEEDED','REUSED_VALID') for step in trace.get('attempts',[]))]
        require({'draft_catalog','draft_rules_section'} <= {trace['purpose'] for trace in successful},
                'Missing verified device output from catalog or rule inference.')
        elapsed = round(time.monotonic()-start)  # Same stopping point and timer start as the .26 run.
        actions = {a['action_id']:a['disposition'] for a in draft['domain']['actions']}
        summary = {
            'elapsed_seconds':elapsed, 'inferences':sum(not t.get('source_checkpoint') for t in successful),
            'stage_count':job['completed'], 'rules':len(rules),
            'reviewed_passages':job['reviewed_passages'], 'total_passages':job['total_passages'],
            'timing':('RESUMED' if counts['reused_outputs'] else
                      'FASTER' if elapsed < BASELINE['baseline_seconds'] else
                      'SLOWER' if elapsed > BASELINE['baseline_seconds'] else 'UNCHANGED'),
            'field_comparison_rules':sum(any('rhs_field_id' in c for group in ('all','any')
                                               for c in rule['when'][group]) for rule in rules),
            'explicit_hold_rules':sum(actions[r['action_id']]=='HOLD' for r in rules),
            'priority_zero_holds':sum(r['priority']==0 and actions[r['action_id']]=='HOLD' for r in rules),
            'input_issues':len(draft.get('input_review_issues',[])), 'action_issues':len(draft.get('action_completion_issues',[])),
            'draft_save':'PASS',
        }
        summary['grounding_method']=next((t.get('settings',{}).get('grounding_method') for t in traces if t and t.get('settings',{}).get('grounding_method')), 'model_sections')
        summary['source_bindings']=next(((t.get('result') or {}).get('bindings') for t in children if t and t.get('settings',{}).get('method')=='source_comparisons'),None)
        receipt.value.update(summary)
        issues = draft.get('condition_review_issues')
        require(isinstance(issues, list), 'No condition review was recorded.', 'CONDITION_REVIEW_MISSING')
        summary['verification_protocol'] = PROTOCOL
        summary['condition_review_issues'] = [{k:item[k] for k in ('rule_id','code','field_ids')} for item in issues]
        read_start = time.monotonic()
        summary.update(score_originals(service, draft['domain'], fixture, receipt, read_fixture, require))
        summary['case_read_seconds'] = round(time.monotonic() - read_start)
        require(counts['reused_outputs']==0 and counts['new_inferences']>0,'Cold device inference required.','COLD_INFERENCE_REQUIRED')
        acceptable = (summary['semantic_cases'] == summary['semantic_matched'] == 6 and
                      not issues and not summary['input_issues'] and not summary['action_issues'])
        summary['fresh_ai_quality'] = 'PASS' if acceptable else 'FAIL'
    finally:
        try:
            app.extensions['jt_review_jobs'].dispatcher.executor.shutdown(wait=True)
            service.adapter.processor.stop()
        finally:
            collect_state(directory, receipt)
            receipt.value.update(counts)
    attempts = [a for t in receipt.detail['traces'] for a in t['attempts']]
    summary['total_elapsed_seconds'] = round(time.monotonic()-start)
    summary.update(counts)
    new_attempts = [a for a in attempts if a.get('status') not in ('REUSED_VALID','REUSED_REJECTED')]
    summary.update(model_ms=sum(a.get('elapsed_ms') or 0 for a in new_attempts),
                   output_chars=sum(a.get('output_chars') or 0 for a in new_attempts))
    receipt.finish(summary['fresh_ai_quality'], 'verify', **summary)
    print_result(receipt.value)
    return 0 if summary['fresh_ai_quality'] == 'PASS' else 2


def print_result(summary):
    print(json.dumps(summary, ensure_ascii=False), flush=True)
    print('SE100_REAL_DRAFT_SAVE='+summary.get('draft_save','FAIL'), flush=True)
    print('SE100_DEVICE_DRAFT_QUALITY='+summary.get('fresh_ai_quality','ERROR'),flush=True)
    print('SE100_REUSED_OUTPUTS='+str(summary.get('reused_outputs',0)),flush=True)
    print('SE100_NEW_INFERENCES='+str(summary.get('new_inferences',0)),flush=True)
    print('SE100_DRAFT_TIMING='+summary.get('timing','UNMEASURED'), flush=True)
    print('SE100_DRAFT_BEHAVIOR='+summary.get('behavior','INCONCLUSIVE'), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--install', type=Path, default=Path(os.environ.get('JT_SE100_INSTALL_DIR',
                                     Path.home()/'jt-se100-workspace-1.0.98-se100.1')))
    parser.add_argument('--report-dir',type=Path,help='Keep candidate receipts separate from the installed release.')
    parser.add_argument('--report', action='store_true', help='Publish the synthetic fixture result on this device.')
    parser.add_argument('--if-needed', action='store_true', help='Reuse an already finished check for the identical build and fixture.')
    args = parser.parse_args()
    started = time.monotonic()
    receipt = None
    try:
        install = args.install.resolve()
        require((install/'VERSION').read_text().strip() == RELEASE and
                (install/'CODE_HASH').read_text().strip() == RELEASE_HASH,
                'Install the verified .33 release before testing.', 'VERSION_MISMATCH')
        receipt = Receipt(install,args.report,args.report_dir)
        if args.if_needed and (prior:=receipt.previous()):
            print('Reusing completed device verification for this code and fixture.', flush=True)
            print_result(prior)
            return 0 if prior.get('fresh_ai_quality') == 'PASS' else 2
        receipt.write('RUNNING','preflight')
        with tempfile.TemporaryDirectory(prefix='jt-real-draft-') as scratch:
            return check(install, scratch, receipt)
    except (Exception, KeyboardInterrupt) as exc:
        code = getattr(exc,'code',None) or ('INTERRUPTED' if isinstance(exc,KeyboardInterrupt) else 'VERIFY_ERROR')
        stage = (receipt.value['stage'] if receipt else 'preflight')
        fail = {'error_code':str(code)[:64], 'error_stage':str(getattr(exc,'stage',None) or stage)[:64],
                'error_message':' '.join(str(exc).split())[:320] if isinstance(exc,CheckError) else type(exc).__name__,
                'draft_save':(receipt.value.get('draft_save','FAIL') if receipt else 'FAIL')}
        if receipt:
            fail.update({key:receipt.value[key] for key in ('reused_outputs','new_inferences','recovered_parse_outputs')
                         if key in receipt.value})
            receipt.detail['error'] = {'code':fail['error_code'], 'stage':fail['error_stage'], 'message':fail['error_message']}
            try:
                receipt.finish('FAIL',stage,elapsed_seconds=round(time.monotonic()-started), **fail)
            except (OSError, ValueError, CheckError):
                receipt.write('FAIL',stage,details_available=False, **fail)
        print(f'{code}: {exc}', file=sys.stderr, flush=True)
        print_result({**(receipt.value if receipt else {}), **fail})
        return 1
    finally:
        if receipt is not None:
            receipt.close()
    return 0


if __name__ == '__main__':
    sys.exit(main())
