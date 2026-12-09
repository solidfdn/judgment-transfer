"""Exercise the offline drafting queue with deterministic model responses."""
import io
import json
import os
import re
import tempfile
import time
from pathlib import Path
from uuid import uuid4

from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

with tempfile.TemporaryDirectory() as temp:
    os.environ['JT_MODE'] = 'LOCAL_OV'
    os.environ['JT_DATA'] = temp
    from core.models import JTError
    from draft_jobs import PREVIOUS_CATALOG_VERSION, SECTIONAL_TRACE_VERSION, TYPED_RULE_PREVIOUS_VERSION, token
    from main import create_app

    def new_app():
        app = create_app(testing=True)
        return app, app.test_client(), app.extensions['jt']

    def api(client, endpoint, body=None, *, form=None, lang='ja'):
        if body is None and form is None:
            return client.get('/api/v1' + endpoint)
        csrf = client.get('/api/v1/session').get_json()['csrf']
        kwargs = {'data':form} if form is not None else {'json':body}
        return client.post('/api/v1' + endpoint, **kwargs, headers={
            'X-CSRF-Token':csrf, 'Idempotency-Key':uuid4().hex, 'X-JT-Language':lang,
        })

    def upload(client, wid, name, data):
        return api(client, '/sources', form={'workspace_id':wid, 'file':(io.BytesIO(data),name)})

    def wait(client, url, wanted, key='job'):
        end = time.monotonic()+8
        while time.monotonic() < end:
            response = api(client, url)
            assert response.status_code == 200, response.get_json()
            value = response.get_json()
            if key:
                value = value[key]
            if value and value.get('total') is not None:
                assert value.get('completed', 0) <= value['total'], value
            if value and value['status'] in wanted:
                return value
            time.sleep(.04)
        raise AssertionError(value)

    def rule_reply(shape, first, last, rows):
        """Encode the same source-grounded rows under the requested wire contract."""
        selected = [row for row in rows if first <= row['p'] <= last]
        if 'r' in shape['properties']:
            maximum = shape['properties']['r']['maxItems']
            return {'r':selected[:maximum]}
        numbered = [str(n) for n in range(first, last+1)]
        assert set(shape['required']) == set(numbered), shape
        result = {number:[] for number in numbered}
        for row in selected:
            result[str(row['p'])].append({key:value for key, value in row.items() if key != 'p'})
        return {number:rules[:2] for number, rules in result.items()}

    app, client, service = new_app()
    material = Path(os.environ['JT_TEST_SOURCE']).read_bytes()
    workspace = api(client, '/workspaces', {'goal':'宿泊費精算の書類確認'}).get_json()
    wid = workspace['workspace_id']
    source = upload(client,wid,'lodging.txt',material).get_json()
    ws = service.repo.get('workspaces', wid)
    ws['extraction'] = {'source_hashes':{source['source_id']:source['version_hash']},
                        'observations':[], 'trace_id':'saved-review'}
    service.repo.put('workspaces', wid, ws)

    catalog = {'t':'書類確認','f':[{'k':'claimant','t':'string','n':'申請者'},
                                 {'k':'guest','t':'string','n':'宿泊者'}],
               'a':[{'n':'差戻し','h':False}]}
    legacy_id = 'dj_legacy_catalog'
    legacy = {'id':legacy_id, 'workspace_id':wid, 'owner':ws['owner'], 'admin':False, 'lang':'ja',
              'snapshot':token(ws), 'hashes':ws['extraction']['source_hashes'], 'revision':None,
              'code_hash':PREVIOUS_CATALOG_VERSION, 'checkpoints':[{'raw':catalog, 'trace_id':'catalog_trace'}],
              'status':'failed', 'draft_id':'legacy_draft', 'total':5}
    ws['draft_job_id'] = legacy_id
    service.repo.put('draft_jobs', legacy_id, legacy)
    service.repo.put('workspaces', wid, ws)
    calls = []

    def processor(prompt, shape, limit):
        assert 0 < limit <= 700
        assert 'The hotel guest must match the claimant' in prompt
        if 'f' in shape['properties']:
            calls.append('catalog')
            result = catalog
        else:
            first,last = map(int,re.search(r'Primary evidence range: (\d+) to (\d+)',prompt).groups())
            calls.append((first,last))
            if (first,last) == (1,4):
                return '{"r":[{"a":1,"c":[{"f":1,"o":"ne","v":"@2"}],"p":4,"e":[]}', 50
            if (first,last) == (1,1) and calls.count((first,last)) == 1:
                return json.dumps({'r':[{'a':1,'c':[{'f':1,'o':'ne','v':'@2'}],'p':4,'e':[]}]}), 50
            if (first,last) == (5,8) and calls.count((first,last)) == 1:
                raise JTError('MODEL_FAILED','Local inference timed out in QA.',504,True)
            result = rule_reply(shape,first,last,[{'a':1,'c':[{'f':1,'o':'ne','v':'@2'}],'p':6,'e':[]}])
        return json.dumps(result, ensure_ascii=False), 50

    service.adapter.processor = processor
    url = f'/workspaces/{wid}/draft-job'
    posted = api(client,url,{}).get_json()
    failed = wait(client,url,{'failed'})
    assert failed['completed'] == 7 and failed['error']['status'] == 504, failed
    assert service.repo.get('workspaces', wid).get('draft_id') is None
    assert service.repo.get('draft_jobs', legacy_id) == legacy
    print('PASS .21 catalog reused; malformed JSON and invalid citations split into saved stages')

    second_app, reopened, second = new_app()
    second.adapter.processor = processor
    reopened.set_cookie('jt_se100_workspace', client.get_cookie('jt_se100_workspace').value)
    job = second.repo.get('draft_jobs', posted['id'])
    job.update(status='running', lease='interrupted-worker', until=0)
    second.repo.put('draft_jobs', posted['id'], job)
    done = wait(reopened,url,{'completed','failed'})
    assert done['status'] == 'completed', done
    assert calls == [(1,4),(1,1),(1,1),(2,2),(3,3),(4,4),(5,8),(5,8),(9,12),(13,14)], calls
    assert done['completed'] == done['total'] == 10, done
    view = api(reopened,f'/workspaces/{wid}').get_json()
    assert view['version'] == -1 and view['draft']['draft_id'] == done['draft_id']
    rule = view['draft']['domain']['rules'][0]
    assert rule['approved_by'] is None and rule['source_refs'][0]['locator'] == 'line:6'
    assert rule['source_refs'][0]['version_hash'] == source['version_hash']
    assert rule['when']['all'][0]['rhs_field_id'] == 'guest'
    assert api(second_app.test_client(), url).status_code == 404
    print('PASS lodging source: interrupted step resumed on a reopened workspace; original citation and approval gate verified')

    # .22 cleared checkpoints after final validation, but kept the individual inference traces.
    recovered_workspace = api(reopened, '/workspaces', {'goal':'宿泊費精算の書類確認を再開'}).get_json()
    recovered_wid = recovered_workspace['workspace_id']
    source = upload(reopened,recovered_wid,'lodging.txt',material).get_json()
    recovered_ws = second.repo.get('workspaces', recovered_wid)
    recovered_ws['extraction'] = {'source_hashes':{source['source_id']:source['version_hash']},
                                  'observations':[], 'trace_id':'saved-review-22'}
    old_steps = []
    def old_step(purpose, result=None):
        trace_id = 'trace_' + uuid4().hex
        trace = {'trace_id':trace_id, 'mode':'LOCAL_OV', 'purpose':purpose}
        if result is None:
            trace.update(error='MODEL_UNVERIFIED', output_diagnostics={'stage':'json_parse'})
        else:
            trace['result'] = result
        second.repo.put('traces',trace_id,trace)
        old_steps.append(trace_id)

    old_step('draft_catalog',catalog)
    old_step('draft_rules_section')  # Primary lines 1–4 were split.
    old_step('draft_rules_section',{'r':[]})  # 1–2
    old_step('draft_rules_section',{'r':[]})  # 3–4
    old_step('draft_rules_section',{'r':[{'a':1,'c':[{'f':1,'o':'exists','v':'true'},
                                                             {'f':1,'o':'ne','v':'@2'}], 'p':6,'e':[]}]})
    old_step('draft_rules_section',{'r':[{'a':1,'c':[{'f':1,'o':'exists','v':'unknown'}], 'p':9,'e':[]}]})
    old_step('draft_rules_section',{'r':[]})  # 13–14
    aggregate = 'trace_' + uuid4().hex
    second.repo.put('traces',aggregate,{'trace_id':aggregate,'purpose':'draft_domain','mode':'LOCAL_OV',
                    'settings':{'method':'sectional'},'stage_trace_ids':old_steps,
                    'output_diagnostics':{'stage':'domain_validation'}})
    old_id = 'dj_failed_domain_22'
    old_job = {'id':old_id,'workspace_id':recovered_wid,'owner':recovered_ws['owner'],'admin':False,'lang':'ja',
               'snapshot':token(recovered_ws),'hashes':recovered_ws['extraction']['source_hashes'],'revision':None,
               'code_hash':SECTIONAL_TRACE_VERSION,'checkpoints':[], 'status':'failed','draft_id':'legacy_draft_22',
               'total':len(old_steps),'error':{'trace_id':aggregate,'code':'MODEL_FAILED','status':422}}
    recovered_ws['draft_job_id'] = old_id
    second.repo.put('draft_jobs',old_id,old_job)
    second.repo.put('workspaces',recovered_wid,recovered_ws)
    repaired_ranges = []
    def repair_processor(prompt, shape, limit):
        region = tuple(map(int,re.search(r'Primary evidence range: (\d+) to (\d+)',prompt).groups()))
        repaired_ranges.append(region)
        if region == (9,10):
            return json.dumps({'r':[{'a':1,'c':[{'f':1,'o':'exists','v':False}],'p':9,'e':[]}]}), 20
        assert region == (11,12), region
        return json.dumps({'r':[]}), 20

    second.adapter.processor = repair_processor
    recovered_url = f'/workspaces/{recovered_wid}/draft-job'
    api(reopened,recovered_url,{})
    assert wait(reopened,recovered_url,{'completed','failed'})['status'] == 'completed'
    assert repaired_ranges == [(9,10),(11,12)], repaired_ranges
    recovered_draft = api(reopened,f'/workspaces/{recovered_wid}').get_json()['draft']['domain']
    recovered_rules = {rule['source_refs'][0]['locator']:rule for rule in recovered_draft['rules']}
    assert recovered_rules['line:6']['when']['all'][0]['value'] is True
    assert recovered_rules['line:9']['when']['all'][0]['value'] is False
    assert all(rule['approved_by'] is None for rule in recovered_rules.values())
    assert second.repo.get('draft_jobs',old_id) == old_job
    print('PASS archived .22 inference restored; explicit boolean recovered and ambiguous exists region regenerated')

    # A source change during generation invalidates the saved input snapshot.
    stale_started = False

    def replacing_processor(prompt, shape, limit):
        global stale_started
        if not stale_started:
            stale_started = True
            change = upload(reopened,wid,'updated.txt',b'Update the materials while work is underway.')
            assert change.status_code == 200
        return json.dumps(catalog), 5

    second.adapter.processor = replacing_processor
    api(reopened,url,{})
    stale = wait(reopened,url,{'stale','failed'})
    assert stale['status'] == 'stale' and stale['completed'] == 0, stale
    assert api(reopened,f'/workspaces/{wid}').get_json()['draft']['draft_id'] == done['draft_id']
    print('PASS a material change aborts the pending job and leaves the prior draft intact')

    cap_wid = api(reopened,'/workspaces',{'goal':'capacity test'}).get_json()['workspace_id']
    writer = PdfWriter()
    font = DictionaryObject({NameObject('/Type'):NameObject('/Font'),
                             NameObject('/Subtype'):NameObject('/Type1'),
                             NameObject('/BaseFont'):NameObject('/Helvetica')})
    for n in range(100):
        page = writer.add_blank_page(200, 100)
        page[NameObject('/Resources')] = DictionaryObject({
            NameObject('/Font'):DictionaryObject({NameObject('/F1'):writer._add_object(font)})})
        stream = DecodedStreamObject()
        stream.set_data((f'BT /F1 9 Tf 10 30 Td (Page {n+1} procedure evidence.) Tj ET').encode())
        page[NameObject('/Contents')] = writer._add_object(stream)
    pdf = io.BytesIO()
    writer.write(pdf)
    res = upload(reopened,cap_wid,'procedures.pdf',pdf.getvalue())
    assert res.status_code == 200 and res.get_json()['pages'] == 100, res.get_json()
    for n in range(29):
        res = upload(reopened,cap_wid,f'material-{n}.txt', f'Source {n}: '.encode()+b'a'*420)
        assert res.status_code == 200, res.get_json()
    assert upload(reopened,cap_wid,'extra.txt',b'Extra').status_code == 413

    review_calls = []
    def reviewing_processor(prompt, shape, limit):
        numbers = [int(n) for n in re.findall(r'^\[(\d+)\] ',prompt,re.MULTILINE)]
        assert numbers and limit == 320 and len(numbers) <= 130
        review_calls.append(numbers)
        return json.dumps({'c':[numbers[0],0,0,0,0,0], 'q':[]}), 5
    second.adapter.processor = reviewing_processor
    posted = api(reopened,'/requirements/review-jobs',{'workspace_id':cap_wid,'goal':'capacity test'})
    assert posted.status_code == 202, posted.get_json()
    result = wait(reopened,'/requirements/review-jobs/'+posted.get_json()['job_id'],{'completed','failed'},key=None)
    assert result['status'] == 'completed', result
    numbers = [number for part in review_calls for number in part]
    assert len(review_calls) > 1 and numbers == list(range(1,len(numbers)+1))
    print('PASS 30 materials, 100-page PDF and complete passage coverage across multiple inference calls')

    # Two otherwise valid generated rows lost a distinguishing source qualifier. In .25
    # their cross-section collision discarded the draft, including an unrelated good row.
    conflict_wid = api(reopened,'/workspaces',{'goal':'Review incoming labels'}).get_json()['workspace_id']
    conflict_lines = [
        'The intake desk routes incoming labels.',
        'At intake, send a red label issued by the local desk to local inspection.',
        'The team is listed on the original label.',
        'Leave an audit note after review.',
        'At intake, send a red label issued by the export desk to export inspection.',
        'Send a green label to routine filing.',
        'The literal tag @0 is assigned to routine filing.',
    ]
    source = upload(reopened,conflict_wid,'label-policy.txt','\n'.join(conflict_lines).encode()).get_json()
    conflict_ws = second.repo.get('workspaces',conflict_wid)
    conflict_ws['extraction'] = {'source_hashes':{source['source_id']:source['version_hash']},
                                 'observations':[],'trace_id':'saved-label-review'}
    second.repo.put('workspaces',conflict_wid,conflict_ws)

    def colliding_sections(prompt, shape, limit):
        if 'f' in shape['properties']:
            return json.dumps({'t':'Label routing', 'f':[{'k':'tag','t':'string','n':'Label'},
                               {'k':'team','t':'string','n':'Team'}], 'a':[
                               {'n':name,'h':False} for name in ('Local inspection','Export inspection','Routine filing')]}), 5
        first, last = map(int,re.search(r'Primary evidence range: (\d+) to (\d+)',prompt).groups())
        tag, team = {'f':1,'o':'eq','v':'red'}, {'f':2,'o':'eq','v':'intake'}
        rows = [{'a':1,'c':[tag,team],'p':2,'e':[]},
                {'a':2,'c':[team,tag],'p':5,'e':[]},
                {'a':3,'c':[{'f':1,'o':'eq','v':'green'}],'p':6,'e':[]},
                {'a':3,'c':[{'f':1,'o':'eq','v':'@0'}],'p':7,'e':[]}]
        return json.dumps(rule_reply(shape,first,last,rows)), 5

    second.adapter.processor = colliding_sections
    conflict_url = f'/workspaces/{conflict_wid}/draft-job'
    assert api(reopened,conflict_url,{}).status_code == 202
    conflict_job = wait(reopened,conflict_url,{'completed','failed'})
    assert conflict_job['status'] == 'completed', conflict_job
    conflict_view = api(reopened,f'/workspaces/{conflict_wid}').get_json()
    conflict_draft = conflict_view['draft']
    assert conflict_draft['draft_id'] == conflict_job['draft_id'] and conflict_view['version'] == -1
    assert conflict_draft['origin'] == 'LOCAL_OV'
    from core.models import permitted
    resolved_domain = conflict_draft['domain']
    resolved_actions = {action['action_id']:action for action in resolved_domain['actions']}
    review_id, matched, _ = permitted(resolved_domain,{'tag':'red','team':'intake'})
    assert matched and resolved_actions[review_id]['disposition'] == 'HOLD'
    matching_rules = [rule for rule in resolved_domain['rules'] if rule['rule_id'] in matched]
    assert any('Local inspection' in rule['statement'] and 'Export inspection' in rule['statement']
               for rule in matching_rules)
    cited = {ref['locator']:ref['quote'] for rule in matching_rules
             for ref in rule['source_refs'] if ref['source_id'] == source['source_id']}
    assert cited == {'line:2':conflict_lines[1], 'line:5':conflict_lines[4]}, cited
    normal_id, good, _ = permitted(resolved_domain,{'tag':'green','team':'intake'})
    assert good and resolved_actions[normal_id]['label'] == 'Routine filing'
    literal_id, literal_rules, _ = permitted(resolved_domain,{'tag':'@0','team':'intake'})
    assert literal_id == normal_id and literal_rules
    assert all(rule['approved_by'] is None for rule in resolved_domain['rules'])
    from adapters.local_draft import compile_section
    from adapters.local_ov import Evidence
    conflict_evidence = Evidence([second.source(conflict_wid,source['source_id'])],second.blobs,sectional=True)
    try:
        compile_section(second.adapter,{'r':[{'a':1,'c':[{'f':1,'o':'eq','v':'@0'}],'p':1,'e':[]}]},
                        conflict_evidence,[{'key':'tag','type':'string'}],[{'name':'Review','route':'hold'}])
    except JTError as error:
        assert error.code == 'INVALID_INPUT' and 'reference' in error.message
    else:
        raise AssertionError('Ungrounded numeric-looking reference accepted as source text')
    print('PASS overlapping generated conditions save as a cited HOLD; independent filing rule and approval gate preserved')

    case_path = os.environ.get('JT_TEST_CASE_PDF')
    if case_path:
        mixed_wid = api(reopened,'/workspaces',{'goal':'宿泊費精算の書類確認'}).get_json()['workspace_id']
        policy = upload(reopened,mixed_wid,'lodging.txt',material).get_json()
        example = upload(reopened,mixed_wid,'USD-261001.pdf',Path(case_path).read_bytes()).get_json()
        mixed_ws = second.repo.get('workspaces',mixed_wid)
        hashes = {source['source_id']:source['version_hash'] for source in (policy,example)}
        mixed_ws['extraction'] = {'source_hashes':hashes,'observations':[],'trace_id':'saved-mixed-review'}
        second.repo.put('workspaces',mixed_wid,mixed_ws)
        mixed_url = f'/workspaces/{mixed_wid}/draft-job'
        selected = [policy['source_id']]
        assert api(reopened,mixed_url,{}).status_code == 400
        for invalid in ([], ['unregistered'], selected * 2, [None]):
            assert api(reopened,mixed_url,{'instruction_source_ids':invalid}).status_code == 400

        def policy_processor(prompt, shape, limit):
            assert 'The hotel guest must match the claimant' in prompt
            assert all(literal not in prompt for literal in ('Alex Morgan','RECEIPT-H4101','USD-261001'))
            if 'f' in shape['properties']:
                return json.dumps(catalog), 20
            first,last = map(int,re.search(r'Primary evidence range: (\d+) to (\d+)',prompt).groups())
            reply = rule_reply(shape,first,last,[{'a':1,'c':[{'f':1,'o':'ne','v':'@2'}],'p':6,'e':[]}])
            return json.dumps(reply), 20

        second.adapter.processor = policy_processor
        chosen = api(reopened,mixed_url,{'instruction_source_ids':selected}).get_json()
        assert chosen['instruction_source_ids'] == selected
        mixed_done = wait(reopened,mixed_url,{'completed','failed'})
        assert mixed_done['status'] == 'completed' and mixed_done['instruction_source_ids'] == selected, mixed_done
        mixed_view = api(reopened,f'/workspaces/{mixed_wid}').get_json()
        assert {source['source_id'] for source in mixed_view['sources']} == set(hashes)
        assert mixed_view['version'] == -1 and mixed_view['draft']['instruction_source_ids'] == selected
        domain = mixed_view['draft']['domain']
        assert domain['source_hashes'] == hashes
        assert all(rule['approved_by'] is None and all(ref['source_id'] == selected[0]
                   for ref in rule['source_refs']) for rule in domain['rules'])
        assert domain['rules'][0]['when']['all'][0]['rhs_field_id'] == 'guest'
        print('PASS only the selected policy is sent to inference and cited; the uploaded case and approval boundary persist')

        # Recreate the device's saved four steps and the narrower rule validation error.
        from adapters.local_draft import condition_schema
        from jsonschema import Draft202012Validator

        typed_catalog = {**catalog, 'f':[*catalog['f'],
            {'k':'amount','t':'number','n':'申請額'}, {'k':'paid','t':'number','n':'支払額'},
            {'k':'confirmed','t':'boolean','n':'確認済み'}]}
        typed_fields = [{'key':item['k'],'type':item['t']} for item in typed_catalog['f']]
        validator = Draft202012Validator(condition_schema(typed_fields))
        for condition in ({'f':1,'o':'ne','v':'@2'}, {'f':3,'o':'gt','v':10}, {'f':3,'o':'eq','v':'@4'},
                          {'f':5,'o':'eq','v':True}, {'f':1,'o':'exists','v':False}):
            validator.validate(condition)
        for condition in ({'f':1,'o':'eq','v':10}, {'f':3,'o':'eq','v':'10'}, {'f':3,'o':'eq','v':'@5'},
                          {'f':5,'o':'eq','v':'true'}, {'f':5,'o':'exists','v':None}):
            assert not validator.is_valid(condition), condition

        legacy_scope = Evidence([second.source(mixed_wid, selected[0])], second.blobs, sectional=True)
        rejected = {'r':[{'a':1,'c':[{'f':1,'o':'eq','v':10}],'p':1,'e':[]}]}
        try:
            compile_section(second.adapter,rejected,legacy_scope,typed_fields,[{'name':'差戻し','route':'proceed'}])
        except JTError as error:
            assert error.message == 'Use exists for missing values; comparisons require a typed value.'
        else:
            raise AssertionError('Legacy typed-value error was not reproduced')

        before = second.repo.get('workspaces',mixed_wid)
        previous_id = 'dj_failed_typed_rule_24'
        cached = [{'raw':value,'trace_id':f'cached_24_step_{i}'} for i, value in enumerate(
            (typed_catalog, {'split':True}, {'split':True}, {'retry':True}))]
        previous = {'id':previous_id,'workspace_id':mixed_wid,'owner':before['owner'],'admin':False,'lang':'ja',
                    'snapshot':token(before),'hashes':hashes,'revision':None,'instruction_source_ids':selected,
                    'code_hash':TYPED_RULE_PREVIOUS_VERSION,'checkpoints':cached,'status':'failed',
                    'draft_id':'failed_24_draft','total':10,'error':{'code':'MODEL_FAILED','status':422}}
        before['draft_job_id'] = previous_id
        second.repo.put('draft_jobs',previous_id,previous)
        second.repo.put('workspaces',mixed_wid,before)
        typed_calls = []

        def typed_processor(prompt, shape, limit):
            region = tuple(map(int,re.search(r'Primary evidence range: (\d+) to (\d+)',prompt).groups()))
            typed_calls.append(region)
            if region == (1,1):
                assert 'Check the target passage [1] first.' in prompt
                assert 'A title, scope description, or list of fields alone' in prompt
                assert not Draft202012Validator(shape).is_valid(rejected)
            return policy_processor(prompt,shape,limit)

        second.adapter.processor = typed_processor
        retry_job = api(reopened,mixed_url,{'instruction_source_ids':selected}).get_json()
        assert retry_job['completed'] == 4 and retry_job['id'] != previous_id, retry_job
        repaired = wait(reopened,mixed_url,{'completed','failed'})
        assert repaired['status'] == 'completed', repaired
        assert typed_calls == [(1,1),(2,2),(3,4),(5,8),(9,12),(13,14)], typed_calls
        assert second.repo.get('draft_jobs',previous_id) == previous
        assert second.repo.get('drafts',mixed_done['draft_id']) is not None
        reopened_view = api(reopened,f'/workspaces/{mixed_wid}').get_json()
        assert reopened_view['draft']['draft_id'] == repaired['draft_id'] and reopened_view['version'] == -1
        assert reopened_view['draft']['domain']['rules'][0]['when']['all'][0]['rhs_field_id'] == 'guest'
        print('PASS .24 typed-value failure replayed; all four saved steps reused and a new unapproved draft persisted')

    # Compare call counts on the same two policies and the same bounded model replies.
    # The old 3-row cutoff also split a complete batch of 3 rows even when none were missing.
    examples = {
        'en': (
            ['Regional parcel intake procedure.',
             'If measured mass exceeds the booked allowance, refer the parcel to the oversize desk.',
             'If measured mass is below the booked allowance, send the parcel for reweighing.',
             'If measured mass is absent, request weighing; if the allowance is absent, request the booking.',
             'Refer label R to seal inspection.',
             'Refer label S to booking inspection.',
             'Refer label T to rerouting and label U to quarantine.',
             'The intake register uses local time.'],
            ['Oversize desk','Reweigh','Request weighing','Request booking',
             'Inspect seal','Inspect booking','Reroute','Quarantine'],
            ['Measured mass','Booked allowance','Label']),
        'ja': (
            ['地域配送センターの荷物受付手順。',
             '実測重量が予約上限を超える場合は大型荷物窓口へ回す。',
             '実測重量が予約上限を下回る場合は再計量に回す。',
             '実測重量が欠けていれば計量を依頼し、予約上限が欠けていれば予約票を依頼する。',
             'ラベルRは封印確認に回す。',
             'ラベルSは予約確認に回す。',
             'ラベルTは経路変更に、ラベルUは隔離に回す。',
             '受付簿には現地時間を用いる。'],
            ['大型荷物窓口','再計量','計量依頼','予約票依頼','封印確認','予約確認','経路変更','隔離'],
            ['実測重量','予約上限','ラベル']),
    }
    branches = [
        (2,1,'gt','@2'), (3,1,'lt','@2'), (4,1,'exists',False), (4,2,'exists',False),
        (5,3,'eq','R'), (6,3,'eq','S'), (7,3,'eq','T'), (7,3,'eq','U'),
    ]
    field_ids = ['mass','allowance','label']
    for lang, (passages, labels, names) in examples.items():
        test_wid = api(reopened,'/workspaces',{'goal':passages[0]},lang=lang).get_json()['workspace_id']
        document = upload(reopened,test_wid,'intake.txt','\n'.join(passages).encode()).get_json()
        ws = second.repo.get('workspaces',test_wid)
        ws['extraction'] = {'source_hashes':{document['source_id']:document['version_hash']},
                            'observations':[], 'trace_id':'saved-intake-review'}
        second.repo.put('workspaces',test_wid,ws)
        visits = []

        def parcel_processor(prompt, shape, limit):
            if 'f' in shape['properties']:
                visits.append('catalog')
                result = {'t':passages[0], 'f':[
                    {'k':key,'t':kind,'n':name}
                    for key, kind, name in zip(field_ids, ('number','number','string'), names)],
                    'a':[{'n':name,'h':index in (2,3,7)} for index, name in enumerate(labels)]}
            else:
                first, last = map(int,re.search(r'Primary evidence range: (\d+) to (\d+)',prompt).groups())
                visits.append((first,last))
                assert all(passage in prompt for passage in passages[first-1:last])
                rows = [{'p':primary, 'a':index, 'c':[{'f':field,'o':op,'v':value}], 'e':[]}
                        for index, (primary,field,op,value) in enumerate(branches, 1)]
                result = rule_reply(shape,first,last,rows)
            return json.dumps(result,ensure_ascii=False), 5

        second.adapter.processor = parcel_processor
        job_url = f'/workspaces/{test_wid}/draft-job'
        assert api(reopened,job_url,{},lang=lang).status_code == 202
        finished = wait(reopened,job_url,{'completed','failed'})
        assert finished['status'] == 'completed', finished
        assert finished['reviewed_passages'] == finished['total_passages'] == len(passages), finished
        view = api(reopened,f'/workspaces/{test_wid}').get_json()
        assert view['version'] == -1 and view['draft']['origin'] == 'LOCAL_OV'
        generated = view['draft']['domain']
        assert len(generated['rules']) == len(branches)
        actions = {a['action_id']:a for a in generated['actions']}
        actual = set()
        for rule in generated['rules']:
            assert rule['approved_by'] is None
            ref, = rule['source_refs']
            n = int(ref['locator'].split(':')[1])
            assert ref['source_id'] == document['source_id'] and ref['version_hash'] == document['version_hash']
            assert ref['quote'] == passages[n-1]
            condition, = rule['when']['all']
            value = condition.get('value')
            if 'rhs_field_id' in condition:
                value = '@' + str(field_ids.index(condition['rhs_field_id'])+1)
            actual.add((n,field_ids.index(condition['field_id'])+1,condition['operator'], value,
                          actions[rule['action_id']]['label']))
        assert actual == {(*branch,label) for branch,label in zip(branches,labels)}, actual
        missing, _, _ = permitted(generated, {'mass':1,'label':'R'})
        assert actions[missing]['disposition'] == 'HOLD'
        assert visits == ['catalog',(1,4),(4,4),(5,8),(7,7)], visits
        print(f'PASS {lang} parcel policy: 8 passages, 8 cited branches, 5 draft calls, missing data held')

    # An invalid condition and an explicitly deferred passage must not erase a healthy sibling.
    subset = ['Parts routing procedure.', 'Route type A to repair.',
              'Route type B to repair.', 'Route type C to repair.']
    wid = api(reopened,'/workspaces',{'goal':subset[0]}).get_json()['workspace_id']
    source = upload(reopened,wid,'parts.txt','\n'.join(subset).encode()).get_json()
    ws = second.repo.get('workspaces',wid)
    ws['extraction'] = {'source_hashes':{source['source_id']:source['version_hash']},
                        'observations':[], 'trace_id':'parts-review'}
    second.repo.put('workspaces',wid,ws)
    calls = []
    def parts_processor(prompt, shape, limit):
        if 'f' in shape['properties']:
            return json.dumps({'t':subset[0],'f':[{'k':'part_type','t':'string','n':'Part type'}],
                               'a':[{'n':'Repair','h':False}]}), 5
        first,last = map(int,re.search(r'Primary evidence range: (\d+) to (\d+)',prompt).groups())
        calls.append((first,last))
        rows = [{'a':1,'p':n,'e':[],'c':[{'f':1,'o':'eq','v':value}]}
                for n,value in enumerate('ABC',2)]
        response = rule_reply(shape,first,last,rows)
        if first < last:
            response['3'][0]['c'][0]['v'] = '@0'  # Valid JSON, undeclared and absent from the cited text.
            response['4'] = None
        return json.dumps(response), 5

    second.adapter.processor = parts_processor
    url = f'/workspaces/{wid}/draft-job'
    assert api(reopened,url,{}).status_code == 202
    done = wait(reopened,url,{'completed','failed'})
    assert done['status'] == 'completed', done
    assert calls == [(1,4),(3,3),(4,4)], calls
    view = api(reopened,f'/workspaces/{wid}').get_json()
    assert view['version'] == -1 and view['draft']['draft_id'] == done['draft_id']
    by_ref = {r['source_refs'][0]['locator']:r['when']['all'][0]['value'] for r in view['draft']['domain']['rules']}
    assert by_ref == {'line:2':'A','line:3':'B','line:4':'C'}, by_ref
    print('PASS invalid and uncertain passages repaired individually and unaffected sibling rule retained')

    # A line with more than six genuine alternatives can reach both response capacities.
    dense = ['Parts filing instructions.', 'File parts carrying any of the following codes: A, B, C, D, E, F, or G.']
    wid = api(reopened,'/workspaces',{'goal':dense[0]}).get_json()['workspace_id']
    source = upload(reopened,wid,'codes.txt','\n'.join(dense).encode()).get_json()
    ws = second.repo.get('workspaces',wid)
    ws['extraction'] = {'source_hashes':{source['source_id']:source['version_hash']},
                        'observations':[], 'trace_id':'dense-review'}
    second.repo.put('workspaces',wid,ws)
    calls = []
    def dense_processor(prompt, shape, limit):
        if 'f' in shape['properties']:
            return json.dumps({'t':dense[0], 'f':[{'k':'code','t':'string','n':'Code'}],
                               'a':[{'n':'File','h':False}]}), 5
        first,last = map(int,re.search(r'Primary evidence range: (\d+) to (\d+)',prompt).groups())
        calls.append((first,last))
        codes = 'ABCDEFG' if calls.count((2,2)) <= 1 else continuation_codes
        rows = [{'a':1,'p':2,'e':[],'c':[{'f':1,'o':'eq','v':value}]} for value in codes]
        return json.dumps(rule_reply(shape,first,last,rows)), 5

    url = f'/workspaces/{wid}/draft-job'
    second.adapter.processor = dense_processor
    continuation_codes = 'G'
    assert api(reopened,url,{}).status_code == 202
    dense_job = wait(reopened,url,{'completed','failed'})
    assert dense_job['status'] == 'completed', dense_job
    assert calls == [(1,2),(2,2),(2,2)], calls
    view = api(reopened,f'/workspaces/{wid}').get_json()
    rules = view['draft']['domain']['rules']
    assert len(rules) == 7 and {r['when']['all'][0]['value'] for r in rules} == set('ABCDEFG')
    assert all(r['approved_by'] is None and r['source_refs'][0]['quote'] == dense[1] for r in rules)
    calls.clear()
    continuation_codes = 'ABCDEF'
    assert api(reopened,url,{}).status_code == 202
    overflow = wait(reopened,url,{'completed','failed'})
    assert overflow['status'] == 'failed' and calls == [(1,2),(2,2),(2,2)], (overflow,calls)
    assert overflow['reviewed_passages'] == 1 and overflow['total_passages'] == 2, overflow
    assert overflow['error']['stage'] == 'rule_validation' and overflow['error']['passage_range'] == [2,2]
    view = api(reopened,f'/workspaces/{wid}').get_json()
    assert view['draft']['draft_id'] == dense_job['draft_id'] and view['version'] == -1
    print('PASS dense passage preserves all seven alternatives; unresolved overflow stops after one retry and keeps earlier draft')

    from adapters.local_ov import ObjectStream, model_object
    sample = '{"rule":{"text":"a } and \\"b\\""},"value":false}'
    assert model_object(sample + '\n' + sample) == json.loads(sample)
    for bad in (sample + '{}', sample[:-1], sample + ' text', '{"a":1,"a":1}', '{"x":true}{"x":1}'):
        try:
            model_object(bad)
        except (ValueError, TypeError):
            pass
        else:
            raise AssertionError('Invalid or competing model output was accepted')
    stream = ObjectStream()
    for ch in sample[:-1]:
        assert not stream(ch)
    assert stream(sample[-1]) and stream.complete == sample

    def compact_processor(prompt,shape,limit):
        if 'f' in shape['properties']:
            return json.dumps({'t':'Parts check','f':[{'k':'code','t':'string','n':'Code'}],
                               'a':[{'n':'Send to filing','h':False}]}), 2
        if 'more' in shape['properties']:
            n = len(continuations)
            continuations.append(n)
            return json.dumps({'r':[{'a':1,'c':[{'f':1,'o':'eq','v':('A','B')[n]}],'e':[]}],
                               'more':n == 0}), 2
        if 'r' in shape['properties']:
            return '{"r":[{"p":2,"a":1,', 2
        return '{"1":[],"2":null}', 2

    continuations = []
    second.adapter.processor = compact_processor
    compact_wid = api(reopened,'/workspaces',{'goal':'Parts intake with compact replies'}).get_json()['workspace_id']
    src = upload(reopened, compact_wid, 'codes.txt', b'Parts intake.\nSend a part coded A or B to filing.').get_json()
    work = second.repo.get('workspaces',compact_wid)
    work['extraction'] = {'source_hashes':{src['source_id']:src['version_hash']},
                          'observations':[], 'trace_id':'saved-compact-review'}
    second.repo.put('workspaces',compact_wid,work)
    route = f'/workspaces/{compact_wid}/draft-job'
    assert api(reopened,route,{}).status_code == 202
    final = wait(reopened,route,{'completed','failed'})
    assert final['status'] == 'completed' and final['reviewed_passages'] == 2, final
    checked = api(reopened,f'/workspaces/{compact_wid}').get_json()
    assert checked['version'] == -1 and continuations == [0,1]
    proposed = checked['draft']['domain']['rules']
    assert {r['when']['all'][0]['value'] for r in proposed} == {'A','B'}
    assert all(r['source_refs'][0]['locator'] == 'line:2' and r['approved_by'] is None for r in proposed)
    print('PASS repeated complete JSON, rejected conflicting/truncated outputs, streamed stop, two compact branches and original citations')

    from adapters.packed_branch import wire_schema
    assert model_object('```json\n' + sample + '\n```') == json.loads(sample)
    bad_tail = sample + '\ntrailing words'
    try:
        model_object(bad_tail)
    except json.JSONDecodeError as exc:
        assert exc.pos == bad_tail.index('trailing'), exc.pos
    else:
        raise AssertionError('Parsed trailing prose')
    wire = re.compile(wire_schema(16,5,0,14)['x-jt-compact-regex'])
    for reply in ('{"a":0,"c":[],"e":[],"m":0}',
                  '{"a":5,"c":[[16,2,"@3"],[1,7,false],[2,1,"quoted\\\"値"]],"e":[5,14],"m":1}'):
        assert wire.fullmatch(reply) and isinstance(model_object(reply), dict)
    assert not wire.fullmatch('{ "a":0,"c":[],"e":[],"m":0}')
    assert not wire.fullmatch('{"a":6,"c":[[1,2,"@3"]],"e":[15],"m":0}')
    packed_calls=[]
    def wire_processor(prompt,shape,limit):
        if 'x-jt-compact-regex' in shape:
            packed_calls.append(True)
            return '{"a":1,"c":[[1,1,"B"]],"e":[],"m":0}',2
        if 'more' in shape['properties']:
            return 'unreadable response',2
        return compact_processor(prompt,shape,limit)
    second.adapter.processor=wire_processor
    packed_wid=api(reopened,'/workspaces',{'goal':'Parts policy recovery'}).get_json()['workspace_id']
    src=upload(reopened,packed_wid,'parts.txt',b'Parts intake.\nSend a part code B to filing.').get_json()
    workspace=second.repo.get('workspaces',packed_wid)
    workspace['extraction']={'source_hashes':{src['source_id']:src['version_hash']},'observations':[],'trace_id':'parts-review'}
    second.repo.put('workspaces',packed_wid,workspace)
    packed_url=f'/workspaces/{packed_wid}/draft-job'
    assert api(reopened,packed_url,{}).status_code==202
    done=wait(reopened,packed_url,{'completed','failed'})
    assert done['status']=='completed' and done['reviewed_passages']==2 and packed_calls==[True],done
    ws=api(reopened,f'/workspaces/{packed_wid}').get_json()
    assert ws['version']==-1 and ws['draft']['domain']['rules'][0]['source_refs'][0]['locator']=='line:2'
    print('PASS compact native constraints, whole-response parsing and absolute error positions; independently checked rule saved through normal draft job')
