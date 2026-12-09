import datetime as dt
import hmac
import io
import json
import os
import secrets
import time
from functools import wraps
from urllib.parse import urlencode
from flask import Flask, Response, g, jsonify, redirect, render_template, request, send_file, session
from werkzeug.exceptions import HTTPException
from werkzeug.middleware.proxy_fix import ProxyFix
import config
from core.models import JTError, digest
from service import Service
from request_language import select_language, clear_language
from storage.repository import Blobs, FirestoreRepository, LocalRepository

REVIEW_PATH = '/api/v1/requirements/review'

# Earlier receipts kept the review error body without its HTTP status.
LEGACY_REVIEW_ERROR_STATUS = {
    'MODEL_FAILED': 503,
    'MODEL_REVIEW_CITATION_INVALID': 422, 'MODEL_REVIEW_INVALID': 422,
    'CALL_LIMIT': 429, 'COST_LIMIT': 429, 'RETRY_LIMIT': 429,
    'FROZEN': 409, 'STALE': 409, 'LIVE_REQUIRED': 409,
    'NOT_FOUND': 404, 'INPUT_TOO_LARGE': 413,
    'INVALID_INPUT': 400, 'SOURCE_REQUIRED': 400, 'INVALID_EVIDENCE': 400,
}

def create_app(repo=None, adapter=None, blobs=None, testing=False):
    app=Flask(__name__,static_folder='web',static_url_path='/assets')
    if config.MODE=='LIVE':app.wsgi_app=ProxyFix(app.wsgi_app,x_proto=1)
    app.config.update(SECRET_KEY=config.secret(),MAX_CONTENT_LENGTH=21*1024*1024,
        SESSION_COOKIE_HTTPONLY=True,SESSION_COOKIE_SECURE=config.MODE=='LIVE' and not testing,
        # Keep the signed browser owner stable while renewing the one-hour CSRF
        # window. Flask also uses this age limit for non-permanent cookies.
        SESSION_COOKIE_SAMESITE='Lax',PERMANENT_SESSION_LIFETIME=dt.timedelta(days=31),
        SESSION_REFRESH_EACH_REQUEST=False,TESTING=testing)
    if config.MODE=='LOCAL_OV':
        if config.STORE!='local' or config.BUCKET:
            raise RuntimeError('LOCAL_OV requires local storage.')
        app.config['SESSION_COOKIE_NAME'] = 'jt_se100_workspace'
    repo=repo or (FirestoreRepository(config.PROJECT) if config.STORE=='firestore' else LocalRepository(config.DATA))
    blobs=blobs or Blobs(config.DATA,config.BUCKET or None,config.PROJECT or None)
    if adapter is None:
        if config.MODE=='LIVE':
            from adapters.model import LiveAdapter
            adapter=LiveAdapter(repo,blobs)
        elif config.MODE=='LOCAL_OV':
            from adapters.local_ov import OpenVINOAdapter
            adapter=OpenVINOAdapter(repo,blobs)
        elif config.MODE=='MOCK':
            from adapters.mock import MockAdapter
            adapter=MockAdapter(repo,blobs)
        else:raise RuntimeError('JT_MODE must be MOCK, LIVE or LOCAL_OV. RECORDED is a read-only export viewer.')
    service=Service(repo,blobs,adapter);app.extensions['jt']=service
    from review_jobs import register as register_review_jobs
    register_review_jobs(app, service)
    from case_read_jobs import register as register_case_reads
    register_case_reads(app, service)
    from draft_jobs import register as register_local_drafts
    register_local_drafts(app, service)
    from recovery111 import Recovery
    recovery=Recovery(service)
    from recovery112 import Recovery as Recovery112
    recovery112=Recovery112(service)
    from recovery113 import Recovery as Recovery113
    recovery113=Recovery113(service)
    from recovery114 import Recovery as Recovery114
    recovery114=Recovery114(service)
    from recovery115 import Recovery as Recovery115
    recovery115=Recovery115(service)

    @app.before_request
    def security():
        g.language_token = select_language(request.headers.get('X-JT-Language'))
        g.request_id='req_'+secrets.token_hex(12)
        # The task handler verifies its revision-bound signature before opening a job.
        if request.path == '/internal/review-jobs/dispatch' and request.method == 'POST':
            return
        if request.endpoint in {'home','evaluation_page','review_archive','help_center','help_kit','help_kit_file','help_kit_download','help_answer','help_scenarios','help_source','health','local_readiness','device_draft_check','device_draft_evidence'} or request.path.startswith('/assets/'):return
        supplied=request.headers.get('X-JT-Admin','');actual=os.getenv('JT_ADMIN_SECRET','')
        admin=bool(actual and supplied and hmac.compare_digest(supplied,actual))
        if supplied and not admin:raise JTError('UNAUTHORIZED','Administrator token is not valid.',401)
        expired=session.get('expires',0)<=time.time()
        if not session.get('sid'):
            session['sid']=secrets.token_hex(24)
        if expired:
            session.update(csrf=secrets.token_hex(24),expires=time.time()+3600)
        owner='admin:'+digest(actual)[:24] if admin else session['sid']
        if request.method not in ('GET','HEAD','OPTIONS'):
            if not admin and not hmac.compare_digest(request.headers.get('X-CSRF-Token',''),session['csrf']):
                raise JTError('SESSION_EXPIRED' if expired else 'CSRF_REQUIRED','Reopen this page to start a new session.' if expired else 'A session token is required.',403)
            origin=request.headers.get('Origin')
            if origin and origin.rstrip('/')!=request.host_url.rstrip('/'):raise JTError('ORIGIN_MISMATCH','Cross-origin writes are not allowed.',403)
            key=request.headers.get('Idempotency-Key','')
            if not 8<=len(key)<=128 or not all(c.isalnum() or c in '-_' for c in key):raise JTError('IDEMPOTENCY_REQUIRED','Provide a short unique Idempotency-Key.')
        else:key=g.request_id
        g.ctx={'owner':owner,'admin':admin,'operation':key}
        if (not admin and not session.permanent and (adapter.mode == 'LOCAL_OV' or request.endpoint in {
                'create_review_job', 'requirements_review', 'get_review_job', 'get_review_result',
                'workspace_review_job'})):
            # Only the signed ordinary owner survives closing the browser.
            # CSRF still uses expires above; admin access always requires its header.
            session.permanent = True

    @app.teardown_request
    def release_language(error):
        token = g.pop('language_token', None)
        if token is not None: clear_language(token)

    @app.after_request
    def headers(response):
        response.headers.update({'X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer',
            'Content-Security-Policy':"default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' blob:; media-src 'self' blob:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
            'Cache-Control':'no-store' if request.path.startswith('/api/') or response.mimetype == 'text/html' else 'public, max-age=300',
            'X-Request-ID':getattr(g,'request_id','')})
        return response

    def error_body(error):
        detail = {'code':error.code,'message':error.message,'retryable':error.retryable,'request_id':getattr(g,'request_id','req_unknown')}
        if getattr(error, 'file_issue', None):
            detail['file_issue'] = error.file_issue
        trace = getattr(error, 'trace', None)
        if trace and getattr(g, 'ctx', {}).get('admin'):
            # This request's bounded diagnostics only; no prompt, source text,
            # model output, credentials or arbitrary trace lookup is exposed.
            detail['diagnostic'] = {'trace_id':trace['trace_id'], 'attempts':[
                {k:a[k] for k in ('attempt','stage','status','provider_code','error_type','validation_errors',
                    'elapsed_ms','failed_stage_elapsed_ms','generation_timeout_ms','count_elapsed_ms',
                    'transport','chunk_count','first_chunk_ms','first_text_ms','last_chunk_ms','last_text_ms',
                    'received_text_chars','complete_stream','finish_reason','local_first_text_deadline_reached',
                    'local_total_deadline_reached') if k in a}
                for a in trace.get('attempts', [])[:2]]}
            detail['diagnostic']['elapsed_ms'] = trace.get('elapsed_ms')
            detail['diagnostic']['settings'] = {k:trace.get('settings',{})[k] for k in
                ('transport','schema_location','model_window_seconds','call_limit_seconds','first_text_timeout_seconds','attempts')
                if k in trace.get('settings',{})}
            if getattr(error, 'validation', None):
                detail['diagnostic']['validation'] = error.validation
        return {'error': detail}

    @app.errorhandler(JTError)
    def named_error(error):
        diagnostic_routes = {
            '/api/v1/requirements/review':'requirements_review_failed',
            '/api/v1/domains/draft':'domain_draft_failed',
            '/api/v1/cases/read':'case_read_failed',
            '/api/v1/questions':'teaching_question_failed',
            '/api/v1/teachings':'teaching_proposal_failed'}
        comparison_error = request.path == '/api/v1/comparison-questions' and error.status >= 400
        review_accounting_error = request.path == REVIEW_PATH and error.code == 'REVIEW_ACCOUNTING_UNAVAILABLE'
        if comparison_error or review_accounting_error or (request.path in diagnostic_routes and error.code == 'MODEL_FAILED' and error.retryable):
            import json
            trace = getattr(error, 'trace', None) or {}
            safe_attempts = [{k: a[k] for k in ('attempt','stage','status','error_type','provider_code','elapsed_ms') if k in a}
                             for a in trace.get('attempts', [])[:2]]
            if review_accounting_error:
                for safe, attempt in zip(safe_attempts, trace.get('attempts', [])):
                    safe['budget_errors'] = [
                        {k: item[k] for k in ('operation', 'error_type', 'cause_type', 'outcome') if k in item}
                        for item in attempt.get('budget_errors', [])[:8]
                    ]
            print(json.dumps({'severity':'WARNING','event':('comparison_question_failed' if comparison_error else diagnostic_routes[request.path]),
                              'request_id':getattr(g,'request_id','unknown'),'code':error.code,
                              'trace_id':trace.get('trace_id'),'attempts':safe_attempts}),flush=True)
        return jsonify(error_body(error)),error.status
    @app.errorhandler(HTTPException)
    def http_error(error):return named_error(JTError('HTTP_'+str(error.code),error.description,error.code))
    @app.errorhandler(Exception)
    def unexpected(error):
        # Do not log evidence, provider responses, cookies or tokens.
        app.logger.error('request=%s error_type=%s',getattr(g,'request_id','unknown'),type(error).__name__)
        return named_error(JTError('INTERNAL_ERROR','The operation stopped. Keep the request ID and refresh the saved workspace.',500))

    def mutation(fn):
        @wraps(fn)
        def wrapper(*args,**kwargs):
            identity=[g.ctx['owner'],request.path,g.ctx['operation']]
            if request.path == '/api/v1/comparison-questions':
                identity.append('comparison-query-v2')
            key=('requests',digest(identity))
            bodyhash=digest(request.get_data(cache=True))
            raw_bodyhash = bodyhash
            if request.endpoint == 'source_upload' and request.mimetype == 'multipart/form-data':
                # Browsers generate a fresh multipart boundary when resending identical files.
                files = []
                for field, attachment in request.files.items(multi=True):
                    files.append((field, attachment.filename, attachment.mimetype, digest(attachment.read())))
                    attachment.stream.seek(0)
                bodyhash = digest([sorted(request.form.items(multi=True)), files])
            question_body = request.get_json(silent=True) if request.path == '/api/v1/questions' else None
            is_contrast = isinstance(question_body, dict) and question_body.get('initiation') == 'contrast'
            preserve_status = request.path == REVIEW_PATH or is_contrast
            def claim(values):
                prior=values[key]
                if prior:
                    if prior['body_hash'] not in (bodyhash, raw_bodyhash):raise JTError('IDEMPOTENCY_CONFLICT','This request key was used for different content.',409)
                    if prior.get('result') is not None:
                        result = prior['result']
                        if result.get('error') and (preserve_status or 'http_status' in prior):
                            code = result['error']['code']
                            return result, prior.get('http_status', LEGACY_REVIEW_ERROR_STATUS.get(code, 500))
                        return result, 200
                    if prior['until']>time.time():raise JTError('BUSY','This request is still running.',409,True)
                    # The caller can inspect saved entities before explicitly retrying a new operation.
                    raise JTError('REQUEST_INTERRUPTED','The request was interrupted. Reopen the workspace to inspect saved state before retrying.',409)
                window=180 if is_contrast or request.path in ('/api/v1/teachings','/api/v1/domains/draft') or request.path.endswith('/step') else 90
                if adapter.mode == 'LOCAL_OV' and request.endpoint in ('source_upload', 'case_read'):
                    window = 360
                if adapter.mode == 'LOCAL_OV' and request.endpoint == 'ask_comparison':
                    # A retry may arrive while the worker is still selecting evidence.
                    window = config.SETTINGS['model_window_seconds'] + 30
                values[key]={'body_hash':bodyhash,'until':time.time()+window,'result':None};return None
            cached=repo.atomic([key],claim)
            if cached is not None:
                headers = {'X-JT-Answer-Replayed': '1'} if request.path == '/api/v1/comparison-questions' else {}
                result, status = cached
                return jsonify(result), status, headers
            try:value=fn(*args,**kwargs)
            except JTError as error:
                def fail(values):
                    values[key]['result'] = error_body(error)
                    values[key]['http_status'] = error.status
                repo.atomic([key],fail);raise
            def save(values):values[key]['result']=value
            repo.atomic([key],save);return jsonify(value)
        return wrapper
    def body():
        data=request.get_json(silent=True)
        if not isinstance(data,dict):raise JTError('INVALID_INPUT','A JSON object is required.')
        return data

    from responsible_approval import register as register_responsible_approval
    register_responsible_approval(app, service, body, g, jsonify)

    @app.get('/assets/index.html')
    @app.get('/')
    def home():
        on_device = adapter.mode == 'LOCAL_OV'
        media = getattr(adapter, 'media', None) if on_device else None
        return render_template('jt_workspace.html', evaluation=False, on_device=on_device,
                               domestic_cases=domestic_materials()[0]['cases'] if on_device else (),
                               local_images=bool(media and media.image_ready),
                               local_video=bool(media and media.video_ready),
                               local_voice=bool(voice and voice.ready))
    @app.get('/admin/evaluation/', strict_slashes=False)
    def evaluation_page():return render_template('jt_workspace.html', evaluation=True)
    from help_center import register as register_help
    on_device = adapter.mode == 'LOCAL_OV'
    voice = None
    if on_device:
        from local_voice import register as register_voice
        voice = register_voice(app)
        from domestic_expense import materials as domestic_materials, register as register_domestic_expense
        from domestic_expense_workspace import register_workspace_routes
        register_domestic_expense(app, service, mutation, body)
        register_workspace_routes(app, service, mutation)
    register_help(app, on_device=on_device, version=config.VERSION if on_device else None, voice=voice)

    @app.get('/review/', strict_slashes=False)
    def review_archive():
        query = urlencode(list(request.args.items(multi=True)))
        return redirect('/assets/review/index.html' + ('?' + query if query else ''))
    @app.get('/api/v1/health')
    def health():return jsonify({'status':'ok','package_version':config.VERSION,'mode':adapter.mode,'model':config.MODEL if adapter.mode=='LIVE' else getattr(adapter,'model','MOCK'),'code_hash':config.CODE_HASH,'request_tier':config.REQUEST_TIER,'max_cost_usd':config.MAX_COST})
    from device_draft_check import register as register_device_check
    register_device_check(app, on_device)

    @app.get('/api/v1/readiness')
    def local_readiness():
        if adapter.mode != 'LOCAL_OV':
            raise JTError('NOT_FOUND', 'Local readiness is unavailable.', 404)
        state = repo.readable()
        model = adapter.processor.ready
        return jsonify(status='ready' if state and model else 'unavailable',
                       checks={'storage': state, 'model_files': model},
                       capabilities={'text': model, 'image': adapter.media.image_ready,
                                     'video': adapter.media.video_ready, 'voice': voice.ready}), 200 if state and model else 503
    @app.get('/api/v1/recovery111')
    def recovery_status():return jsonify(recovery.status(g.ctx))
    @app.post('/api/v1/recovery111/prepare')
    def recovery_prepare():return jsonify(recovery.prepare(body(),g.ctx))
    @app.post('/api/v1/recovery111/advance')
    def recovery_advance():return jsonify(recovery.advance(g.ctx, request_key=g.ctx['operation']))
    @app.get('/api/v1/recovery112')
    def recovery112_status():return jsonify(recovery112.status(g.ctx))
    @app.post('/api/v1/recovery112/prepare')
    def recovery112_prepare():return jsonify(recovery112.prepare(body(),g.ctx))
    @app.post('/api/v1/recovery112/advance')
    def recovery112_advance():return jsonify(recovery112.advance(g.ctx, request_key=g.ctx['operation']))
    @app.get('/api/v1/recovery113')
    def recovery113_status():return jsonify(recovery113.status(g.ctx))
    @app.post('/api/v1/recovery113/prepare')
    def recovery113_prepare():return jsonify(recovery113.prepare(body(),g.ctx))
    @app.post('/api/v1/recovery113/advance')
    def recovery113_advance():return jsonify(recovery113.advance(g.ctx, request_key=g.ctx['operation']))
    @app.get('/api/v1/recovery115')
    def recovery115_status():return jsonify(recovery115.status(g.ctx))
    @app.post('/api/v1/recovery115/prepare')
    def recovery115_prepare():return jsonify(recovery115.prepare(body(),g.ctx))
    @app.post('/api/v1/recovery115/advance')
    def recovery115_advance():return jsonify(recovery115.advance(g.ctx, request_key=g.ctx['operation']))
    @app.get('/api/v1/recovery114')
    def recovery114_status():return jsonify(recovery114.status(g.ctx))
    @app.post('/api/v1/recovery114/prepare')
    def recovery114_prepare():return jsonify(recovery114.prepare(body(),g.ctx))
    @app.post('/api/v1/recovery114/advance')
    def recovery114_advance():return jsonify(recovery114.advance(g.ctx, request_key=g.ctx['operation']))

    @app.get('/api/v1/session')
    def who():return jsonify({'csrf':session['csrf'],'mode':adapter.mode,'admin':g.ctx['admin'],'expires':session['expires'],'version':config.VERSION,'code_hash':config.CODE_HASH})
    @app.get('/api/v1/demo/expense')
    def expense_demo():
        if adapter.mode == 'LOCAL_OV':
            from expense_demo_replay import archived_expense, revised_record
            return jsonify(revised_record(archived_expense()))
        value=repo.get('public_demo','expense_receipt139') or repo.get('public_demo','expense_usd134')
        if not value:raise JTError('NOT_FOUND','The USD demonstration is not published yet.',404)
        from expense_demo_replay import published_draft, revised_record
        exhibit = dict(revised_record(value))
        exhibit.pop('guidance_draft', None)
        try:
            draft = published_draft(repo, value)
        except Exception as error:
            # The optional trace must not interrupt access to the published case results.
            app.logger.warning('Optional expense draft unavailable: %s', type(error).__name__)
        else:
            if draft:
                exhibit['guidance_draft'] = draft
        return jsonify(exhibit)

    @app.get('/assets/demo/expense-revision.js')
    def expense_revision_script():
        from expense_demo_replay import HUMAN_HASH, SOURCE_HASH, booking_only
        row = json.dumps(booking_only(), ensure_ascii=False)
        archive_origin = ' e.archive_origin = "GOOGLE_CLOUD";' if adapter.mode == 'LOCAL_OV' else ''
        return Response(
            '(() => { const e = window.JT_DEMO_EVIDENCE; const row = '+row+';'
            ' if (e?.source_hash !== '+json.dumps(SOURCE_HASH)+' || e.human_hash !== '+json.dumps(HUMAN_HASH)+') return;'
            +archive_origin+
            ' e.cases = e.cases.map(item => item.id === row.id ? row : item); })();',
            mimetype='application/javascript')

    @app.get('/assets/demo/expense-ja.js')
    def public_expense_translation():
        from expense_locale import JAPANESE
        return Response('window.JTExpenseJa = '+json.dumps(JAPANESE,ensure_ascii=False)+';',
                        mimetype='application/javascript')
    @app.get('/api/v1/demo/expense/sources/<version_hash>')
    def public_expense_source(version_hash):
        from html import escape
        from comparison_questions import public_record, public_approval
        from expense_locale import translated_lines
        record = public_record(repo, on_device=adapter.mode == 'LOCAL_OV')
        language = 'ja' if request.args.get('lang') == 'ja' else 'en'
        if version_hash == record['human_hash']:
            value = record['human_text']
            title = '承認された担当者の説明' if language=='ja' else 'Approved explanation'
            approval = public_approval(repo, record, language, on_device=adapter.mode == 'LOCAL_OV')
        elif version_hash == record['source_hash']:
            value = record['source']
            title = '当初の手順' if language=='ja' else 'Initial procedure'
            approval = {}
        else:
            raise JTError('NOT_FOUND', 'The published source version was not found.', 404)
        line = request.args.get('line',default=1,type=int)
        lines = value.splitlines()
        if line < 1 or line > len(lines):
            raise JTError('NOT_FOUND', 'The passage was not found in this version.', 404)
        def list_passages(values, lang, anchor):
            rows = ''.join('<li'+(' id="passage"' if anchor and n==line else '')+'>'+escape(s)+'</li>'
                           for n,s in enumerate(values,1))
            return '<ol lang="'+lang+'">'+rows+'</ol>'
        if language=='ja':
            translation = translated_lines(lines)
            passages = ('<p>日本語訳</p>'+list_passages(translation,'ja',True) if translation else
                        '<p id="passage">この版の記載は原文で確認できます。</p>')
            passages += '<details><summary>英語原文を読む</summary>'+list_passages(lines,'en',False)+'</details>'
        else:
            passages = list_passages(lines,'en',True)
        by = ''
        if approval:
            from comparison_answer import recorded_time
            stamp=recorded_time(approval.get('at'))
            by = '<p>'+('承認者' if language=='ja' else 'Approved by')+' · '+escape(approval['name'])+' · v'+str(approval['version'])+(' · '+escape(stamp) if stamp else '')+'</p>'
        page = ('<!doctype html><html lang="'+language+'"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
                '<title>'+title+' · Judgment Transfer</title><link rel="stylesheet" href="/assets/expense-comparison.css?v=1.0.52">'
                '<link rel="stylesheet" href="/assets/brand/japanese-type.css?v=ui87">'
                '<main class="jt-original"><h1>'+title+'</h1>'+by+passages+'</main></html>')
        return Response(page,mimetype='text/html')

    @app.post('/api/v1/comparison-questions')
    def ask_comparison():
        from comparison_questions import ask, prepare
        data = body()
        if adapter.mode == 'LOCAL_OV' and isinstance(repo, LocalRepository):
            with repo.read_snapshot():
                records = prepare(service, data, g.ctx)
        else:
            records = prepare(service, data, g.ctx)

        @mutation
        def answer():
            return ask(service, data, g.ctx, records)

        return answer()

    @app.post('/api/v1/demo/expense/publish')
    @mutation
    def publish_expense_demo():
        from expense_demo import publish
        return publish(service,body(),g.ctx)
    @app.post('/api/v1/workspaces')
    @mutation
    def workspace_create():return service.create_workspace(body(),g.ctx)
    @app.get('/api/v1/workspaces')
    def workspace_list():
        if adapter.mode != 'LOCAL_OV':
            raise JTError('NOT_FOUND', 'The local workspace list is unavailable.', 404)
        return jsonify({'workspaces': repo.workspaces_for(g.ctx['owner'])})

    @app.get('/api/v1/workspaces/<wid>')
    def workspace_get(wid):return jsonify(service.summary(wid,g.ctx))
    @app.get('/api/v1/workspaces/<wid>/reason-comparisons')
    def reason_overview(wid):
        from reason_comparison import overview
        return jsonify(overview(service,wid,g.ctx))

    @app.post('/api/v1/workspaces/<wid>/reason-comparisons/read')
    @mutation
    def reason_read(wid):
        from reason_comparison import read_note
        return read_note(service,wid,body(),g.ctx)

    @app.post('/api/v1/workspaces/<wid>/reason-comparisons')
    @mutation
    def reason_compare(wid):
        from reason_comparison import compare
        return compare(service,wid,body(),g.ctx)

    @app.get('/api/v1/workspaces/<wid>/fresh-checks')
    def fresh_check_history(wid):
        from fresh_check import history
        return jsonify(history(service,wid,g.ctx))
    @app.post('/api/v1/workspaces/<wid>/fresh-checks')
    def fresh_check_create(wid):
        from fresh_check import create
        # The record and its idempotency key are committed in the same transaction.
        return jsonify(create(service,wid,body(),g.ctx))
    @app.post('/api/v1/workspaces/<wid>/handoff-requests')
    def handoff_issue(wid):
        from handoff_packet import issue
        return jsonify(issue(service,wid,body(),g.ctx))
    @app.post('/api/v1/workspaces/<wid>/handoff-answers')
    def handoff_receive(wid):
        from handoff_packet import receive
        return jsonify(receive(service,wid,body(),g.ctx))
    @app.post('/api/v1/sources')
    @mutation
    def source_upload():
        file=request.files.get('file')
        if file is None:raise JTError('INVALID_INPUT','Choose a source file.')
        return service.add_source(request.form.get('workspace_id',''),file.filename,file.read(),file.mimetype,g.ctx,request.form.get('source_id') or None)
    @app.get('/api/v1/workspaces/<wid>/passages')
    def local_source_passages(wid):
        if adapter.mode != 'LOCAL_OV':
            raise JTError('NOT_FOUND', 'Local source passages are unavailable.', 404)
        from adapters.local_ov import Evidence
        sources = service.sources(service.workspace(wid, g.ctx))
        evidence = Evidence(sources, blobs)
        return jsonify({'passages':[evidence.ref(i) for i in range(1, len(evidence.entries)+1)]})

    @app.get('/api/v1/workspaces/<wid>/sources/<sid>/video')
    def cited_video(wid,sid):
        from video_evidence import read
        content,name=read(service,wid,sid,request.args.get('version_hash'),request.args.get('locator'),
                          request.args.get('record_id'),request.args.get('approval_version'),g.ctx)
        return send_file(io.BytesIO(content),mimetype='video/mp4',download_name=name,as_attachment=False)
    @app.get('/api/v1/workspaces/<wid>/sources/<sid>/image')
    def cited_image(wid,sid):
        from video_evidence import read_content, resolve_source
        source = resolve_source(service, wid, sid, request.args.get('version_hash'),
                                request.args.get('record_id'), request.args.get('approval_version'), g.ctx)
        if source['mime'] not in ('image/png', 'image/jpeg'):
            raise JTError('INVALID_INPUT', 'Select a PNG or JPEG source.')
        return send_file(io.BytesIO(read_content(service, source)),mimetype=source['mime'],download_name=source['name'])
    @app.get('/api/v1/workspaces/<wid>/sources/<sid>')
    def source_download(wid,sid):
        service.workspace(wid,g.ctx);source=service.source(wid,sid)
        return send_file(io.BytesIO(blobs.get(source['blob_id'])),mimetype=source['mime'],download_name=source['name'],as_attachment=True)
    @app.post('/api/v1/domains/draft')
    @mutation
    def domain_draft():return service.draft_domain(body(),g.ctx)
    @app.post('/api/v1/sources/extract')
    @mutation
    def source_extract():return service.extract_sources(body(),g.ctx)
    @app.get('/api/v1/workspaces/<wid>/condition-discussion')
    def condition_discussion_history(wid):
        from condition_chat import history
        return jsonify(history(service,wid,g.ctx))
    @app.post('/api/v1/workspaces/<wid>/condition-discussion')
    @mutation
    def condition_discussion_ask(wid):
        from condition_chat import ask
        return ask(service,wid,body(),g.ctx)
    @app.post('/api/v1/workspaces/<wid>/condition-discussion/<tid>/apply')
    @mutation
    def condition_discussion_apply(wid,tid):
        from condition_chat import apply
        return apply(service,wid,tid,body(),g.ctx)
    @mutation
    def synchronous_requirements_review():
        from requirements_review import review_requirements
        return review_requirements(service,body(),g.ctx)

    @app.post('/api/v1/requirements/review')
    def requirements_review():
        from review_legacy import previous_receipt, queue_configured, respond
        if not queue_configured():
            return synchronous_requirements_review()
        saved = previous_receipt(repo, g.ctx, request.path, request.get_data(cache=True), LEGACY_REVIEW_ERROR_STATUS)
        if saved is not None:
            return saved
        return respond(app.extensions['jt_review_jobs'], body(), g.ctx, g.request_id, LEGACY_REVIEW_ERROR_STATUS)
    @app.post('/api/v1/cases/read')
    @mutation
    def case_read():
        from case_intake import read_case
        file=request.files.get('file')
        if file is None:
            if not request.form.get('read_key'):raise JTError('INVALID_INPUT','Choose a case file.')
            return read_case(service,request.form,None,None,None,g.ctx)
        return read_case(service,request.form,file.filename,file.read(),file.mimetype,g.ctx)
    @app.post('/api/v1/cases/confirm')
    @mutation
    def case_confirm():
        from case_intake import confirm_case
        return confirm_case(service,body(),g.ctx)
    @app.post('/api/v1/history/fix')
    @mutation
    def history_fix():
        from history import fix_review,fix_result
        data=body()
        return fix_result(service,data,g.ctx) if data.get('run_id') else fix_review(service,data,g.ctx)
    @app.post('/api/v1/history/delete')
    @mutation
    def history_delete():
        from history import remove
        return remove(service,body(),g.ctx)
    @app.post('/api/v1/history/reset')
    @mutation
    def history_reset():
        from history import remove
        return remove(service,body(),g.ctx,reset=True)
    @app.get('/api/v1/workspaces/<wid>/history')
    def history_list(wid):
        from history import records
        return jsonify({'records':records(service,wid,g.ctx)})
    @app.get('/api/v1/history/<rid>')
    def history_get(rid):return jsonify(service.owned('history',rid,g.ctx))
    @app.get('/api/v1/history/<rid>/sources/<sid>')
    def history_source(rid,sid):
        record=service.owned('history',rid,g.ctx)
        source=next((s for s in record['source_metadata'] if s['source_id']==sid),None)
        if not source:raise JTError('NOT_FOUND','Source is not part of this finalized record.',404)
        return send_file(io.BytesIO(blobs.get(source['blob_id'])),mimetype=source['mime'],download_name=source['name'],as_attachment=True)
    @app.post('/api/v1/validation123/authorize')
    @mutation
    def validation_authorize():
        from validation123 import authorize
        return authorize(service,body(),g.ctx)
    @app.post('/api/v1/domains/approve')
    @mutation
    def domain_approve():return service.approve_domain(body(),g.ctx)
    @app.post('/api/v1/domains/rollback')
    @mutation
    def domain_rollback():return service.rollback(body(),g.ctx)
    @app.post('/api/v1/cases/import')
    @mutation
    def cases_import():return service.import_cases(body(),g.ctx)
    @app.post('/api/v1/workspaces/freeze')
    @mutation
    def freeze():return service.freeze(body(),g.ctx)
    @app.post('/api/v1/runs/plan')
    def run_plan():return jsonify(service.plan_run(body(),g.ctx))
    @app.post('/api/v1/runs')
    @mutation
    def run_create():return service.create_run(body(),g.ctx)
    @app.get('/api/v1/runs/<rid>')
    def run_get(rid):return jsonify(service.run_view(rid,g.ctx))
    @app.get('/api/v1/runs/<rid>/tasks/<tid>/followups')
    def case_followups(rid, tid):
        from followup import read
        return jsonify(read(service, rid, tid, g.ctx))

    @app.post('/api/v1/runs/<rid>/tasks/<tid>/followups')
    def add_case_followup(rid, tid):
        from followup import append
        return jsonify(append(service, rid, tid, body(), g.ctx))

    @app.get('/api/v1/runs/<rid>/handover')
    def run_handover(rid):
        from handover import reference
        return jsonify(reference(service,rid,g.ctx))
    @app.post('/api/v1/runs/<rid>/step')
    def run_step(rid):return jsonify(service.step(rid,g.ctx))
    @app.post('/api/v1/runs/<rid>/cancel')
    @mutation
    def run_cancel(rid):return service.cancel(rid,g.ctx)
    @app.post('/api/v1/questions')
    @mutation
    def question():return service.question(body(),g.ctx)
    @app.post('/api/v1/teachings')
    @mutation
    def teaching():return service.teach(body(),g.ctx)
    @app.post('/api/v1/teachings/recover')
    @mutation
    def teaching_recover():
        from teaching_evidence import recover_teaching
        return recover_teaching(service,body(),g.ctx)
    @app.post('/api/v1/teachings/<tid>/handoff-draft')
    @mutation
    def teaching_handoff_edit(tid):
        from teaching_handoff_edit import revise
        return revise(service,tid,body(),g.ctx)
    @app.post('/api/v1/teachings/<tid>/approve')
    @mutation
    def teaching_approve(tid):return service.approve_teaching(tid,body(),g.ctx)
    @app.get('/api/v1/comparisons/<before_id>/<after_id>')
    def comparison(before_id,after_id):
        from comparison import compare
        return jsonify(compare(service,before_id,after_id,g.ctx))
    @app.get('/api/v1/comparisons/<before_id>/<after_id>/evidence')
    def comparison_evidence(before_id, after_id):
        from comparison_questions import owned_comparison
        language = request.args.get('language', 'en')
        if language not in ('en', 'ja'):
            raise JTError('INVALID_INPUT', 'Choose Japanese or English.')
        try:
            cards, attempted, earlier, later = owned_comparison(service, before_id, after_id, g.ctx, language)
        except JTError as error:
            if error.code != 'COMPARISON_UNAVAILABLE':
                raise
            # Verify the pair again before distinguishing no verified attempts from incompatible runs.
            from comparison import compare_views
            left, right = [service.run_view(rid, g.ctx) for rid in (before_id, after_id)]
            if not compare_views(left, right, before_id, after_id)['comparable']:
                raise
            cards, attempted, earlier, later = [], len(right['tasks']), before_id, after_id
        if (earlier, later) != (before_id, after_id):
            raise JTError('INVALID_EVIDENCE', 'The saved records are not for this comparison.', 409)
        # Before v1.0.52 the collector did not verify the execution trace or input facts.
        required = {'case_id', 'repeat', 'before_id', 'after_id', 'condition_verified', 'facts_verified', 'sources'}
        if any(not required.issubset(card) for card in cards):
            cards = []
        return jsonify(before_run_id=earlier, after_run_id=later, attempted=attempted, cards=cards)

    @app.get('/api/v1/exports/<rid>')
    def export(rid):
        value=service.run_view(rid,g.ctx,True)
        return Response(json.dumps(value,ensure_ascii=False,indent=2),mimetype='application/json',headers={'Content-Disposition':f'attachment; filename="{rid}.json"'})
    return app

app=create_app()
if __name__=='__main__':app.run(host='127.0.0.1',port=int(os.getenv('PORT','8080')),debug=False)
