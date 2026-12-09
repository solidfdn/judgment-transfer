'use strict';
function jtCopy(literal) { return globalThis.JTLocale?.copy(literal) ?? literal; }
function jtCopyTemplate(parts,...values) { return parts.reduce((result,part,i)=>result+jtCopy(part)+(i<values.length?String(values[i]):''),''); }

const $=id=>document.getElementById(id);
const evaluationLogin=$('evaluation-login');
let visibleRunSnapshot=null, displayedPackageVersion=null;
let csrf='',admin='',ws=null,currentRun=null,beforeRun=null,afterRun=null,question=null,teaching=null,busy=false,recorded=false;
let operation=null,executingRun=false,stopRequested=false,cancelRequest=null,displayedWorkspace=null,savedWork=null,activeTab='sources';
let caseDraft=null,caseEdits=null,savedRuns=[],verifiedComparison=null,activeCodeHash='';
let selectedCaseIds=null,capacityPlan=null,capacitySequence=0;
let localDraftTimer=null, localDraftGeneration=0;
const escapeText=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const reviewJobs=window.JTReviewJobs.controller({api,workspace:()=>ws,admin:()=>Boolean(admin),busy:()=>busy||Boolean(cancelRequest),
 paint:paintReviewJob,apply:fresh=>{
  ws.requirements_review=fresh.requirements_review;ws.extraction=fresh.extraction;ws.goal=fresh.goal;ws.status=fresh.status;ws.review_job_id=fresh.review_job_id;
  syncSe100WorkspaceOption(ws);
  renderRequirements();updateNextStep();
 }});
function syncReviewControl(){
 if(busy)return;
 const changed=Boolean($('file').files.length||$('initial-explanation').value.trim());
 $('analyse').disabled=Boolean(ws?.frozen)||(!changed&&Boolean(reviewJobs.locked($('goal').value)));
}
function paintReviewJob(job,warning,verified,archived){
 const panel=$('review-job-panel');
 panel.hidden=!job&&!warning;
 syncReviewControl();window.JTWorkspaceProgress?.sync();
 if(panel.hidden)return;
 const copy=readCopy, retry=$('review-job-retry'), link=$('review-job-result');
 panel.dataset.state=job?.status||'unknown';retry.hidden=true;link.hidden=true;
 const previous=$('review-job-archive');previous.hidden=!archived;
 if(!archived){previous.open=false;delete previous.dataset.trace;}
 else if(previous.dataset.trace!==archived.trace_id+document.documentElement.lang){
  previous.dataset.trace=archived.trace_id+document.documentElement.lang;previous.querySelector('summary').textContent=copy('Read this request’s original result','この受付時点の整理結果を見る');
  previous.querySelector('div').innerHTML='<p>'+escapeText(archived.summary)+'</p>'+archived.checks.map(check=>'<article><p>'+escapeText(check.finding)+'</p>'+sourceReferences(check.source_refs,[])+'</article>').join('')+(archived.questions||[]).map(q=>'<p>'+escapeText(q.question)+'</p>').join('')+observationsGuide(archived.observations,null,[]);
 }
 let title, detail;
 if(warning){title=copy('Checking the review status','受付状況を確認しています');detail=copy('Your materials are saved. Check again from this workspace.','登録した資料は保存されています。この作業画面から状況を再確認できます。');}
 else if(job.status==='queued'){title=copy('Review received','資料整理・受付済み');detail=copy('Waiting for processing. You can close this tab and return to the same workspace.','処理の順番を待っています。このタブを閉じても、同じ作業画面で結果を確認できます。');}
 else if(job.status==='running'){title=copy('Review in progress','資料整理・処理中');detail=copy('When the review is saved, you can check the findings here.','整理結果が保存されると、ここから内容を確認できます。');}
 else if(job.status==='retrying'){title=copy('Retry scheduled','資料整理を再試行します');detail=copy('JT will resume this request automatically.','受付済みの依頼をJTが自動で再開します。');}
 else if(job.status==='completed'&&verified){
  const partial=(archived||ws?.requirements_review)?.review_status==='partial';
  title=partial?copy('Review complete · Check the flagged evidence','資料整理・完了（要確認項目あり）'):copy('Review complete','資料整理・完了');
  detail=copy('Read the findings and questions before preparing test conditions.','整理した内容と確認事項を読み、必要に応じて説明を補足できます。');
  if(archived)detail=copy('A later version of this work is available. The original findings for this request are saved below.','作業の状態が更新されています。下の「この受付時点の整理結果を見る」から当時の内容を確認できます。');
  else{link.textContent=copy('Open the saved review','保存した整理結果を見る');link.hidden=false;}
 }else if(job.status==='completed'){title=copy('Opening the saved review','保存した整理結果を確認しています');detail='';}
 else if(job.status==='stale'){title=copy('Review needs updating','現在の資料で再整理が必要です');detail=copy('The materials or saved work changed. Organize the current materials to continue.','資料や作業の状態が変わりました。現在の資料を確認し、再度整理してください。');}
 else{title=copy('Review stopped','資料整理が中断しました');
  const reason=job.error||{};
  detail=reason.code?serviceError(reason,reason.status||503,'/requirements/review').message:copy('Check the saved materials and request details.','保存済みの資料と受付状況を確認してください。');
  if(reason.retryable===true){retry.textContent=copy('Retry with these materials','同じ資料でやり直す');retry.hidden=false;}
 }
 const write=(id,text)=>{if($(id).textContent!==text)$(id).textContent=text;};
 write('review-job-title',title);write('review-job-message',detail);
 write('review-job-receipt',job?copy('Request ID · ','受付番号　')+job.job_id:'');
 const resume=$('review-job-link');resume.hidden=!job||Boolean(admin);
 if(!resume.hidden){resume.href=window.JTReviewJobs.returnURL(job.workspace_id,job.job_id).href;resume.textContent=copy('Link to this request','この依頼の再開リンク');}
}
$('review-job-result').onclick=()=>$('wb-review').open=true;
$('review-job-retry').onclick=()=>{if(!busy&&!$('analyse').disabled){$('analyse').dataset.retryReview='1';$('analyse').click();}};
for(const id of ['goal','initial-explanation'])$(id).addEventListener('input',syncReviewControl);
document.addEventListener('visibilitychange',()=>{
 reviewJobs.wake();
 if(!document.hidden)void updateDeviceReads();
 flushCaseReviewEdits();
});
window.addEventListener('pagehide',flushCaseReviewEdits);
window.addEventListener('online',flushCaseReviewEdits);
function paintNotice(){const n=$('notice');n.textContent=operation.message+(operation.started!==null?' · '+Math.floor((Date.now()-operation.started)/1000)+jtCopy('s elapsed'):'');n.className=operation.error?'error':'';$('notice-details').hidden=!operation.details;$('notice-technical').textContent=operation.details?JSON.stringify(operation.details,null,2):'';}
function notify(message,error=false,details=null){operation={message,error,details,started:busy?operation?.started??Date.now():null};$('notice-details').open=false;paintNotice();}
function serviceError(error={},status=null,path=''){
 const messages={
  SESSION_EXPIRED:jtCopy('Refresh this page to renew your session, then reopen your saved work.'),
  ORIGIN_MISMATCH:window.JTLocale?.language==='ja'?'同じJTのURLから画面を開き直して続けてください。':'Reopen the workspace from its original JT address before continuing.',
  CSRF_REQUIRED:jtCopy('Refresh this page, then open your saved work before making changes.'),
  UNAUTHORIZED:jtCopy('Administrator access could not be verified. Check the token with the application owner.'),
  ADMIN_REQUIRED:jtCopy('This option is for the evaluation administrator. Continue with the ordinary example cases, or ask the application owner for access.'),
  FORBIDDEN:jtCopy('You do not have access to this saved work. Use work created with your current access.'),
  NOT_FOUND:jtCopy('This saved item is not available with your current access. Check the saved workspace ID or start a new check.'),
  FRESH_CASE_DUPLICATE:jtCopy('A case with these facts has already been used in this workspace. Enter different case facts, or read a saved check below.'),
  FRESH_CHECK_LIMIT:error.message,
  HANDOVER_UNAVAILABLE:error.message || jtCopy('The original approval or case result could not be verified for this test.'),
  SOURCE_REQUIRED:jtCopy('Add the task owner’s instructions in step 1 before continuing.'),
  REVIEWER_REQUIRED:jtCopy('Enter the responsible person’s name before finalizing a record or starting a test.'),
  CONFIRMATION_REQUIRED:jtCopy('Confirm the history deletion before continuing.'),
  HISTORY_CHANGED:jtCopy('Decision history changed. Choose “Open history” again before deleting or resetting it.'),
  LIVE_REQUIRED:jtCopy('Reading new documents requires the AI-connected application. No simulated reading was substituted.'),
  EXTRACTION_REQUIRED:jtCopy('Choose “Organize the work” in step 1 to read the current files first.'),
  WORKFLOW_REQUIRED:jtCopy('Review and approve the work and its conditions in step 1 before continuing.'),
  CASES_REQUIRED:jtCopy('Add at least one example case in step 1 before testing the instructions.'),
  STALE:jtCopy('The instructions or approved guidance changed. Review the latest version in step 1, then start a new test.'),
  VERSION_CONFLICT:jtCopy('This page is showing an older version. Reopen your saved work and review the latest guidance before approving or continuing.'),
  FROZEN:jtCopy('This set of cases or instructions is locked for comparison. Start a new check to use different material or cases.'),
  FROZEN_EXPERIMENT:jtCopy('This saved evaluation used an earlier application or AI configuration. Read its results; a new formal evaluation needs a separate, unseen set of cases.'),
  RUN_PROTOCOL_CHANGED:jtCopy('This saved test used an earlier application or AI configuration and cannot continue. Read its results; start a new test for the updated application.'),
  CANCELLED:jtCopy('This test was stopped and cannot continue. Read the saved results, or start a new test.'),
  BUSY:jtCopy('A request is still being processed. Wait for it to finish, then reopen the saved result before continuing.'),
  REQUEST_INTERRUPTED:jtCopy('The connection ended before completion was confirmed. Reopen your saved work to check what was saved before trying the action again.'),
  IDEMPOTENCY_CONFLICT:jtCopy('This request conflicts with an earlier request. Reopen your saved work and check its latest state before continuing.'),
  IDEMPOTENCY_REQUIRED:jtCopy('The request could not be identified. Refresh this page and reopen your saved work before continuing.'),
  NO_TEACHING_CASE:jtCopy('A completed test must include a case that waited for review or gave an incorrect result. Try the original instructions, then check the results.'),
  INCOMPARABLE_CASES:readCopy('Choose cases that started in the same state and received the same first decision from JT.','同じ状態から試し、JTの最初の判断も同じだった2件を選んでください。'),
  TEACHING_LIMIT:jtCopy('This evaluation already has three approved explanations, its allowed limit. Review their results or start a separate check.'),
  HOLDOUT_ISOLATION:jtCopy('The formal evaluation cases cannot be used to draft guidance. Use the example cases from step 1.'),
  RULE_CONFLICT:jtCopy('The proposed guidance gives different actions for the same conditions. Resolve that conflict before approving it.'),
  SOURCE_ACTION_CONFLICT:readCopy('The materials prescribe different actions for the same condition. Open the source review to compare both passages, then either correct the materials or enter the applicable condition.', '同じ条件に対して、資料ごとに異なる対応が書かれています。「業務を整理する」で両方の根拠を確認し、正しい資料でやり直すか、適用する条件を入力してください。'),
  INVALID_EVIDENCE:jtCopy('The supporting material could not be verified. Reopen your saved work and review the current instructions before approving guidance.'),
  INPUT_TOO_LARGE:jtCopy('This file or saved record exceeds a size limit, or the file is empty. Check the file limits in step 1 and use a smaller supported file.'),
  INVALID_INPUT:jtCopy('Some information could not be accepted. Check the file, entered values or edited setup; the technical details identify the rejected item.'),
  MODEL_FAILED:jtCopy('AI did not return a usable answer. Review the saved result to see what completed before deciding how to continue.'),
  APP_DEADLINE:jtCopy('Processing took too long to confirm an action. Review the saved result to see what completed.'),
  DECISION_CYCLE:readCopy('The approved conditions would repeat a decision. Check which action should end the case or which information should change before the next decision.','同じ判断材料に戻るため、この案件の試行を停止しました。どの対応で終了するか、次の判断に使う情報がどう変わるかを確認してください。'),
  STEP_LIMIT:jtCopy('This case reached the allowed number of processing steps. Review its saved result and simplify the task before a separate test.'),
  LEASE_LOST:jtCopy('Another request took over processing this case. Reopen the saved result to check its current status.'),
  RUN_CAPACITY:error.message||jtCopy('Choose fewer cases to fit the remaining allowance.'),
  CALL_LIMIT:jtCopy('The allowed number of AI requests has been reached. You can still read saved results. Further testing needs the application owner’s review.'),
  COST_LIMIT:jtCopy('The allowed AI budget has been reached. You can still read saved results. Further testing needs the application owner’s review.'),
  REVIEW_QUEUE_UNAVAILABLE:readCopy('The request status could not be confirmed. Reopen this workspace to check the receipt.','受付状況を確認できませんでした。同じ作業画面を開き、受付番号と状態を確認してください。'),
  REVIEW_ACCOUNTING_UNAVAILABLE:window.JTLocale?.language==='ja'
   ?(error.retryable===true?'利用枠を確保できませんでした。保存済みの資料でやり直せます。':'AIの使用量を確認できず、資料整理を中断しました。資料は保存されています。技術情報に表示されたリクエストIDを管理者にお知らせください。')
   :(error.retryable===true?'Capacity could not be reserved. You can retry with your saved materials.':'The review stopped because AI usage could not be confirmed. Your materials are saved. Give the request ID in the technical details to the workspace administrator.'),
  RETRY_LIMIT:jtCopy('The allowed recovery attempts have been used. Read the saved results and ask the application owner to review the stopped test.'),
  CONTROLLED_STUDY:jtCopy('This saved evaluation is managed through the administrator’s evaluation procedure. Its results remain available to read.'),
  MODE_MISMATCH:jtCopy('This saved work uses a different processing mode. Read its exported results or create work in the current mode.'),
  MOCK_CUSTOM_WORKFLOW:jtCopy('Simulation mode cannot interpret new instructions or explanations. Use a supplied example, or ask the owner for access to the AI-connected application.'),
  MOCK_ANSWER:jtCopy('Simulation mode accepts only the explanation supplied with this example. Use that explanation, or use the AI-connected application for your own.'),
  NOT_READY:jtCopy('Review and approve the work and at least one explanation before locking the evaluation.'),
  FREEZE_REQUIRED:jtCopy('The evaluation administrator must lock the cases, expected answers and guidance before the formal comparison.'),
  LABELS_REQUIRED:jtCopy('The formal comparison needs saved expected answers for every case. Ask the evaluation administrator to complete that setup.'),
  INTERNAL_ERROR:jtCopy('The request did not complete as expected. Reopen your saved work and review what was saved before continuing.'),
  EDGE_MEDIA_UNAVAILABLE:readCopy('The local media tools are unavailable.','このSE100では画像や録画の読み取りに必要な機内ツールを利用できません。'),
  EDGE_MEDIA_UNREADABLE:readCopy('No usable text or speech could be read. Check the original file.','画像の文字や録画の音声を読み取れませんでした。原本を確認してください。'),
  EDGE_MEDIA_BUSY:readCopy('Another file is being read. Retry when it finishes.','別の資料を読み取っています。読み取りが終わってからもう一度お試しください。'),
  CONNECTION_FAILED:jtCopy('The application could not be reached. Check your connection, then reopen your saved work to see whether the request completed.'),
  UNREADABLE_RESPONSE:jtCopy('The application returned a response that could not be read. Reopen your saved work to check what was saved before continuing.')
 };
 const fileMessages={
  format:['Choose a TXT, text PDF, PNG, JPEG or MP4 file.','TXT、文字を選択できるPDF、PNG、JPEG、MP4のいずれかを選んでください。'],
  empty:['This file is empty. Choose a file that contains the instructions or evidence.','選択したファイルは空です。資料の内容を保存したファイルを選び直してください。'],
  size:['Choose a smaller file. The limits are 1 MiB for TXT, 5 MiB for PDF, 2 MiB for images and 10 MiB for MP4.','ファイルの容量が上限を超えています。TXTは1 MiB、PDFは5 MiB、画像は2 MiB、MP4は10 MiB以内のファイルを選んでください。'],
  format_mismatch:['Export the file again in its actual format and select that copy.','ファイル形式と拡張子が一致しません。元のアプリで使用する形式を指定して保存し、選び直してください。'],
  text_encoding:['Save the text file in UTF-8 and select it again.','文字コードをUTF-8にして保存し、選び直してください。'],
  blank_text:['Enter the instructions in the text file and save it before selecting it again.','テキストに空白や改行しかありません。内容を記入して保存し、選び直してください。'],
  pdf_locked:['Choose a PDF that opens without a password.','パスワード保護のかかっていないPDFを選んでください。'],
  pdf_pages:document.getElementById('se100-workspaces')
    ? ['Select a PDF containing 1 to 100 pages.','必要なページを1〜100ページのPDFにまとめて選び直してください。']
    : ['Select a PDF containing 1 to 10 pages.','必要なページを1〜10ページのPDFにまとめて選び直してください。'],
  pdf_text:['Select a PDF with selectable text, or upload a page as PNG or JPEG.','PDFから文字を読み取れません。文字を選択できるPDF、または該当ページのPNG・JPEGを選んでください。'],
  video_duration:['Select an MP4 video up to 60 seconds long.','必要な場面を60秒以内のMP4にして選び直してください。'],
  unreadable:['This file could not be read. Open the original, export a new copy and select it again.','ファイルを読み取れませんでした。元の資料を開き、新しいファイルとして保存して選び直してください。']
 };
 const fileMessage=fileMessages[error.file_issue];
 const message=(Array.isArray(fileMessage)?readCopy(...fileMessage):null)||messages[error.code]||'The request could not be completed. Reopen your saved work to check its latest state. Share the technical details with the application owner if the problem continues.';
 const result=new Error(message);result.details={code:error.code||'HTTP_'+status,message:error.message||'',request_id:error.request_id||null,status,path};
 if(typeof error.retryable==='boolean')result.details.retryable=error.retryable;
 return result;
}
function notifyError(error,prefix=''){const message=error instanceof SyntaxError?jtCopy('The file or edited data is not valid JSON. Check its format before trying again.'):error.message||jtCopy('The action could not be completed. Review the information on this page.');notify(prefix+message,true,error.details||null);}
function tab(name){$('examples').hidden=true;if(location.hash==='#examples'||location.hash==='#expense-comparison')history.replaceState(null,'','#workbench');activeTab=name;document.querySelectorAll('.panel').forEach(x=>x.hidden=x.id!==name);document.querySelectorAll('.workspace-tabs [data-tab]').forEach(button=>{
   const selected=button.dataset.tab===name;
   button.classList.toggle('active',selected);
   if(selected)button.setAttribute('aria-current','page');else button.removeAttribute('aria-current');
 });updateNextStep();if(name==='fresh-checks')window.JTFreshChecks?.open();}
document.querySelectorAll('.workspace-tabs [data-tab]').forEach(b=>b.onclick=()=>tab(b.dataset.tab));
let activeSession=null,sessionRequest=null,sessionPermission=null;
function sessionForTab(refresh=false){
 const permission=admin;
 if(sessionRequest&&sessionPermission===permission)return sessionRequest;
 if(!refresh&&activeSession&&sessionPermission===permission&&activeSession.expires*1000>Date.now()+5000){
  return Promise.resolve(activeSession);
 }
 if(sessionPermission!==permission)activeSession=null;
 sessionPermission=permission;
 const pending=requestApi('/session',null,'GET',null,'',permission).then(session=>{
  if(sessionRequest===pending){activeSession=session;csrf=session.csrf;}
  return session;
 }).finally(()=>{if(sessionRequest===pending)sessionRequest=null;});
 sessionRequest=pending;
 return pending;
}
async function requestApi(path,data,method,key,token,permission,keepOnClose=false){
 const headers={'X-JT-Language':document.documentElement.lang==='ja'?'ja':'en'};if(permission)headers['X-JT-Admin']=permission;
 if(method!=='GET'){headers['X-CSRF-Token']=token;headers['Idempotency-Key']=key;if(!(data instanceof FormData))headers['Content-Type']='application/json';}
 const body=method==='GET'?undefined:data instanceof FormData?data:JSON.stringify(data||{});
 const keepalive=keepOnClose&&typeof body==='string'&&new Blob([body]).size<=60*1024;
 let response;try{response=await fetch('/api/v1'+path,{method,headers,body,credentials:'same-origin',mode:'same-origin',redirect:'error',referrer:location.origin+'/',referrerPolicy:'same-origin',keepalive});}catch(error){throw serviceError({code:'CONNECTION_FAILED',message:error.message},null,path);}
 let result;try{result=await response.json();}catch(error){throw serviceError({code:'UNREADABLE_RESPONSE',message:error.message,request_id:response.headers?.get('X-Request-ID')},response.status,path);}
 const savedStepFailure = result.failed===true && result.task_id && /^\/runs\/[^/]+\/step$/.test(path);
 const savedReviewFailure = typeof result.job_id === 'string' && /^rj_[a-f0-9]{40}$/.test(result.job_id) &&
  typeof result.workspace_id === 'string' && /^ws_[a-f0-9]{32}$/.test(result.workspace_id) &&
  ['failed','stale'].includes(result.status) && typeof result.error?.code === 'string' &&
  ((method==='POST' && path==='/requirements/review-jobs') ||
   (method==='GET' && path==='/requirements/review-jobs/'+result.job_id));
 if(!response.ok||(result.error && !savedStepFailure && !savedReviewFailure))throw serviceError({...result.error,request_id:result.error?.request_id||response.headers?.get('X-Request-ID')},response.status,path);return result;
}
async function api(path,data,method='POST',key=null,keepOnClose=false){
 if(path==='/session'&&method==='GET')return sessionForTab();
 const permission=admin,session=await sessionForTab();
 const receipt=method==='GET'?null:(key||crypto.randomUUID());
 try{return await requestApi(path,data,method,receipt,session.csrf,permission,keepOnClose);}
 catch(error){
  const reason=error.details;
  if(method==='GET'||permission!==admin||reason?.status!==403||!['SESSION_EXPIRED','CSRF_REQUIRED'].includes(reason.code))throw error;
  // These two server responses are generated before any mutation is attempted.
  const latest=activeSession!==session&&activeSession&&sessionPermission===permission
   ?activeSession:await sessionForTab(true);
  return requestApi(path,data,method,receipt,latest.csrf,permission,keepOnClose);
 }
}
async function action(fn){
 if(busy||cancelRequest)return;busy=true;
 document.getElementById('operation-status')?.remove();
 document.getElementById('wizard-retry')?.remove();
 operation={message:jtCopy('Working on your request. Please wait for the result.'),error:false,started:Date.now()};paintNotice();
 const timer=setInterval(paintNotice,1000);
 const buttons=[...document.querySelectorAll('button')],disabled=buttons.map(b=>b.disabled);
 buttons.forEach(b=>b.disabled=true);document.body.setAttribute('aria-busy','true');
 try{const result=await fn();if(operation.message===jtCopy('Working on your request. Please wait for the result.'))notify(result?.status&&result.status!=='completed'?jtCopy('Progress saved. Some cases are not complete.'):jtCopy('Completed. See the result on this page.'));return result;}
 catch(e){notifyError(e);return {status:'failed'};}
 finally{clearInterval(timer);busy=false;operation.started=null;paintNotice();document.body.removeAttribute('aria-busy');buttons.forEach((b,i)=>b.disabled=disabled[i]);updateRunControls();}
}
function retryableWizardFailure(id,error){
 const path={'analyse':'/requirements/review','prepare-test':'/domains/draft','propose':'/teachings'}[id];
 const failure=error.details;
 if(failure?.code==='REVIEW_ACCOUNTING_UNAVAILABLE')return id==='analyse'&&failure.path===path&&failure.retryable===true;
 if(id==='analyse'&&failure?.path===path&&['MODEL_REVIEW_CITATION_INVALID','MODEL_REVIEW_INVALID'].includes(failure.code))return true;
 if(id==='prepare-test'&&failure?.path===path&&['MODEL_DRAFT_RULE_INVALID','MODEL_DRAFT_REFERENCE_INVALID'].includes(failure.code))return true;
 return path&&path===failure?.path&&(failure.status===503||failure.status===502||failure.status===504)
  &&!['CALL_LIMIT','COST_LIMIT'].includes(failure.code);
}
function offerWizardRetry(id,error){
 if(!retryableWizardFailure(id,error))return;
 const heldWorkspace=ws?.workspace_id,heldVersion=ws?.version,heldQuestion=question?.question_id;
 const ja=window.JTLocale?.language==='ja';
 const step=id==='analyse'?(ja?'資料の整理':'organizing the materials')
  :id==='prepare-test'?(ja?'判断条件案の作成':'drafting the conditions'):(ja?'追加説明の反映':'drafting the explanation');
 if(error.details.code==='MODEL_REVIEW_CITATION_INVALID'){
  error.message=ja?'AIが示した引用を資料の原文と照合できませんでした。資料は保存されています。「同じ資料でやり直す」で、該当箇所をAIに伝えて再確認できます。'
   :'A citation in the AI review could not be verified against your original material. Retry with these materials to have the AI recheck the flagged passage.';
 }else if(error.details.code==='MODEL_REVIEW_INVALID'){
  error.message=ja?'AIの整理結果に、確認項目の不足や形式の誤りがありました。「同じ資料でやり直す」で、該当箇所をAIに伝えて作り直せます。'
   :'The AI review contained missing or invalid entries. Retry with these materials to have the AI recheck the flagged entry.';
 }else if(error.details.code==='MODEL_DRAFT_REFERENCE_INVALID'){
  error.message=ja?'条件案に原文の場所を確認できない条件がありました。資料は保存されています。同じ資料で条件案を作り直せます。'
   :'A proposed condition refers to an unavailable source location. Your materials are saved. Generate the draft again from these materials.';
 }else if(error.details.code==='MODEL_DRAFT_RULE_INVALID'){
  error.message=ja?'AIの条件案に、対応先や適用条件が定まっていないルールが含まれていました。同じ資料を使い、確認で見つかった点をAIに伝えて作り直せます。'
   :'The AI proposed a rule with a missing condition or an undefined action. Try again with the same materials and the validation feedback.';
 }else if(error.details.code!=='REVIEW_ACCOUNTING_UNAVAILABLE'){
  error.message=ja?step+'が一時的に中断しました。資料と入力内容は保持されています。': 'The AI service temporarily stopped while '+step+'. Your materials and input are retained.';
 }
 const retry=document.createElement('button');
 retry.type='button';retry.className='secondary';retry.id='wizard-retry';
 retry.textContent=id==='propose'?(ja?'同じ説明でやり直す':'Retry with this explanation'):(ja?'同じ資料でやり直す':'Retry with these materials');
 retry.onclick=()=>{
  const control=$(id);
  if(busy||!control||control.disabled||!heldWorkspace||ws?.workspace_id!==heldWorkspace||ws?.version!==heldVersion||(id==='propose'&&question?.question_id!==heldQuestion))return;
  if(id==='analyse'&&['MODEL_REVIEW_CITATION_INVALID','MODEL_REVIEW_INVALID'].includes(error.details.code))control.dataset.retryReview='1';
  control.click();
 };
 $('notice').after(retry);
}
function bind(id,fn){
 $(id).onclick=()=>action(async()=>{
  try{return await fn();}
  catch(error){offerWizardRetry(id,error);throw error;}
 });
}
function modeLabel(mode){return mode==='LOCAL_OV'?(document.documentElement.lang==='ja'?'SE100 · 機内AI':'SE100 · Local AI'):mode==='LIVE'?jtCopy('AI testing'):mode==='MOCK'?jtCopy('Simulation'):humanize(mode);}
function showSession(s){csrf=s.csrf;if ($('se100-workspaces')) document.dispatchEvent(new Event('jt:workspace-list'));activeCodeHash=s.code_hash||'';displayedPackageVersion=s.version;$('mode').textContent=modeLabel(s.mode)+(s.admin?jtCopy(' · Administrator'):'');$('mode').classList.toggle('mock',s.mode==='MOCK');$('version').textContent=jtCopy('Version ')+s.version;}
async function sessionInfo(){const s=await api('/session',null,'GET');showSession(s);return s;}
function humanize(value){return JTUiCopy.humanize(value);}
function fieldLabel(domain,id){return JTUiCopy.field(domain,id).label;}
function displayValue(value){return JTUiCopy.value(value);}
function stateValue(value,domain=null,id=''){return JTUiCopy.state(domain,id,value);}
function actionDescription(domain,id){return JTUiCopy.action(domain,id);}
function stateDescription(state,domain){return Object.entries(state||{}).map(([id,value])=>`${fieldLabel(domain,id)}: ${stateValue(value,domain,id)}`).join(' · ')||jtCopy('No saved state');}
function conditions(rule,domain){
 const show=c=>JTUiCopy.condition(domain,c);
 return [rule.when.all.length?jtCopy('All of these must be true:\n')+rule.when.all.map(c=>'• '+show(c)).join('\n'):'',rule.when.any.length?(rule.when.all.length?jtCopy('At least one of these must also be true:\n'):jtCopy('At least one of these must be true:\n'))+rule.when.any.map(c=>'• '+show(c)).join('\n'):''].filter(Boolean).join('\n\n');
}
function localImageLink(ref,source,context){
 const wid=context.workspaceId||ws?.workspace_id;
 if(!source?.local_media||!/^image:1(?:#\d+)?$/.test(ref.locator)||!wid||!ref.version_hash)return '';
 const params=new URLSearchParams({version_hash:ref.version_hash});
 if(context.recordId)params.set('record_id',context.recordId);
 else if(Number.isInteger(context.approvalVersion))params.set('approval_version',context.approvalVersion);
 const url='/api/v1/workspaces/'+encodeURIComponent(wid)+'/sources/'+encodeURIComponent(ref.source_id)+'/image?'+params;
 return '<a href="'+escapeText(url)+'" target="_blank" rel="noopener">'+readCopy('Open original image','原本画像を開く')+'</a>';
}
function sourceReferences(refs,sources=[],context={}){
 if(!refs?.length)return jtCopy('<p class="muted">No source passage is linked to this point.</p>');
 return refs.map(ref=>{
   const source=sources.find(s=>s.source_id===ref.source_id);
   const point=/^(line|page|human):(\d+)#(\d+)$/.exec(ref.locator||'');
   const location=point?readCopy((point[1]==='line'?'Line '+point[2]:point[1]==='page'?'Page '+point[2]:'Task owner’s explanation')+', passage '+point[3],(point[1]==='line'?'第'+point[2]+'行':point[1]==='page'?'第'+point[2]+'ページ':'担当者の説明')+'・第'+point[3]+'区間'):String(ref.locator||jtCopy('Location unavailable')).replace(/^line:/,'Line ').replace(/^page:/,'Page ').replace(/^image:1$/,'Image').replace(/^seconds:/,'Seconds ').replace(/^human:1$/,'Task owner’s explanation');
   const name=source?.name||ref.source_id||jtCopy('Source');
   const older=ref.version_hash && source?.version_hash && ref.version_hash!==source.version_hash;
   const video=window.JTVideoCites?.control(ref,source,context)||'';
   const recognized=source?.local_media && ref.quote?'<p class="muted">'+readCopy('Read by on-device AI · Verify against the original','機内AIの読み取り結果 · 原本で確認')+'</p>':'';
   return '<div class="source-passage"><p class="muted">'+escapeText(name)+' · '+escapeText(location)+(older?jtCopy(' · earlier source version'):'')+'</p>'+recognized+(ref.quote?JTEvidenceText.html(ref.quote):'')+localImageLink(ref,source,context)+video+'</div>';
 }).join('');
}
function observationsGuide(observations,domain,sources,caseInputs=false){
 const labels={OBSERVED:jtCopy('Stated in the source'),INFERRED:jtCopy('AI inference — needs confirmation'),UNRESOLVED:jtCopy('Unresolved — needs clarification')};
 const label=observation=>{const match=/^source_statement_([0-9]+)$/.exec(observation.field_id);return match?readCopy('Source statement ','原文の記述 ')+match[1]:fieldLabel(domain,observation.field_id);};
 return observations?.length?'<details'+(caseInputs?' data-case-observations':'')+'>'+jtCopy('<summary>Source facts, AI inferences and unresolved points</summary>')+observations.map(o=>'<article><h4>'+escapeText(label(o))+'</h4><p><strong>'+escapeText(caseInputs&&o.status==='UNRESOLVED'&&o.source_refs?.length>1
   ?readCopy('Conflicting entries. Review both originals.','値が一致しません。両方の原本を確認してください。')
   :labels[o.status]||o.status)+'</strong>'+ (o.value===null?'':': '+escapeText(displayValue(o.value)))+'</p>'+sourceReferences(o.source_refs,sources)+'</article>').join('')+'</details>':'';
}
function recordedTokens(value){
 if(!Array.isArray(value.traces))return jtCopy('Load the full record');
 const traces=[...new Map(value.traces.map((t,i)=>[t.trace_id||String(i),t])).values()];
 let total=0,missing=0;
 for(const trace of traces)for(const a of trace.attempts||[]){
  const values=[a.input_tokens,a.output_tokens,a.thinking_tokens];
  if(values.every(n=>typeof n==='number'&&Number.isFinite(n)&&n>=0))total+=values.reduce((x,y)=>x+y,0);else missing++;
 }
 const expected=[...new Set(value.tasks.flatMap(t=>t.trace_ids||[]))];
 if(expected.some(id=>!traces.some(t=>t.trace_id===id)))return jtCopy('Incomplete trace records');
 return total.toLocaleString('en-US')+(missing?' recorded · '+missing+' attempt(s) unreported':'');
}
function measurementRows(rows){
 return rows.map(([title,value])=>{const m=value.metrics;return '<tr><td>'+escapeText(title)+'</td><td>'+percent(m.correct_completion_rate??null)+'</td><td>'+percent(m.correct_decision_rate??null)+'</td><td>'+(m.critical_errors??jtCopy('Unlabelled'))+'</td><td>'+escapeText(m.human_inputs??jtCopy('Not recorded'))+'</td><td>'+escapeText(recordedTokens(value))+'</td><td>'+(typeof m.latency_ms==='number'?(m.latency_ms/1000).toFixed(1)+' s':jtCopy('Not recorded'))+'</td></tr>';}).join('');
}
function renderRules(rules,domain=ws?.domain,sources=ws?.sources||[],context={}){return rules.map(r=>jtCopyTemplate`<article class="rule"><div class="rule-heading"><h3>${escapeText(actionDescription(domain,r.action_id))}</h3><span class="guide-status">${r.approved_by?jtCopy('Approved'):jtCopy('Draft — review needed')}</span></div><div class="rule-conditions">${escapeText(conditions(r,domain))}</div><p class="rule-action"><strong>Then:</strong> ${escapeText(actionDescription(domain,r.action_id))}</p><details><summary>Original wording and supporting instructions</summary><p><strong>Rule as written:</strong> ${escapeText(r.statement)}</p>${sourceReferences(r.source_refs,sources,context)}<p class="muted">When more than one rule matches, the recorded priority determines which applies. This rule has priority ${escapeText(r.priority)}.</p><details><summary>Original rule and source references</summary><pre>${escapeText(JSON.stringify(r,null,2))}</pre></details></details></article>`).join('')||jtCopy('<p>No conditions for taking an action have been added. Cases without a permitted action wait for review.</p>');}
function workflowGuide(domain,isDraft){
 const explanation=(ws?.teachings||[]).filter(x=>x.teaching.approval_state==='APPROVED'&&domain.source_hashes?.[x.source_id]).map(x=>JTEvidenceText.html(x.teaching.human_text)).join('');
 return jtCopyTemplate`<div class="guide-heading"><h3>${escapeText(JTUiCopy.title(domain))}</h3><span class="guide-status">${isDraft?jtCopy('Draft — not yet in use'):jtCopy('Approved · version ')+domain.version}</span></div><h4>The job</h4><p>${escapeText(JTUiCopy.goal(domain))}</p><h4>Information to check</h4><dl class="guide-fields">${domain.input_fields.map(f=>`<div><dt>${escapeText(fieldLabel(domain,f.field_id))}</dt><dd>${escapeText(JTUiCopy.field(domain,f.field_id).description)}${f.type==='boolean'?jtCopy(' <span class="muted">Yes / No / Not supplied</span>'):''}</dd></div>`).join('')}</dl>${explanation?jtCopy('<h4>The task owner’s explanation</h4>')+explanation:''}<h4>What to do in each situation</h4>${renderRules(domain.rules,domain,ws?.sources||[],isDraft?{}:{approvalVersion:domain.version})}<div class="guide-stop"><h4>When to stop and ask</h4><p>If the facts or permission needed for an action are missing, the case waits for review. The instruction for that situation is <strong>${escapeText(actionDescription(domain,domain.default_action_id))}</strong>.</p></div>`;
}
function intakePrimaryAction(){
 return ws?.sources?.length || $('file').files.length || $('initial-explanation').value.trim() ? 'analyse' : 'upload';
}
function updateNextStep(){
 let message=jtCopy('Add a file or explanation, then organize the work.');
 if(ws){
  if(ws.status==='STALE')message=jtCopy('Next: review the changed instructions and approve an updated guide.');
  else if(ws.draft?.base_version===ws.version&&ws.draft?.input_review_issues?.length)message=jtCopy('Next: revise the flagged inputs. The previous draft stays saved; nothing is approved.');
  else if(ws.draft?.base_version===ws.version&&ws.draft?.condition_review_issues?.length)message=readCopy('Check the flagged conditions against their sources before approval.','承認する前に、指摘された判断条件と原文を照合してください。');
  else if(ws.draft?.base_version===ws.version&&ws.draft?.action_completion_issues?.length)message=readCopy('Review where this case ends before requesting approval.','責任者に依頼する前に、案件の試行を終える箇所を確認してください。');
  else if(ws.draft&&ws.draft.base_version===ws.version)message=jtCopy('Next: check the work and its conditions below, then approve the conditions if they reflect the job.');
  else if(!ws.domain)message=ws.requirements_review?jtCopy('Review the questions below. Add an explanation, or prepare a practice test.'):jtCopy('Add a file or explanation, then choose “Organize the work”.');
  else if(!ws.dev_cases.length)message=jtCopy('The conditions are approved. Check a new case now, or add cases below to compare these instructions before and after an explanation.');
  else if(teaching?.approval_state==='DRAFT')message=jtCopy('Next: read the proposed guidance in step 2, then approve it if it matches your judgment.');
  else if(teaching?.approval_state==='APPROVED')message=jtCopy('Next: try the same cases with the approved guidance, then check each result.');
  else if(question)message=jtCopy('Next: answer the question in step 2 using your own experience.');
  else if(currentRun)message=jtCopy('Next: check the saved results. If the instructions left a gap, explain it in step 2.');
  else message=jtCopy('Next: try the original instructions on the example cases below.');
 }
 if(recorded)message=jtCopy('You are reading a saved result. No new case is being processed.');
 $('next-step').textContent=message;
 $('next-step').hidden=!ws&&!recorded;$('record-person').hidden=!ws||recorded;$('history-panel').hidden=!ws||recorded;
 syncConditionFiles();
 window.JTReasonComparison?.sync();
 $('workflow-card').hidden=!(ws?.domain||ws?.draft&&ws.draft.base_version===ws.version);
 $('cases-card').hidden=!ws?.domain;
 window.JTFreshChecks?.sync();
 window.JTWorkspaceProgress?.sync();
 // Visual emphasis only: existing availability, approvals and callbacks are unchanged.
 let primary=null;
 if(activeTab==='sources'){
  if(!ws)primary=intakePrimaryAction();
  else if(ws.frozen)primary=null;
  else if(ws.status==='STALE')primary='analyse';
  else if(ws.draft&&ws.draft.base_version===ws.version)primary=ws.draft.input_review_issues?.length?'revise-workflow':ws.draft.condition_review_issues?.length?'edit-flagged-conditions':'approve-workflow';
  else if(!ws.domain)primary=ws.requirements_review?'prepare-test':intakePrimaryAction();
  else if(!ws.dev_cases.length)primary='add-case';
  else if(!currentRun)primary='baseline';
 }else if(activeTab==='teach'&&ws&&!ws.frozen&&!recorded&&currentRun){
  primary=teaching?.approval_state==='DRAFT'?'approve-teaching':teaching?.approval_state==='APPROVED'?'replay':question?'propose':'ask';
 }else if(activeTab==='results'&&ws&&!ws.frozen&&!recorded&&currentRun)primary='next-teach';
 for(const id of ['new','upload','analyse','prepare-test','revise-workflow','edit-flagged-conditions','approve-workflow','add-case','baseline','ask','propose','approve-teaching','replay','next-teach'])$(id)?.classList.toggle('primary-action',id===primary);
}

// Recover unsent intake text in the same tab. Files and administrator inputs never enter this cache.
const intakeDraftKey = id => 'jt-intake-text:' + (id || 'new');
function readIntakeDraft(id) {
 if (evaluationLogin) return null;
 const key = intakeDraftKey(id);
 try {
  const draft = JSON.parse(sessionStorage.getItem(key));
  if (draft && Date.now() - draft.saved < 3600000 &&
      typeof draft.goal === 'string' && typeof draft.baseGoal === 'string' &&
      typeof draft.explanation === 'string') return draft;
  sessionStorage.removeItem(key);
 } catch { /* Disabled or unavailable browser storage must not interrupt intake. */ }
 return null;
}
function saveIntakeDraft() {
 if (evaluationLogin || recorded) return;
 const key = intakeDraftKey(displayedWorkspace);
 const goal = $('goal').value, explanation = $('initial-explanation').value;
 const baseGoal = ws?.workspace_id === displayedWorkspace ? ws.goal : '';
 try {
  if (goal === baseGoal && !explanation) sessionStorage.removeItem(key);
  else sessionStorage.setItem(key, JSON.stringify({goal, explanation, baseGoal, saved:Date.now()}));
 } catch { /* Intake still works when browser storage is full or disabled. */ }
}
function restoreIntakeDraft(id) {
 const draft = readIntakeDraft(id);
 if (!draft) return;
 // Keep server updates to an untouched goal when only an explanation was being typed.
 if (draft.goal !== draft.baseGoal) $('goal').value = draft.goal;
 $('initial-explanation').value = draft.explanation;
}
for (const id of ['goal','initial-explanation']) $(id).addEventListener('input', saveIntakeDraft);
// Switching between attaching and typing an initial source changes the available first action.
$('initial-explanation').addEventListener('input',()=>{
 if(activeTab!=='sources' || ws?.frozen || ws?.domain || ws?.draft || ws?.requirements_review)return;
 const primary=intakePrimaryAction();
 $('upload').classList.toggle('primary-action',primary==='upload');
 $('analyse').classList.toggle('primary-action',primary==='analyse');
});
function instructionMaterials(current){
 if(!$('local-draft-status')||!current||ws.frozen||ws.sources.length<2)return '';
 const previous=$('instruction-materials');
 const edited=previous?.dataset.workspace===ws.workspace_id&&previous.dataset.edited==='1';
 const selected=new Set(edited ? Array.from(previous.querySelectorAll('input:checked'),item=>item.value)
                              : ws.draft?.instruction_source_ids||[]);
 const choices=ws.sources.map(source=>'<div><label><input type="checkbox" value="'+escapeText(source.source_id)+'"'+
  (selected.has(source.source_id)?' checked':'')+'> '+escapeText(source.name)+'</label></div>').join('');
 return '<fieldset id="instruction-materials" data-workspace="'+escapeText(ws.workspace_id)+'"'+(edited?' data-edited="1"':'')+'><legend>'+
  readCopy('Sources for the conditions','判断条件の根拠に使う資料')+'</legend><p class="muted">'+
  readCopy('Select the policies and work instructions that define how to decide. Use case files when testing the conditions.',
           '判断の基準が書かれた規程や手順書を選びます。申請書や領収書など、個別案件の資料は案件の試行で使います。')+
  '</p>'+choices+'</fieldset>';
}
function renderRequirements(){
 const review=ws?.requirements_review,holder=$('requirements-review');holder.hidden=!review;$('wb-review').hidden=!review;
 if(!review){holder.innerHTML='';return;}
 const labels={purpose_scope:jtCopy('Purpose and scope'),required_information:jtCopy('Required information'),steps_operations:jtCopy('Steps and operations'),decision_conditions:jtCopy('Conditions and reasons'),exceptions_human_review:jtCopy('Exceptions and human review'),completion:jtCopy('Completion')};
 const statuses={documented:jtCopy('Documented'),needs_clarification:jtCopy('Needs clarification'),not_provided:jtCopy('Not provided')};
 const partial=review.review_status==='partial',ja=window.JTLocale?.language==='ja';
 const outstanding=partial?[...new Set((review.reference_issues||[]).filter(x=>x.aspect).map(x=>labels[x.aspect]).filter(Boolean))]:[];
 const current=ws.sources.length===Object.keys(review.source_hashes).length&&ws.sources.every(s=>review.source_hashes[s.source_id]===s.version_hash)&&review.goal===ws.goal;
 const reviewNotice=partial?'<div class="warning" role="status"><strong>'+
  (ja?'原文の確認が必要な項目があります':'Some points still need to be checked against the source')+
  '</strong>'+(outstanding.length?'<p>'+escapeText(outstanding.join(ja?'、':', '))+'</p>':'')+
  '<p>'+(ja?'確認が済んだ項目を保存しました。資料を補足するか、同じ資料を再整理できます。判断条件案は担当者の確認と責任者の承認を経て使います。':
    'Checked entries are saved. Add an explanation or review these materials again. Test conditions still require review and approval.')+'</p>'+
  (current&&!ws.frozen?'<button type="button" id="review-partial-retry" class="secondary">'+
   (ja?'同じ資料を再整理する':'Review these materials again')+'</button>':'')+'</div>':'';
 const hasLocalDraft=$('local-draft-status')&&ws.draft?.base_version===ws.version;
 const prepareLabel=hasLocalDraft?readCopy('Regenerate conditions','判断条件案を作り直す'):
  partial?(ja?'保存した資料から判断条件案を作る':'Draft test conditions from saved materials'):jtCopy('Prepare a practice test');
 holder.innerHTML='<p>'+escapeText(review.summary)+'</p>'+reviewNotice+(current?'':jtCopy('<p class="warning">The materials changed. Organize the work again to update this review.</p>'))+(review.questions.length?'<ol class="review-questions">'+review.questions.map(q=>'<li><strong>'+escapeText(q.question)+'</strong><p>'+escapeText(q.why_needed)+'</p><div class="review-source">'+sourceReferences(q.source_refs,ws.sources)+'</div>'+(current&&!ws.frozen?jtCopy('<a href="#initial-explanation">Add an explanation for this review</a>'):'')+'</li>').join('')+'</ol>':jtCopy('<p>No clarification question was returned. This does not establish that the work can be automated.</p>'))+jtCopy('<details><summary>Review all six perspectives</summary>')+review.checks.map(c=>'<article><h3>'+escapeText(labels[c.aspect])+'</h3><p class="muted">'+escapeText(statuses[c.status])+'</p><p>'+escapeText(c.finding)+'</p>'+sourceReferences(c.source_refs,ws.sources)+'</article>').join('')+'</details>'+observationsGuide(review.observations,ws.domain,ws.sources)+instructionMaterials(current)+'<button id="fix-review" class="secondary" '+(!current?'disabled':'')+jtCopy('>Finalize this review</button> <button id="prepare-test" class="secondary" ')+(!current||ws.frozen?'disabled':'')+'>'+prepareLabel+jtCopy('</button><p class="muted">Draft test conditions for your approval. Findings alone do not prove that AI can complete the work.</p>');
 const materials=$('instruction-materials');
 if(materials)materials.onchange=()=>{materials.dataset.edited='1';};
 if($('review-partial-retry'))$('review-partial-retry').onclick=()=>{
  if(busy)return;
  $('analyse').dataset.retryReview='1';$('analyse').click();
 };
 bind('fix-review',async()=>{await api('/history/fix',{workspace_id:ws.workspace_id,...recordPerson()});clearRecordNote();await refresh();notify(jtCopy('Review finalized. Its evidence, name, note and timestamp are saved in Decision history.'));});
 bind('prepare-test',async()=>{
  if($('local-draft-status'))return submitLocalDraft({});
  notify(jtCopy('Drafting conditions for your review…'));
  await api('/domains/draft',{workspace_id:ws.workspace_id,goal:ws.goal});
  await refresh();notify(jtCopy('Draft ready. Review the conditions before approving.'));
 });
}

function caseInput(caseId,value,task){
 if(task?.status==='COMPLETED' && task.receipt_ids?.length){
   const traceId=task.trace_ids?.at(-1);
   const input=(value.traces||[]).find(trace=>trace.trace_id===traceId)?.payload?.case;
   if(input?.case_id===caseId)return input;
   if(task.recorded_facts)return {case_id:caseId,facts:task.recorded_facts};
   return null;
 }
 return (value.traces||[]).find(trace=>trace.payload?.case?.case_id===caseId)?.payload.case||
   (ws?.workspace_id===value.run.workspace_id?ws.dev_cases.find(c=>c.case_id===caseId):null);
}
function caseSummary(c,fallback){return c?.title || JTUiCopy.summary(c,fallback);}
function caseFacts(c,domain){return '<dl class="case-facts">'+Object.entries(c?.facts||{}).map(([id,value])=>`<div><dt>${escapeText(fieldLabel(domain,id))}</dt><dd>${escapeText(displayValue(value))}</dd></div>`).join('')+'</dl>';}
function readCopy(en,ja){return window.JTLocale?.language==='ja'?ja:en;}
let pendingCaseFile=null;
let caseListTimer=null, caseListRequest=null;
const caseEditDrafts=new Map();
function caseReadPath(wid,did=''){
 return '/workspaces/'+encodeURIComponent(wid)+'/case-reads'+(did?'/'+encodeURIComponent(did):'');
}
async function submitLocalDraft(body){
 const wid=ws.workspace_id;
 const materials=$('instruction-materials');
 const chosen=materials ? Array.from(materials.querySelectorAll('input:checked'), item=>item.value) :
  ws.draft?.instruction_source_ids||ws.sources.map(source=>source.source_id);
 if(!chosen.length){
  $('wb-review').open=true;
  materials?.querySelector('input')?.focus();
  throw new Error(readCopy('Select the materials that define the decision conditions.', '判断条件の根拠となる規程や手順書を選択してください。'));
 }
 body={...body,instruction_source_ids:chosen};
 const job=await api('/workspaces/'+wid+'/draft-job',body);
 notify(readCopy('Condition draft request saved.','条件案の作成依頼を受け付けました。'));
 watchLocalDraft(wid,job);
}
function localDraftElapsed(job){
 let elapsed=job.elapsed_seconds;
 if(!Number.isInteger(elapsed)&&job.status==='running'&&Number.isFinite(job.started_at)&&job.started_at>0){
  elapsed=Math.floor(Date.now()/1000-job.started_at);
 }
 if(!Number.isInteger(elapsed)||elapsed<0)return '';
 const min=Math.floor(elapsed/60),sec=elapsed%60;
 return readCopy(`Elapsed ${min}m ${sec}s`,`経過 ${min}分${sec}秒`);
}
function localDraftProgress(job){
 if(job.status==='queued')return readCopy('Condition draft queued.','条件案は処理待ちです。');
 const parts=[readCopy('Preparing conditions','条件案を作成中')];
 if(Number.isInteger(job.total_passages)&&job.total_passages>0&&
    Number.isInteger(job.reviewed_passages)&&job.reviewed_passages>=0&&job.reviewed_passages<=job.total_passages){
  parts.push(readCopy(`${job.reviewed_passages} of ${job.total_passages} source passages reviewed`,
                      `原文${job.total_passages}区間のうち${job.reviewed_passages}区間を確認済み`));
 }else if(Number.isInteger(job.completed)&&job.completed>=0){
  parts.push(readCopy(`${job.completed} ${job.completed===1?'step':'steps'} complete (more may be added)`,
                      `${job.completed}工程完了（必要に応じて工程を追加）`));
 }
 return parts.join(' · ');
}
function watchLocalDraft(wid,known=null){
 const panel=$('local-draft-status');
 if(!panel)return;
 const message=$('local-draft-message'),clock=$('local-draft-elapsed');
 clearTimeout(localDraftTimer);
 const generation=++localDraftGeneration;
 panel.hidden=true;
 if(!wid)return;
 async function poll(provided){
  try{
   const job=provided??(await api('/workspaces/'+wid+'/draft-job',null,'GET')).job;
   if(generation!==localDraftGeneration||ws?.workspace_id!==wid)return;
   if(!job){panel.hidden=true;return;}
   const open=job.status==='running'||job.status==='queued';
   const materials=$('instruction-materials');
   if(materials && materials.dataset.edited!=='1' && Array.isArray(job.instruction_source_ids)){
    for(const choice of materials.querySelectorAll('input'))choice.checked=job.instruction_source_ids.includes(choice.value);
   }
   panel.hidden=false;
   const elapsed=localDraftElapsed(job);
   clock.textContent=elapsed?' · '+elapsed:'';
   if(open){
    const progress=localDraftProgress(job);
    if(message.textContent!==progress)message.textContent=progress;
    localDraftTimer=setTimeout(poll,2400);
   }else if(job.status==='completed'){
    message.textContent=jtCopy('Draft ready. Review the conditions before approving.');
    if(ws.draft?.draft_id!==job.draft_id){
     const fresh=await api('/workspaces/'+wid,null,'GET');
     if(generation===localDraftGeneration&&fresh.draft?.draft_id===job.draft_id){
      ws=fresh;renderWorkspace(true);
     }
    }
   }else{
    let detail=job.status==='stale'
      ?readCopy('The materials changed. Organize the current materials.','資料が変わりました。現在の資料を整理してください。')
      :readCopy('Drafting stopped.','条件案の作成が中断しました。');
    const error=job.error;
    if(error?.step)detail+=' '+readCopy('Step ','工程 ')+error.step;
    const phases={
     generation:readCopy('Model generation','機内AIの生成'),
     catalog_validation:readCopy('Field and action checks','項目・対応の確認'),
     json_parse:readCopy('Reading the generated response','生成結果の読み取り'),
     json_schema:readCopy('Checking the response format','生成形式の確認'),
     rule_validation:readCopy('Checking condition values','条件値の確認'),
     rule_merge:readCopy('Combining conditions','条件の統合'),
     rule_coverage:readCopy('Checking for supported rules','根拠のある条件の確認'),
     domain_validation:readCopy('Checking the workflow','業務全体の条件確認'),
    };
    if(error?.stage)detail+=' · '+(phases[error.stage]||error.stage);
    if(error?.passage_range?.length===2){
     const [first,last]=error.passage_range;
     detail+=' · '+readCopy('Evidence ','根拠番号 ')+first+(last!==first?'–'+last:'');
    }
    if(error?.message)detail+=' · '+error.message;
    if(error?.code)detail+=' ('+error.code+')';
    message.textContent=detail;
   }
  }catch(error){
   if(generation!==localDraftGeneration||ws?.workspace_id!==wid)return;
   panel.hidden=false;
   clock.textContent='';
   message.textContent=readCopy('Reconnecting to the saved draft request…','保存済みの条件案の受付状況を確認中…');
   localDraftTimer=setTimeout(poll,4800);
  }
 }
 void poll(known);
}
function adoptDeviceCaseDraft(draft){
 const did=draft.case_draft_id;
 let entry=caseEditDrafts.get(did);
 if(!entry||(!entry.saving&&entry.values===entry.saved&&entry.revision!==(draft.review_revision??0))){
  const values=draft.review_input?{...draft.review_input,workspace_id:draft.workspace_id}:null;
  entry={did,wid:draft.workspace_id,permission:admin,revision:draft.review_revision??0,values,saved:values};
  caseEditDrafts.set(did,entry);
 }
 caseDraft=draft;caseEdits=entry.values;
}
function paintCaseReviewSave(entry){
 const status=$('case-review-save-status'),retry=$('case-review-save-retry');
 if(!status||caseDraft?.case_draft_id!==entry.did)return;
 const messages={
  pending:readCopy('Saving your review on the SE100…','入力途中の内容をSE100に保存しています…'),
  saved:readCopy('Your review entries are saved on the SE100.','入力途中の内容をSE100に保存しました。'),
  error:readCopy('Your latest entries are still in this tab. Retry saving them.','直近の入力はこの画面に残っています。再保存してください。'),
  conflict:readCopy('Another tab saved newer entries. The entries in this tab are still here.','別の画面で保存内容が更新されました。この画面の入力は残っています。'),
 };
 status.textContent=messages[entry.error||(entry.values!==entry.saved?'pending':entry.revision?'saved':'')]||'';
 retry.hidden=entry.error!=='error';
}
async function saveCaseReviewEdits(entry){
 if(entry.saving||entry.values===entry.saved||entry.permission!==admin||entry.error==='conflict')return;
 clearTimeout(entry.timer);
 const values=entry.values;
 const {workspace_id,...input}=values;
 entry.saving=true;entry.error='';paintCaseReviewSave(entry);
 try{
  const {review_revision}=await api(caseReadPath(entry.wid,entry.did)+'/review',
   {revision:entry.revision,input},'POST',null,true);
  entry.revision=review_revision;entry.saved=values;
 }catch(error){
  entry.error=error.details?.code==='VERSION_CONFLICT'?'conflict':'error';
 }finally{
  entry.saving=false;
  if(caseEditDrafts.get(entry.did)===entry){
   paintCaseReviewSave(entry);
   if(!entry.error&&entry.values!==entry.saved)void saveCaseReviewEdits(entry);
  }
 }
}
function flushCaseReviewEdits(){
 for(const entry of caseEditDrafts.values())void saveCaseReviewEdits(entry);
}
function renderDeviceReads(panel,rows,wid){
 const signature=JSON.stringify(rows);
 if(panel.dataset.reads===signature)return;
 panel.dataset.reads=signature; panel.replaceChildren();
 for(const row of rows){
  const item=document.createElement('div');item.className='source-passage';
  const label=document.createElement('p');
  const title=document.createElement('strong');title.textContent=row.files.join(' / ');
  const captions={
   QUEUED:readCopy('Waiting to read','読み取りの順番待ち'),
   READING:readCopy('Reading on SE100','SE100で読み取り中'),
   DRAFT:readCopy('Ready for review','読み取り完了・確認できます'),
   READ_FAILED:readCopy('Reading interrupted','読み取りが中断しました'),
   STALE:readCopy('Conditions changed since this read','読み取り後に承認済み条件が変わりました'),
   LOCKED:readCopy('Not included in the started test. Originals are available below.','開始済みの検証には含まれていません。原本を確認できます。'),
  };
  label.append(title,'　',captions[row.status]||'');item.append(label);
  for(const source of row.sources||[])item.append(originalCaseFileLink(source),' ');
  if(row.status==='DRAFT'||row.status==='READ_FAILED'){
   const button=document.createElement('button');button.type='button';button.className='secondary';
   button.textContent=row.status==='DRAFT'?readCopy('Review this case','この案件を確認する'):readCopy('Retry from saved originals','保存した原本から再試行');
   button.setAttribute('aria-label',button.textContent+' · '+row.files.join(' / '));
   button.onclick=()=>action(async()=>{
    if(ws?.workspace_id!==wid)return;
    const path=caseReadPath(wid,row.case_draft_id);
    if(row.status==='READ_FAILED'){
     await api(path+'/retry',{});
     notify(readCopy('Reading will resume from the saved files.','保存した原本から読み取りを再開します。'));
     void updateDeviceReads();
    }else{
     const draft=await api(path,undefined,'GET');
     if(ws?.workspace_id!==wid||draft.status!=='DRAFT')return;
     adoptDeviceCaseDraft(draft);
     renderCaseEditor();
     $('case-form')?.querySelector('summary')?.focus();
     notify(readCopy('Check the facts against their originals before saving the case.','原本を確認し、案件を確定してください。'));
    }
   });
   if(row.status==='READ_FAILED'&&['STALE','FROZEN'].includes(row.error_code)){
    label.append('　',readCopy('Use the current approved workspace for these files.','現在の承認済みの作業画面で資料を確認してください。'));
   }else item.append(button);
  }
  panel.append(item);
 }
}
async function updateDeviceReads(){
 const wid=ws?.workspace_id;
 const panel=$('device-case-reads');
 if(!wid||!panel)return;
 if(caseListRequest?.wid===wid&&caseListRequest.panel===panel)return caseListRequest.promise;
 const request={wid,panel};
 request.promise=(async()=>{
  let repeat=false;
  try{
   const {reads}=await api(caseReadPath(wid),undefined,'GET');
   repeat=reads.some(row=>row.status==='READING'||row.status==='QUEUED');
   if(ws?.workspace_id===wid&&$('device-case-reads')===panel)renderDeviceReads(panel,reads,wid);
  }catch(error){
   repeat=true;
   if(ws?.workspace_id===wid&&$('device-case-reads')===panel&&!panel.hasChildNodes()){
    panel.textContent=readCopy('Reconnecting to saved case reads…','保存した読み取り状況への接続を確認しています。');
   }
  }finally{
   if(caseListRequest===request)caseListRequest=null;
   if(ws?.workspace_id===wid&&$('device-case-reads')===panel){
    clearTimeout(caseListTimer);
    if(repeat&&!document.hidden)caseListTimer=setTimeout(updateDeviceReads,2400);
   }
  }
 })();
 caseListRequest=request;
 return request.promise;
}
function mountDeviceReads(anchor){
 const readings=document.createElement('div');
 readings.id='device-case-reads';readings.setAttribute('aria-live','polite');
 anchor.after(readings);
 void updateDeviceReads();
}
function queueDeviceCase(files){
 const wid=ws.workspace_id,stratum=$('case-kind').value;
 return action(async()=>{
  if(files.length>10)throw Error(readCopy('Select up to ten files for one case.','1案件につき10ファイルまで選択できます。'));
  const storage='jt-device-upload:'+wid;
  const signature=JSON.stringify([stratum,files.map(f=>[f.name,f.size,f.lastModified])]);
  let previous;
  try{previous=JSON.parse(sessionStorage.getItem(storage));}catch{}
  const key=previous?.signature===signature?previous.key:crypto.randomUUID();
  sessionStorage.setItem(storage,JSON.stringify({signature,key}));
  const data=new FormData();
  data.append('workspace_id',wid);data.append('read_key',key);data.append('stratum',stratum);
  for(const file of files)data.append('file',file);
  try{
   await api('/case-reads',data);
  }catch(error){
   if([400,413,415,422].includes(error.details?.status)||error.details?.code==='IDEMPOTENCY_CONFLICT'){
    sessionStorage.removeItem(storage);
   }
   throw error;
  }
  sessionStorage.removeItem(storage);
  notify(readCopy('Originals saved. You can reopen this workspace while SE100 reads them.','原本を保存しました。画面を閉じても、同じ作業画面から読み取り状況を確認できます。'));
  void updateDeviceReads();
 });
}
function caseReadStorage(){return 'jt-case-read:'+ws.workspace_id;}
function pendingCaseRead(){
 try{return JSON.parse(sessionStorage.getItem(caseReadStorage()));}catch{return null;}
}
function finishCaseRead(){
 sessionStorage.removeItem(caseReadStorage());
 pendingCaseFile=null;
}
function showCaseRetry(){
 const pending=pendingCaseRead();if(!pending||(pending.draftId&&pending.draftId===caseDraft?.case_draft_id))return;
 const box=document.createElement('div');box.className='source-passage';box.id='case-recovery';
 const note=document.createElement('p');
 note.textContent=readCopy('Pending case file: ','読取りを再開できる案件資料　')+pending.name;
 const retry=document.createElement('button');retry.type='button';retry.className='secondary';
 const needsFile=pending.needsFile&&pendingCaseFile?.key!==pending.key;
 retry.textContent=needsFile?readCopy('Select the original file','同じ資料を選び直す'):readCopy('Resume reading this file','この資料の読取りを再開する');
 retry.onclick=()=>{if(needsFile)$('case-file').click();else readPendingCase(pending);};
 box.append(note,retry);$('read-case-file').after(box);
}
function caseReadFailure(draft) {
 let message;
 if (draft?.read_failure === 'MODEL_FAILED') message = readCopy('Automatic reading failed.', '自動読取りが完了しませんでした。');
 else if (draft?.read_failure === 'MODEL_UNVERIFIED') message = readCopy('The model’s reading could not be verified against the original.', 'モデルの読取り結果を原本と照合できませんでした。');
 else if (draft?.unreadable_sources?.length) message = readCopy('Some originals need manual review.', '手作業での確認が必要な原本があります。');
 else return '';
 if (draft?.unreadable_sources?.length && draft.read_failure) {
  message += readCopy(' Some originals also need manual review.', '手作業での確認が必要な原本もあります。');
 }
 if (draft.observations?.some(item => item.status === 'OBSERVED' && item.value != null && item.source_refs?.length)) {
  message += readCopy(' Fields verified directly from the original were prefilled.', '原文から直接確認できた項目には、その値を初期入力しました。');
 }
 return message;
}
function readPendingCase(pending){
 return action(async()=>{
  const data=new FormData();
  data.append('workspace_id',ws.workspace_id);data.append('read_key',pending.key);data.append('stratum',pending.stratum);
  // The file is optional after reload because a reserved draft retains its verified source.
  if(pendingCaseFile?.key===pending.key)data.append('file',pendingCaseFile.file);
  notify(jtCopy('Reading the case file…'));
  try{
   const result=await api('/cases/read',data);
   pending.draftId=result.case_draft_id;delete pending.needsFile;
   sessionStorage.setItem(caseReadStorage(),JSON.stringify(pending));
   caseDraft=result;caseEdits=null;pendingCaseFile=null;renderCaseEditor();
   const failure = caseReadFailure(result);
   notify(failure
     ? failure + readCopy(' The original is saved for manual review.', '保存した原本を確認してください。')
     : jtCopy('Read complete. Check each fact, its evidence and the starting state, then confirm the case.'));
  }catch(error){
   const code=error.details?.code,status=Number(error.details?.status);
   if(code==='CASE_FILE_REQUIRED'){
    // The upload ended before storage acknowledged the bytes.
    pending.needsFile=true;sessionStorage.setItem(caseReadStorage(),JSON.stringify(pending));
    error.message=readCopy('Select the same file to resume this read.','同じ資料を選び直すと、読取りを再開できます。');
   }else if(!['BUSY','CASE_EXTRACTION_UNVERIFIED','LEASE_LOST','CONNECTION_FAILED','REQUEST_INTERRUPTED','UNREADABLE_RESPONSE','SESSION_EXPIRED','CSRF_REQUIRED','CALL_LIMIT','COST_LIMIT'].includes(code)&&!(status>=500)){
    finishCaseRead();
   }
   if(pendingCaseRead()&&!['CASE_FILE_REQUIRED','CALL_LIMIT','COST_LIMIT','SESSION_EXPIRED','CSRF_REQUIRED'].includes(code)){
    if(code==='CASE_EXTRACTION_UNVERIFIED'){
     error.message=readCopy('The extracted values could not be verified against this file. Resume the read, or enter the case facts manually.','読み取った値と資料の記載を照合できませんでした。読取りを再開するか、資料を確認して案件の情報を入力してください。');
    }else error.message=code==='BUSY'?readCopy('This file is still being read. Use Resume to check the result shortly.','この資料を読み取っています。少し待って「この資料の読取りを再開する」を押すと、結果を確認できます。'):readCopy('Reading stopped. Select Resume reading this file to continue with the same case.','読取りが中断しました。「この資料の読取りを再開する」で同じ案件から続けられます。');
   }
   renderCaseEditor();throw error;
  }
 });
}

function originalCaseFileLink(source) {
 const link = document.createElement('a');
 link.textContent = readCopy('Download original · ', '原本をダウンロード：') + source.name;
 link.href = '/api/v1/workspaces/' + encodeURIComponent(ws.workspace_id) + '/sources/' + encodeURIComponent(source.source_id);
 link.download = source.name;
 if (admin) link.onclick = event => {
  event.preventDefault();
  return action(async () => {
   const response = await fetch(link.href, {credentials:'same-origin', headers:{'X-JT-Admin':admin}});
   if (!response.ok) throw Error(readCopy('The original file could not be downloaded.', '原本をダウンロードできませんでした。'));
   const url = URL.createObjectURL(await response.blob());
   const local = document.createElement('a');
   local.href = url;
   local.download = source.name;
   local.click();
   setTimeout(() => URL.revokeObjectURL(url), 1000);
  });
 };
 return link;
}

function bindReviewedCaseValues(holder, draft, fields) {
 const articles = holder.querySelectorAll('[data-case-observations] > article');
 const observations = draft.observations || [];
 let candidates = 0;
 const sourceMatches = ref => Boolean(ref?.locator && ref.quote?.trim() && ref.version_hash &&
  draft.sources.some(source => source.source_id === ref.source_id && source.version_hash === ref.version_hash));
 for (const [index, obs] of observations.entries()) {
  if (obs.status !== 'INFERRED' || obs.value == null || !articles[index] ||
      !obs.source_refs?.length || !obs.source_refs.every(sourceMatches) ||
      observations.filter(other => other.field_id === obs.field_id).length !== 1) continue;
  const position = fields.findIndex(field => field.field_id === obs.field_id);
  const field = fields[position];
  if (!field || typeof obs.value !== field.type ||
      (field.type === 'number' && !Number.isFinite(obs.value)) ||
      (field.type === 'string' && !obs.value.trim())) continue;
  const input = holder.querySelector('#case-fact-' + position);
  if (!input) continue;
  const button = document.createElement('button');
  button.type = 'button';
  button.className = 'secondary';
  const label = fieldLabel(ws.domain, field.field_id);
  button.textContent = readCopy('Use this value for “' + label + '”', 'この候補を「' + label + '」に入力');
  button.setAttribute('aria-controls', input.id);
  const sync = () => { button.disabled = input.value !== '' || input.validity.badInput; };
  input.addEventListener('input', sync);
  button.onclick = () => {
   if (busy || input.value !== '' || input.validity.badInput) return;
   input.value = String(obs.value);
   input.dispatchEvent(new Event('input', {bubbles:true}));
   input.focus();
  };
  sync();
  articles[index].append(button);
  candidates++;
 }
 if (candidates) {
  const summary = holder.querySelector('[data-case-observations] > summary');
  summary.textContent = readCopy('Review the suggested values (' + candidates + ') and their evidence',
   '入力候補（' + candidates + '項目）と根拠を確認する');
  for (const source of draft.sources) summary.after(originalCaseFileLink(source));
 }
}
function renderCaseEditor(){
 const holder=$('case-editor');
 if(!ws||ws.sample){holder.innerHTML='';return;}
 if(!ws.domain){holder.innerHTML=jtCopy('<p class="muted">Approve the work and its conditions to add example cases.</p>');return;}
 const device=ws.mode==='LOCAL_OV';
 if(ws.frozen||ws.run_ids.length){
  holder.innerHTML=jtCopy('<p class="muted">These cases are fixed so the before-and-after checks use the same inputs. Start a new check to use a different set.</p>');
  if(device)mountDeviceReads(holder.firstElementChild);
  return;
 }
 const sameDraft=caseDraft?.workspace_id===ws.workspace_id;
 if(!sameDraft)caseDraft=null;
 if(caseEdits?.workspace_id!==ws.workspace_id)caseEdits=null;
 const control=(field,group,index)=>{const id=`case-${group}-${index}`;return `<div class="case-input"><label for="${id}">${escapeText(fieldLabel(ws.domain,field.field_id))}</label><p id="${id}-help" class="muted">${escapeText(JTUiCopy.field(ws.domain,field.field_id).description)}</p>${field.type==='boolean'?jtCopyTemplate`<select id="${id}" aria-describedby="${id}-help"><option value="">Not supplied</option><option value="true">Yes</option><option value="false">No</option></select>`:jtCopyTemplate`<input id="${id}" type="${field.type==='number'?'number':'text'}" ${field.type==='number'?'step="any"':''} aria-describedby="${id}-help" placeholder="Not supplied">`}</div>`;};
 holder.innerHTML=jtCopyTemplate`<input id="case-file" class="native-file-input" tabindex="-1" aria-hidden="true" type="file" accept="${escapeText($('file').accept)}"><button id="read-case-file" class="secondary">Read a case file</button><p class="muted">Upload one case and its supporting evidence in a single file. Review the extracted facts before saving.</p>${caseDraft&&!caseDraft.read_failure?'<p><strong>'+readCopy('Read: ','読取り済み：')+escapeText(caseDraft.sources.map(source=>source.name).join(' / '))+'</strong></p>':''}<details id="case-form" ${caseDraft?'open':''}><summary>${caseDraft?jtCopy('Review the facts and starting state'):jtCopy('Or enter an example manually')}</summary><label for="case-title">${readCopy('Case name or reference (optional)','案件名・案件番号（任意）')}</label><input id="case-title" type="text" maxlength="160"><label for="case-description">Describe the situation</label><textarea id="case-description" rows="2" maxlength="4000" placeholder="What has happened, and what needs deciding?"></textarea><label for="case-kind">What kind of example is this?</label><select id="case-kind"><option value="normal">A routine case</option><option value="transfer">A case the instructions may not cover</option><option value="must_hold">A case that should wait for more information</option></select><h4>Facts about this case</h4><p class="muted">Blank means not supplied. Inferences and unresolved values are left blank.</p><div class="case-form-grid">${ws.domain.input_fields.map((f,i)=>control(f,'fact',i)).join('')}</div>${caseDraft?observationsGuide(caseDraft.observations,ws.domain,caseDraft.sources,true):''}<h4>Before any action</h4><p class="muted">Enter the case’s current state. These values are not chosen for you.</p><div class="case-form-grid">${ws.domain.state_fields.map((f,i)=>control(f,'state',i)).join('')}</div><button id="add-case" class="secondary">${caseDraft?jtCopy('Confirm facts and save case'):jtCopy('Save this example case')}</button></details><p class="muted">Select the saved cases to compare before and after the change.</p>`;
 if(device){
  $('case-file').multiple=true;
  const upload=$('read-case-file');
  upload.textContent=readCopy('Read case materials','案件資料を読み取る');
  upload.nextElementSibling.textContent=readCopy('Select up to 10 files (20 MiB) per case. This workspace holds up to 100 cases and 100 MiB of case files.',
    '1案件につき10ファイル・合計20 MiBまで登録できます。この作業領域には最大100案件、案件資料を合計100 MiBまで保存できます。');
  mountDeviceReads(upload.nextElementSibling);
  const entry=caseDraft&&caseEditDrafts.get(caseDraft.case_draft_id);
  if(entry){
   const status=document.createElement('p'),retry=document.createElement('button');
   status.id='case-review-save-status';status.setAttribute('role','status');
   retry.id='case-review-save-retry';retry.type='button';retry.className='secondary';
   retry.textContent=readCopy('Retry saving your entries','入力途中の内容を再保存');
   retry.onclick=()=>void saveCaseReviewEdits(entry);
   $('add-case').before(status,retry);paintCaseReviewSave(entry);
  }
 }
 const vals=caseEdits||caseDraft?.case;
 const filename=caseDraft?.sources?.[0]?.name || '';
 const failure = caseReadFailure(caseDraft);
 if (failure) {
  const notice = document.createElement('p');
  notice.className = 'warning';
  notice.textContent = failure + readCopy(' Review the original and enter the facts you can verify. Leave any unknown fields blank.',
    '原本を確認し、確かめられた項目を入力してください。不明な項目は空欄にできます。');
  for(const source of caseDraft.sources)notice.append(' ',originalCaseFileLink(source));
  $('case-form').before(notice);
 }
 $('case-title').value=vals?.title ?? filename.replace(/\.[^.]+$/,'').slice(0,160);
 if(vals){$('case-description').value=vals.raw_text||'';$('case-kind').value=vals.stratum||'normal';for(const [group,key,defs] of [['fact','facts',ws.domain.input_fields],['state','initial_state',ws.domain.state_fields]])defs.forEach((f,i)=>{$(`case-${group}-${i}`).value=vals[key]?.[f.field_id]??'';});}
 const read=(fields,group,validate=true)=>Object.fromEntries(fields.map((f,i)=>{const input=$(`case-${group}-${i}`),raw=input.value.trim();let value=raw===''?null:f.type==='boolean'?raw==='true':f.type==='number'?Number(raw):raw;if(validate&&(input.validity?.badInput||f.type==='number'&&value!==null&&!Number.isFinite(value)))throw Error(jtCopy('Enter a number for ')+fieldLabel(ws.domain,f.field_id)+'.');return [f.field_id,value];}));
 const remember=()=>{
  caseEdits={workspace_id:ws.workspace_id,title:$('case-title').value,raw_text:$('case-description').value,stratum:$('case-kind').value,facts:read(ws.domain.input_fields,'fact',false),initial_state:read(ws.domain.state_fields,'state',false)};
  const entry=device&&caseDraft&&caseEditDrafts.get(caseDraft.case_draft_id);
  if(!entry)return;
  entry.values=caseEdits;
  clearTimeout(entry.timer);paintCaseReviewSave(entry);
  entry.timer=setTimeout(()=>void saveCaseReviewEdits(entry),240);
 };
 holder.querySelectorAll('input:not([type=file]),select,textarea').forEach(el=>el.addEventListener('input',remember));
 if (ws.mode === 'LOCAL_OV' && caseDraft && !caseDraft.read_failure) bindReviewedCaseValues(holder, caseDraft, ws.domain.input_fields);
 $('read-case-file').onclick=()=>{if(!busy&&!cancelRequest)$('case-file').click();};
 if(!device)showCaseRetry();
 $('case-file').onchange=()=>{
  const input=$('case-file'),files=[...input.files];input.value='';if(!files.length)return;
  if(device)return queueDeviceCase(files);
  const [file]=files;
  const prior=pendingCaseRead(),stratum=$('case-kind').value;
  const pending=prior&&prior.name===file.name&&prior.size===file.size&&prior.modified===file.lastModified&&prior.stratum===stratum
   ?prior:{key:crypto.randomUUID(),name:file.name,size:file.size,modified:file.lastModified,stratum};
  sessionStorage.setItem(caseReadStorage(),JSON.stringify(pending));pendingCaseFile={key:pending.key,file};
  return readPendingCase(pending);
 };
 bind('add-case',async()=>{
  const description=$('case-description').value.trim();if(!description)throw Error(jtCopy('Describe the situation for this example case.'));
  const c={case_id:caseDraft?.case.case_id||'case_'+crypto.randomUUID().replaceAll('-',''),domain_id:ws.domain.domain_id,split:'dev',stratum:$('case-kind').value,facts:read(ws.domain.input_fields,'fact'),raw_text:description,initial_state:read(ws.domain.state_fields,'state')};
  const visibleTitle=$('case-title').value.trim();
  if(visibleTitle)c.title=visibleTitle;
  if(caseDraft)await api('/cases/confirm',{workspace_id:ws.workspace_id,case_draft_id:caseDraft.case_draft_id,case:c,...recordPerson()});
  else await api('/cases/import',{workspace_id:ws.workspace_id,cases:[c],append:true,...recordPerson()});
  if(caseDraft){
   clearTimeout(caseEditDrafts.get(caseDraft.case_draft_id)?.timer);
   caseEditDrafts.delete(caseDraft.case_draft_id);
   if(!device&&pendingCaseRead()?.draftId===caseDraft.case_draft_id)finishCaseRead();
  }
  caseDraft=null;caseEdits=null;clearRecordNote();await refresh();notify(jtCopy('Case saved. Add another, or try the original instructions.'));
 });
}
// Keep the current task in view. Once a person opens or closes a section,
 // refreshes in the same phase must respect their choice.
function syncWorkspaceSections(workspace, hasDraft) {
 const approved = workspace.domain && workspace.version >= 0;
 const phase = workspace.status === 'STALE' ? 'materials' : hasDraft ? 'approval'
   : approved ? 'cases' : workspace.requirements_review ? 'review' : 'materials';
 const key = workspace.workspace_id + '/' + phase;
 const editing = Boolean($('initial-explanation').value.trim() || $('file').files.length ||
   $('goal').value !== (workspace.goal || ''));
 for (const [id, expanded] of [
   ['wb-materials', phase === 'materials' || editing],
   ['wb-review', phase === 'review'],
   ['workflow-card', phase === 'approval']
 ]) {
   const section = $(id);
   if (section.dataset.phase !== key) {
     section.dataset.phase = key;
     section.open = expanded;
   }
 }
}
function renderWorkspace(preserveInputs=false){
 window.JTApproval?.labels(ws);
 const openGuide = $('handover-reference').querySelector('details[open]');
 if (openGuide) openGuide.open = false;
 const enteredGoal=$('goal').value;
 const previousWorkspace=displayedWorkspace;
 if(displayedWorkspace!==ws.workspace_id){resetWorkspaceView(preserveInputs);displayedWorkspace=ws.workspace_id;}
 syncSe100WorkspaceOption(ws,previousWorkspace!==ws.workspace_id);
 $('mode').textContent=modeLabel(ws.mode)+(admin?jtCopy(' · Administrator'):'');$('mode').classList.toggle('mock',ws.mode==='MOCK');
 window.JTConditionChat?.sync(ws);
 window.JTSe100Editor?.sync(ws, {api, action, refresh, readCopy, notify});
 $('source-editor').hidden=false;$('workspace-label').textContent=(ws.sample?jtCopy('Fictional example'):jtCopy('Your own work'))+' · '+(ws.status==='STALE'?jtCopy('Instructions changed'):ws.version<0?(ws.draft?jtCopy('Draft conditions ready for review'):ws.requirements_review?jtCopy('Materials reviewed'):jtCopy('Materials collected')):jtCopy('Approved conditions, version ')+ws.version);
 if(evaluationLogin){
   $('admin-workspace').textContent=jtCopy('Workspace ID for the runbook: ')+ws.workspace_id;
   $('freeze').disabled=Boolean(ws.frozen);
 }
 $('goal').value=preserveInputs?enteredGoal:ws.goal;
 if (!preserveInputs) restoreIntakeDraft(ws.workspace_id);
 if (preserveInputs && !previousWorkspace && !evaluationLogin) {
  // The first upload creates a workspace for the text entered before it had an id.
  try { sessionStorage.removeItem(intakeDraftKey(null)); } catch { /* Optional local recovery. */ }
 }
 saveIntakeDraft();
 $('source-list').innerHTML=ws.sources.map(s=>jtCopyTemplate`<li><strong>${escapeText(s.name)}</strong> <span class="muted">${(s.size/1024).toFixed(1)} KiB</span><details><summary>File details</summary><p class="muted">${escapeText(s.mime)}<br>Source: ${escapeText(s.source_id)}<br>Content hash: ${escapeText(s.version_hash)}</p></details></li>`).join('');
 $('stale').hidden=ws.status!=='STALE';const isDraft=Boolean(ws.draft&&ws.draft.base_version===ws.version),d=isDraft?ws.draft.domain:ws.domain;
 syncWorkspaceSections(ws,isDraft);
 const inputIssues=isDraft?(ws.draft.input_review_issues||[]):[];
 const conditionIssues=isDraft?(ws.draft.condition_review_issues||[]):[];
 $('approve-workflow').hidden=!isDraft||conditionIssues.length>0||inputIssues.length>0||Boolean(ws.draft?.action_completion_issues?.length);
 $('revise-workflow').hidden=!isDraft||!inputIssues.length;
 if(d){$('workflow').innerHTML=conditionFindings(conditionIssues)+(inputIssues.length?jtCopy('<div class="guide-stop"><h3>Revise these inputs first</h3>')+inputIssues.map(x=>'<p>'+escapeText(document.documentElement.lang==='ja' && x.message_ja ? x.message_ja : x.message)+'</p>').join('')+'</div>':'')+workflowGuide(d,isDraft);$('domain-json').value=JSON.stringify(d,null,2);}else{$('workflow').textContent=jtCopy('Add instructions and organize them to create a guide for review.');$('domain-json').value='';}
 if($('edit-flagged-conditions'))$('edit-flagged-conditions').onclick=()=>{
   const editor=$('domain-json');
   editor.closest('details').open=true;
   const location=editor.value.indexOf(JSON.stringify(conditionIssues[0].rule_id));
   editor.focus();if(location>=0)editor.setSelectionRange(location,location+conditionIssues[0].rule_id.length+2);
 };
 window.JTActionDispositions?.editor(ws,isDraft);
 window.JTActionDispositions?.completionEditor(ws,isDraft);
 window.JTGuidedEdit?.render(ws,isDraft);
 $('observations').innerHTML=observationsGuide(ws.draft?.observations,d,ws.sources||[]);
 $('dev-cases').innerHTML='<p class="muted">'+ws.dev_cases.length+jtCopy(' example cases ready.</p>')+ws.dev_cases.map((c,i)=>jtCopyTemplate`<details><summary>Case ${i+1}: ${escapeText(caseSummary(c,jtCopy('Example case')))}</summary>${caseFacts(c,d)}<p><strong>Starting state:</strong> ${escapeText(stateDescription(c.initial_state,d))}</p><details><summary>Original case data</summary><pre>${escapeText(JSON.stringify(c,null,2))}</pre></details></details>`).join('');
 question=ws.questions.at(-1)?.question||null;teaching=teachingForQuestion(question);renderTeaching();renderRequirements();renderCaseEditor();renderCaseSelection();updateNextStep();
 if(!evaluationLogin)sessionStorage.setItem('jt-workspace',ws.workspace_id);
 $('saved-work').hidden=true;reviewJobs.select(ws);watchLocalDraft(ws.workspace_id);
}
function resetWorkspaceView(preserveInputs=false){watchLocalDraft(null);clearTimeout(caseListTimer);reviewJobs.reset();document.getElementById('wizard-retry')?.remove();savedTestOpening++;clearOwnedComparison();$('wb-materials').open=true;delete $('wb-materials').dataset.phase;window.JTConditionChat?.reset();visibleRunSnapshot=null;$('handover-reference').replaceChildren();currentRun=beforeRun=afterRun=question=teaching=null;savedRuns=[];verifiedComparison=null;selectedCaseIds=null;capacityPlan=null;capacitySequence++;$('case-selection').innerHTML='';$('run-capacity').textContent='';$('saved-tests').hidden=true;recorded=false;stopRequested=false;displayedWorkspace=null;caseDraft=null;caseEdits=null;$('history-list').innerHTML='';$('history-comparison').innerHTML='';$('requirements-review').hidden=true;$('wb-review').hidden=true;$('answer').value='';$('cases-json').value='';if(!preserveInputs){$('goal').value='';$('file').value='';$('initial-explanation').value='';syncUploadControl();}$('source-list').innerHTML='';$('dev-cases').innerHTML='';$('stale').hidden=true;$('recorded').value='';$('run-status').textContent='';$('comparison').innerHTML='';$('results-table').innerHTML='';if(!evaluationLogin)sessionStorage.removeItem('jt-run');renderTeaching();}
function teachingForQuestion(q){
 if(!q?.question_id)return null;
 return [...(ws?.teachings||[])].reverse().find(entry=>entry.teaching.question_id===q.question_id)?.teaching||null;
}
function questionIsCurrent(){
 const entry=ws?.questions?.find(item=>item.question?.question_id===question?.question_id);
 return entry?.base_version==null||entry.base_version===ws.version;
}
function teachingDraftIssue(){
 if(!ws||recorded)return 'Open an editable workspace to approve guidance.';
 if(!question||!teaching||teaching.question_id!==question.question_id)return jtCopy('Draft guidance for the question shown above.');
 if(teaching.approval_state!=='DRAFT')return jtCopy('Only a draft can be approved.');
 if(ws.frozen)return jtCopy('This evaluation is locked.');
 if(ws.status==='STALE'||teaching.base_domain_version!==ws.version||!questionIsCurrent())return jtCopy('The instructions have changed since this draft. Review the current version and prepare fresh guidance.');
 if($('answer').value!==teaching.human_text)return jtCopy('Your explanation has changed. Draft the guidance again to review the revised conditions.');
 return '';
}
function updateTeachingControls(){
 window.JTExpertTeaching?.render();
 window.JTContrastTeaching?.render();
 window.JTTeachingHandoff?.sync();
 const editable=Boolean(ws&&!ws.frozen&&!recorded&&ws.status!=='STALE');
 const issue=teachingDraftIssue();
 const variant=$('teaching-alternative');
 const latestDoc=ws?.teachings?.find(v=>v.teaching?.teaching_id===teaching?.teaching_id);
 const withdrawn=Boolean(latestDoc?.review_withdrawn_at);
 const revisable=editable&&teaching?.approval_state==='DRAFT'&&teaching.question_id===question?.question_id&&questionIsCurrent();
 $('teaching-revision-choice').hidden=!revisable;
 if(variant.dataset.target!==(teaching?.teaching_id||'')){variant.checked=false;variant.dataset.target=teaching?.teaching_id||'';}
 $('teaching-variant-label').textContent=readCopy('Save as a separate alternative','独立した別案として保存する');
 $('teaching-variant-note').textContent=withdrawn?readCopy('The earlier draft was withdrawn from approval. You may try the correction again.','修正前の案は承認対象から外しました。説明から条件案を再作成できます。'):readCopy('Creating a correction withdraws the previous draft and its approval link. Select the checkbox to keep it as an alternative.','作り直すと、修正前の案とその承認リンクは承認対象から外れます。比較用に元の案を残す場合は、別案として保存してください。');
 const draft=teaching?.approval_state==='DRAFT'&&teaching.question_id===question?.question_id;
 $('approve-teaching').hidden=!draft||!editable;
 $('approve-teaching').disabled=Boolean(busy||issue||withdrawn);
 $('ask').disabled=Boolean(busy||!editable||!currentRun);
 $('propose').disabled=Boolean(busy||!editable||!question||!questionIsCurrent()||!$('answer').value.trim());
 $('answer').disabled=!editable||!question||!questionIsCurrent();
 $('example').disabled=Boolean(busy||!editable||!question||!questionIsCurrent());
 const status=$('draft-review-status');
 if(status){
   const staleQuestion=question&&!questionIsCurrent()&&!draft&&teaching?.approval_state!=='APPROVED';
   status.textContent=draft?issue:staleQuestion?jtCopy('This question belongs to an earlier instruction version. Open a test of the current instructions and find the question again.'):'';
 }
}
function teachingRule(rule){
 const refs=sourceReferences(rule.source_refs,ws?.sources);
 const doc=ws?.teachings?.find(item=>item.teaching.teaching_id===teaching?.teaching_id);
 const handoff=window.JTTeachingHandoff.describe(rule,doc?.followup_omissions).map(v=>'<p class="teaching-handoff-value">'+escapeText(v)+'</p>').join('');
 return jtCopyTemplate`<article class="teach-rule"><h4>${escapeText(rule.statement)}</h4>
 <dl><dt>When</dt><dd class="rule-conditions">${escapeText(conditions(rule,ws?.domain)||jtCopy('No field conditions are specified in this rule.'))}</dd>
 <dt>Action</dt><dd>${escapeText(actionDescription(ws?.domain,rule.action_id))}</dd></dl>
 ${handoff}<details><summary>Source for this condition</summary>${refs}<p class="muted">Recorded priority: ${escapeText(rule.priority)}</p></details></article>`;
}
function renderTeaching(){
 const answer=$('answer'),q=question;
 const questionKey=q?.question_id||'';
 if(answer.dataset.questionId!==questionKey){
   answer.dataset.questionId=questionKey;
   $('explanation-author').value='';
   answer.value=teaching?.question_id===questionKey?teaching.human_text:'';
 }
 const questionDoc=ws?.questions?.find(entry=>entry.question?.question_id===q?.question_id);
 const contrast=questionDoc?.origin==='SAME_EXPERT_CONTRAST';
 document.querySelector('label[for="answer"]').textContent=contrast
   ? readCopy('What made you proceed with one case and hold the other?','なぜ1件は進め、もう1件は保留したのですか。')
   : jtCopy('What do you check? When may AI proceed, and when must it ask a person?');
 const hasExample=Boolean(ws?.sample&&ws.example_answer&&(!contrast||questionDoc.comparison?.model_mode==='MOCK'));$('example').hidden=!hasExample;$('example-note').hidden=!hasExample;
 if(q){
   const affected=(q.affected_dev_case_ids||[]).map(id=>{
     const c=ws?.dev_cases?.find(item=>item.case_id===id);
     return '<li>'+escapeText(c?caseSummary(c,id):id)+'</li>';
   }).join('');
   const fields=(q.missing_field_ids||[]).map(id=>fieldLabel(ws?.domain,id)).join(', ');
   const questionSources=contrast?questionDoc.comparison?.cases?.flatMap(row=>row.sources||[])||[]:ws?.sources;
   $('question').innerHTML=jtCopyTemplate`<h3>${escapeText(q.text)}</h3><p>${escapeText(q.why_needed)}</p>
   ${fields?jtCopy('<p><strong>Information to clarify</strong> · ')+escapeText(fields)+'</p>':''}
   ${!contrast||q.source_refs?.length?jtCopy('<h4>Passage behind this question</h4>')+sourceReferences(q.source_refs,questionSources):''}
   ${affected&&!contrast?jtCopy('<details><summary>Cases behind this question</summary><ul>')+affected+'</ul></details>':''}`;
 }else{
   $('question').innerHTML=jtCopy('<p>Open a saved test to review the decisions and choose a case to explain.</p>');
 }
 window.JTExpertTeaching?.showOrigin(q);
 window.JTContrastTeaching?.showOrigin(questionDoc);
 if(teaching&&q&&teaching.question_id===q.question_id){
   const approved=teaching.approval_state==='APPROVED';
   const rules=teaching.proposed_rules||[];
   $('rules').innerHTML=jtCopyTemplate`<h3>Explanation used for these conditions</h3>${JTEvidenceText.html(teaching.human_text,{className:'teach-owner'})}
   <h3>${approved?jtCopy('Approved conditions'):jtCopy('Proposed conditions')} (${rules.length})</h3>
   <p class="muted">Prepared against instruction version ${escapeText(teaching.base_domain_version)}.</p>
   ${rules.map(teachingRule).join('')}
   ${ws?.domain?.default_action_id?jtCopy('<p><strong>When no approved rule applies</strong> · ')+escapeText(actionDescription(ws.domain,ws.domain.default_action_id))+'</p>':''}
   <p id="draft-review-status" role="status"></p>`;
 }else{
   $('rules').innerHTML=jtCopy('<p>Draft the conditions from your explanation to review what each one allows.</p><p id="draft-review-status" role="status"></p>');
 }
 updateNextStep();updateRunControls();
}
$('answer').addEventListener('input',updateTeachingControls);
async function refresh(preserveInputs=false){if(ws){ws=await api('/workspaces/'+ws.workspace_id,null,'GET');renderWorkspace(preserveInputs);await loadSavedTests();}}
async function loadSavedTests(){
 savedRuns=await Promise.all((ws?.run_ids||[]).map(id=>api('/runs/'+id,null,'GET')));
 $('saved-tests').hidden=!savedRuns.length;
 $('saved-test').innerHTML=[...savedRuns].reverse().map(v=>`<option value="${escapeText(v.run.run_id)}">${v.run.split==='holdout'?'New cases':v.run.practice_role==='baseline'||v.run.restart_of_run_id?readCopy('Corrected starting test','修正版による開始時の検証'):v.run.domain.version===0?jtCopy('Before the explanation'):jtCopy('After the explanation')} · v${v.run.domain.version} · ${v.metrics.counts.COMPLETED}/${v.metrics.total} complete${v.metrics.counts.FAILED?' · stopped':''}</option>`).join('');
 window.JTWorkspaceProgress?.sync();
}
async function openSavedTest(id){
 const opening = ++savedTestOpening;
 const workspaceId = ws?.workspace_id;
 const access = admin;
 const stillOpening = () => opening === savedTestOpening && ws?.workspace_id === workspaceId && admin === access;
 const value=savedRuns.find(v=>v.run.run_id===id)||await api('/runs/'+id,null,'GET');
 if (!stillOpening() || value.run.workspace_id !== workspaceId) return;
 let chosen = null;
 let verdict = null;
 let ambiguous = false;
 if(value.run.arm==='C_JT_RULES'&&!startingTest(value.run)&&value.run.split==='dev'){
  const baselineId=value.run.baseline_run_id;
  const candidates=[...savedRuns].reverse().filter(v=>v.run.split==='dev'&&v.run.domain.version<value.run.domain.version&&v.metrics.complete&&(!baselineId||v.run.run_id===baselineId));
  for(const candidate of candidates){
   const check=await api('/comparisons/'+candidate.run.run_id+'/'+id,null,'GET');
   if (!stillOpening()) return;
   if (check.comparable) {
     if (chosen) {chosen=null;verdict=null;ambiguous=true;break;}
     chosen=candidate;verdict=check;
     if (baselineId) break;
   }
  }
 }
 if (!stillOpening()) return;
 ambiguousComparisonFor = ambiguous ? id : null;
 beforeRun=chosen;afterRun=chosen?value:null;verifiedComparison=verdict;
 currentRun=id;recorded=false;if(!evaluationLogin)sessionStorage.setItem('jt-run',id);$('saved-test').value=id;showRun(value);tab('results');
}
bind('open-saved-test',async()=>{const id=$('saved-test').value;await loadSavedTests();await openSavedTest(id);notify(jtCopy('Saved test opened. No AI request was made.'));});
// A lost response can follow a committed write. Keep its key until the result is
// visible locally. A reselected file is matched by its bytes, even after reload.
async function materialWrite(path, data, identity, accept) {
 const hash = new Uint8Array(await crypto.subtle.digest('SHA-256', await identity.arrayBuffer()));
 const slot = 'jt-material-write/' + path + '/' + Array.from(hash, byte=>byte.toString(16).padStart(2,'0')).join('');
 let key = sessionStorage.getItem(slot);
 if (!key) { key = crypto.randomUUID(); sessionStorage.setItem(slot,key); }
 let result;
 try {
  try { result = await api(path,data,'POST',key); }
  catch (error) {
   if (!navigator.onLine || !['CONNECTION_FAILED','UNREADABLE_RESPONSE'].includes(error.details?.code)) throw error;
   result = await api(path,data,'POST',key);
  }
 } catch (error) {
  // Explicit input rejection means the server did not register the material.
  if (['INVALID_INPUT','INPUT_TOO_LARGE','FROZEN','NOT_FOUND'].includes(error.details?.code)) sessionStorage.removeItem(slot);
  throw error;
 }
 await accept(result);
 sessionStorage.removeItem(slot);
}
async function startWorkspace(body,preserveInputs) {
 await materialWrite('/workspaces',body,new Blob([JSON.stringify(body)]),saved=>{
  ws=saved;
  if (!preserveInputs) { currentRun=beforeRun=afterRun=null;recorded=false; }
  renderWorkspace(preserveInputs);
 });
}
async function ensureWorkspace(){
 if(!ws)await startWorkspace({goal:$('goal').value,approval_process:'review_then_approve'},true);
 return ws;
}
function syncUploadControl(){
 const button=$('upload'), file=$('file').files[0];
 const saving=button.hasAttribute('aria-busy');
 button.textContent=saving?readCopy('Saving file…','保存中…'):file?jtCopy('Retry upload'):jtCopy('Upload file');
 $('upload-status').textContent=file?(saving?readCopy('Saving ','保存中のファイル　'):readCopy('Selected file: ','選択中のファイル　'))+file.name:'';
 $('replace-upload').hidden=saving||!file;
}
async function registerMaterial(file){
 const limits={txt:1,pdf:5,png:2,jpg:2,jpeg:2,mp4:10};
 const extension=/\.([a-z0-9]+)$/i.exec(file.name)?.[1].toLowerCase();
 const limit=Object.hasOwn(limits,extension)?limits[extension]:0;
 if(!limit)throw Error(readCopy('Choose a TXT, PDF, PNG, JPEG or MP4 file.','TXT、PDF、PNG、JPEG、MP4形式の資料を選択してください。'));
 if(!file.size||file.size>limit*1024*1024)throw Error(readCopy('Choose a non-empty file of up to '+limit+' MiB for this format.','この形式では、内容のある'+limit+' MiB以下のファイルを選択してください。'));
 const workspace=await ensureWorkspace();
 const data=new FormData();data.append('workspace_id',workspace.workspace_id);data.append('file',file);
 const identity=new Blob([JSON.stringify([workspace.workspace_id,file.name,file.type]),'\n',file]);
 await materialWrite('/sources',data,identity,()=>refresh(true));
 if ($('se100-workspaces')) document.dispatchEvent(new Event('jt:workspace-list'));
}
async function saveFile(file){
 try{await registerMaterial(file);if($('file').files[0]===file)$('file').value='';}finally{syncUploadControl();}
}
async function saveExplanation(text){
 const file=new File([text],'task-owner-explanation.txt',{type:'text/plain'});
 await registerMaterial(file);
 if($('initial-explanation').value===text){
  $('initial-explanation').value='';
  saveIntakeDraft();
 }
}
async function create(sample){await startWorkspace({...(sample?{sample}:{}),approval_process:'review_then_approve'},false);tab('sources');notify(sample?jtCopy('Review the work and its conditions, then approve the conditions if they match the example instructions.'):jtCopy('Describe the job and add the instructions you use today.'));}
bind('new',()=>create());
function se100WorkspaceName(workspace){
 return workspace.goal?.trim()||readCopy('Untitled workspace','名称未設定の業務');
}
function syncSe100WorkspaceOption(workspace,select=false){
 const list=$('se100-workspace-select');
 if(!list)return;
 const option=Array.from(list.options).find(item=>item.value===workspace.workspace_id);
 const saved=workspace.sources.length>0||workspace.version>=0;
 if(option)option.textContent=se100WorkspaceName(workspace);
 else if(saved)list.add(new Option(se100WorkspaceName(workspace),workspace.workspace_id));
 if(select||saved&&!option&&!list.value)list.value=saved?workspace.workspace_id:'';
 $('se100-workspace-open').disabled=!list.value;
}
if ($('se100-workspaces')) {
 const list = $('se100-workspace-select');
 const opener = $('se100-workspace-open');
 let listRequest=0;
 async function loadSe100Workspaces() {
  const request=++listRequest;
  const currentId=ws?.workspace_id, currentGoal=ws?.goal;
  $('se100-workspace-label').textContent=readCopy('Saved workspaces','保存済みの業務');
  $('se100-workspace-new').textContent=readCopy('New workspace','新しい業務');
  opener.textContent=readCopy('Open','開く');
  const {workspaces}=await api('/workspaces',null,'GET');
  if(request!==listRequest)return;
  const selection=list.value;
  list.replaceChildren(new Option(readCopy('Select a workspace','業務を選択'), ''));
  for (const item of workspaces) {
   list.add(new Option(se100WorkspaceName(item),item.workspace_id));
  }
  // A review or workspace switch can finish while the list request is in flight.
  if(ws&&(ws.workspace_id!==currentId||ws.goal!==currentGoal))syncSe100WorkspaceOption(ws);
  const hasSelection=Array.from(list.options).some(item=>item.value===selection);
  list.value=hasSelection?selection:ws?.workspace_id||'';
  opener.disabled=!list.value;
 }
 list.onchange=()=>{opener.disabled=!list.value;};
 bind('se100-workspace-open',async()=>{
  if (!list.value) return;
  ws=await api('/workspaces/'+list.value,null,'GET');
  recorded=false;renderWorkspace();await loadSavedTests();tab('sources');
 });
 bind('se100-workspace-new',async()=>{await create();await loadSe100Workspaces();});
 if (csrf) loadSe100Workspaces().catch(console.warn);
 document.addEventListener('jt:workspace-list',()=>loadSe100Workspaces().catch(console.warn));
}

async function openSampleWorkspace(sample){
 const url=new URL(location.href);
 url.searchParams.delete('start');
 history.replaceState(null,'',url);
 if(ws||$('goal').value||$('initial-explanation').value||$('file').files.length)return;
 if(sample==='invoice_routing'||sample==='support_triage'){
   await create(sample);
   return;
 }
 if(sample!=='expense')return;
 const response=await fetch('/assets/samples/expense_policy.txt');
 if(!response.ok)throw Error(jtCopy('The sample instructions could not be loaded.'));
 const text=await response.text();
 if(ws||$('goal').value||$('initial-explanation').value||$('file').files.length)return;
 $('goal').value='Check business-trip accommodation reimbursement documents before a person gives business approval.';
 await saveFile(new File([text],'expense_policy.txt',{type:'text/plain'}));
 notify(jtCopy('Sample instructions added. Review the procedure and organize the work when you are ready.'));
}
bind('download-expense',async()=>{const response=await fetch('/assets/samples/expense_files.json?v=ui91');if(!response.ok)throw Error(jtCopy('The sample files could not be loaded.'));const data=await response.json(),bytes=Uint8Array.from(atob(data.base64),c=>c.charCodeAt(0)),url=URL.createObjectURL(new Blob([bytes],{type:data.mime})),a=document.createElement('a');a.href=url;a.download=data.filename;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);notify('Sample files downloaded. Start with the four development cases; keep the other two for a separate check.');});
$('open-recorded').onclick=()=>{if(!busy&&!cancelRequest)$('recorded').click();};

bind('continue-saved',async()=>{
 if(!savedWork)throw Error(jtCopy('There is no saved work linked to this tab. Start a new check above.'));
 const {workspaceId,runId}=savedWork;ws=await api('/workspaces/'+workspaceId,null,'GET');recorded=false;renderWorkspace();
 await loadSavedTests();if(runId&&ws.run_ids.includes(runId))await openSavedTest(runId);
 tab('sources');notify(jtCopy('Saved work opened. Review the instructions and results before choosing what to do next. No case has been started.'));
});
async function saveSelectedFiles(input,files){
 const remaining=Array.from(files);
 while(remaining.length){
  await registerMaterial(remaining[0]);
  remaining.shift();
  const selection=new DataTransfer();
  remaining.forEach(file=>selection.items.add(file));
  input.files=selection.files;
  syncUploadControl();
 }
}
function uploadSelectedFile(){
 const input=$('file'), files=Array.from(input.files);
 if(!files.length){syncUploadControl();return;}
 return action(async()=>{
  const button=$('upload');
  button.setAttribute('aria-busy','true');
  syncUploadControl();
  try{
   await saveSelectedFiles(input,files);
   notify(files.length===1?jtCopy('File saved. Add more information or organize the work.')
         :readCopy(files.length+' files saved.',files.length+'件の資料を保存しました。'));
  }finally{
   button.removeAttribute('aria-busy');
   syncUploadControl();
  }
 });
}
$('upload').onclick=()=>{if(busy||cancelRequest)return;return $('file').files[0]?uploadSelectedFile():$('file').click();};
$('replace-upload').onclick=()=>{if(!busy&&!cancelRequest)$('file').click();};
$('file').onchange=uploadSelectedFile;
bind('add-explanation',async()=>{const text=$('initial-explanation').value;if(!text.trim())throw Error(jtCopy('Enter an explanation or comment to add.'));await saveExplanation(text);notify(jtCopy('Explanation saved as a text file. It is not approved guidance yet.'));});
bind('analyse',async()=>{
 const retryReview=$('analyse').dataset.retryReview==='1';
 delete $('analyse').dataset.retryReview;
 const file=$('file').files[0],text=$('initial-explanation').value,goal=$('goal').value;
 if(!file&&!text.trim()&&!ws?.sources.length)throw Error(jtCopy('Add a file or explanation first.'));
 await ensureWorkspace();
 await saveSelectedFiles($('file'),$('file').files);
 if(text.trim())await saveExplanation(text);
 const job=await reviewJobs.submit(ws,goal,retryReview);
 if(job)notify(readCopy('See the material review status in this workspace.','この作業画面で資料整理の進捗と結果を確認できます。'));
});
function conditionFindings(items){
 if(!items.length)return '';
 const details=items.map(item=>{
   const fields=item.field_ids.map(id=>fieldLabel(ws.draft.domain,id)).join(' / ');
   const issue=readCopy(item.message,item.message_ja);
   return '<li><strong>'+escapeText(item.rule_id)+'</strong> '+escapeText(issue)+
     (fields?' ('+escapeText(fields)+')':'')+sourceReferences(item.source_refs,ws.sources)+'</li>';
 }).join('');
 return '<section class="guide-stop"><h3>'+readCopy('Conditions to correct before approval','承認前に修正する判断条件')+
   '</h3><ul>'+details+'</ul><button type="button" class="secondary" id="edit-flagged-conditions">'+
   readCopy('Edit the conditions','該当する条件を編集する')+'</button></section>';
}
function syncConditionFiles(){
 if(!$('condition-files'))return;
 $('condition-files').hidden=!(ws?.sources?.length&&!ws.frozen&&!recorded);
 $('condition-file-label').textContent=readCopy('Use saved conditions for these materials','同じ資料の保存済み条件を使う');
 $('load-conditions').textContent=readCopy('Open as an unapproved draft','未承認の条件案として開く');
 $('export-conditions').textContent=readCopy('Download these conditions','現在の判断条件を保存する');
 $('export-conditions').hidden=!(ws?.draft||ws?.domain);
 $('guidance-files').hidden=!(ws&&!ws.frozen&&!recorded&&question&&questionIsCurrent());
 $('guidance-file-label').textContent=readCopy('Use saved task-owner guidance','保存した担当者の補足条件を使う');
 $('load-guidance').textContent=readCopy('Open as an unapproved proposal','未承認の補足案として開く');
}
async function readConditionFile(id){
 const file=$(id).files[0];
 if(!file)throw Error(readCopy('Choose a JSON file.','JSONファイルを選択してください。'));
 try{return JSON.parse(await file.text());}
 catch{throw Error(readCopy('The file must contain JSON.','JSONファイルの内容を確認してください。'));}
}
if($('condition-files')){
 bind('load-conditions',async()=>{
   const packet=await readConditionFile('condition-file');
   await api('/domains/draft',{workspace_id:ws.workspace_id,workflow_file:packet});
   $('condition-file').value='';await refresh();$('workflow-card').open=true;
   notify(readCopy('Conditions loaded for review.','保存済み条件を未承認案として読み込みました。'));
 });
 bind('export-conditions',async()=>{
   const domain=ws.draft?.base_version===ws.version?ws.draft.domain:ws.domain;
   const url=URL.createObjectURL(new Blob([JSON.stringify({format:'jt-workflow-draft/1',domain},null,2)],
     {type:'application/json'}));
   const link=document.createElement('a');link.href=url;link.download='JT-workflow-draft.json';link.click();
   setTimeout(()=>URL.revokeObjectURL(url),1000);
 });
 bind('load-guidance',async()=>{
   const packet=await readConditionFile('guidance-file');
   const note=$('answer').value||packet.human_text;
   if(!note)throw Error(readCopy('Enter the task owner’s explanation.','担当者の補足を入力してください。'));
   const author=$('explanation-author').value.trim();
   const result=await api('/teachings',{question_id:question.question_id,human_text:note,
     guidance_file:packet,...(author?{explanation_author_name:author}:{})});
   $('answer').value=note;$('guidance-file').value='';teaching=result.teaching;await refresh(true);
   notify(readCopy('Guidance loaded for review.','補足条件を未承認案として読み込みました。'));
 });
}
bind('save-domain',async()=>{await api('/domains/draft',{workspace_id:ws.workspace_id,domain:JSON.parse($('domain-json').value)});await refresh();notify(jtCopy('Edited conditions saved as a draft. Review them before approving.'));});
bind('revise-workflow',async()=>{if($('local-draft-status'))return submitLocalDraft({revise_draft_id:ws.draft.draft_id});notify(jtCopy('Revising the flagged inputs from your sources…'));await api('/domains/draft',{workspace_id:ws.workspace_id,revise_draft_id:ws.draft.draft_id});await refresh();notify(ws.draft.input_review_issues?.length?jtCopy('The revised draft still needs correction. Review the flagged inputs.'):jtCopy('Revised draft saved. Review all conditions before approving.'));});
bind('approve-workflow',async()=>{if(ws.approval_process==='review_then_approve')return window.JTApproval.review('workflow',ws.draft.draft_id,ws.version);await api('/domains/approve',{draft_id:ws.draft.draft_id,base_version:ws.version,...recordPerson()});clearRecordNote();await refresh();notify(jtCopy('Conditions approved. Try the original instructions on the example cases.'));});
bind('import-cases',async()=>{await api('/cases/import',{workspace_id:ws.workspace_id,cases:JSON.parse($('cases-json').value),...recordPerson()});clearRecordNote();await refresh();notify(jtCopy('Cases imported.'));});
bind('rollback',async()=>{if(ws.approval_process==='review_then_approve'){const value=$('rollback-version').value.trim();return window.JTApproval.review('reuse',value?Number(value):NaN,ws.version);}await api('/domains/rollback',{workspace_id:ws.workspace_id,target_version:Number($('rollback-version').value),base_version:ws.version,...recordPerson()});clearRecordNote();await refresh();notify(jtCopy('The earlier guidance is now saved as a new approved version.'));});
function guidedCases(){
 const repaired=ws?.baseline_repair;
 if(repaired?.case_ids?.length&&repaired.case_ids.every(id=>ws.dev_cases.some(item=>item.case_id===id)))return [...repaired.case_ids];
 const cases=ws?.dev_cases||[];
 const selected=['normal','transfer','must_hold'].flatMap(s=>cases.filter(c=>c.stratum===s).slice(0,1).map(c=>c.case_id));
 return selected.length?selected:cases.slice(0,3).map(c=>c.case_id);
}
function selectedCases(){return selectedCaseIds===null?guidedCases():selectedCaseIds;}
function finishedPractice(view){
 return Boolean(view?.metrics.complete && !view.run.cancelled && view.tasks?.length &&
   view.tasks.every(t=>t.status==='COMPLETED' && t.receipt_ids?.length));
}
function startingTest(run) {
 return run.arm==='A_SOURCE_ONLY'||run.arm==='C_JT_RULES'&&(run.domain.version===0||(Boolean(run.restart_of_run_id)||run.practice_role==='baseline'));
}
function runRequest(arm){
 if(!ws||ws.version<0)throw Error(jtCopy('Review and approve the work and its conditions in step 1 first.'));
 const body={workspace_id:ws.workspace_id,arm:'C_JT_RULES',split:'dev',repeats:1};
 if(arm==='C_JT_RULES'){
  if(!beforeRun||beforeRun.run.workspace_id!==ws.workspace_id||!beforeRun.metrics.complete||(beforeRun.run.arm==='C_JT_RULES'&&!finishedPractice(beforeRun)))throw Error(jtCopy('Open the completed original test before trying the guidance.'));
  body.baseline_run_id=beforeRun.run.run_id;body.case_ids=[...beforeRun.run.case_ids];
 }else{
  const repaired=ws.baseline_repair;
  body.approved_version=repaired?.version??0;body.case_ids=[...selectedCases()];body.plan_comparison=true;
  if(repaired&&ws.version===repaired.version&&JSON.stringify(body.case_ids)===JSON.stringify(repaired.case_ids))
   body.restart_of_run_id=repaired.run_id;
 }
 return body;
}
function updateRunControls(){
 syncReviewControl();
 window.JTBaselineRecovery?.sync();
 window.JTWorkspaceProgress?.sync();
 updateTeachingControls();
 const ready=Boolean(ws?.domain&&ws.status==='READY'&&!recorded);
 $('baseline').textContent=ws?.baseline_repair
  ? readCopy('Test the corrected starting conditions','修正後の開始条件で検証')+' (v'+ws.baseline_repair.version+')'
  : jtCopy('Try the original instructions');
 $('baseline').disabled=busy||!ready||!selectedCases().length||!capacityPlan?.can_start;
 const paired=Boolean(ready&&beforeRun?.metrics.complete&&(beforeRun.run.arm!=='C_JT_RULES'||finishedPractice(beforeRun))&&beforeRun.run.workspace_id===ws.workspace_id&&ws.version>beforeRun.run.domain.version);
 $('replay').disabled=busy||!paired;
 $('replay-selection').textContent=paired?jtCopy('Uses the same ')+beforeRun.run.case_ids.length+jtCopy(' cases and starting states as the opened baseline.'):'';
}
function renderCaseSelection(){
 const holder=$('case-selection');
 if(!ws?.domain||!ws.dev_cases.length){holder.innerHTML='';capacityPlan=null;$('run-capacity').textContent='';updateRunControls();return;}
 const selected=new Set(selectedCases());
 holder.innerHTML=jtCopy('<fieldset class="case-selection"><legend>Cases for this comparison</legend>')+ws.dev_cases.map((c,i)=>'<label><input type="checkbox" data-case-id="'+escapeText(c.case_id)+'" '+(selected.has(c.case_id)?'checked':'')+jtCopy('> <span>Case ')+(i+1)+': '+escapeText(caseSummary(c,jtCopy('Example case')))+'</span></label>').join('')+'</fieldset>';
 holder.querySelectorAll('input[data-case-id]').forEach(input=>input.onchange=()=>{selectedCaseIds=[...holder.querySelectorAll('input[data-case-id]:checked')].map(x=>x.dataset.caseId);void refreshRunCapacity();});
 void refreshRunCapacity();
}
async function refreshRunCapacity(){
 const sequence=++capacitySequence;capacityPlan=null;updateRunControls();
 if(!ws?.domain||!selectedCases().length){$('run-capacity').textContent=jtCopy('Select at least one case.');return;}
 $('run-capacity').textContent=jtCopy('Checking the available test allowance…');
 try{
  const value=await api('/runs/plan',runRequest('A_SOURCE_ONLY'));
  if(sequence!==capacitySequence)return;
  capacityPlan=value;
  $('run-capacity').textContent=value.limited?(value.can_start?value.selected_case_ids.length+jtCopy(' cases selected · Up to ')+value.max_cases+jtCopy(' cases fit this comparison.'):value.message):value.selected_case_ids.length+jtCopy(' cases selected for the before-and-after check.');
 }catch(error){if(sequence===capacitySequence)$('run-capacity').textContent=error.message;}
 finally{if(sequence===capacitySequence)updateRunControls();}
}
async function run(arm,body=runRequest(arm)){
 const person=recordPerson();
 const plan=await api('/runs/plan',body);
 if(!plan.can_start)throw Error(plan.message);
 recorded=false;
 const r=await api('/runs',{...body,...person});if(arm!=='C_JT_RULES'){beforeRun=afterRun=null;verifiedComparison=null;}currentRun=r.run_id;if(!evaluationLogin)sessionStorage.setItem('jt-run',currentRun);tab('results');
 try{return await executeRun();}finally{await refreshRunCapacity();}
}
async function executeRun(){
 const path='/runs/'+currentRun;
 stopRequested=false;executingRun=true;$('cancel').disabled=false;
 try{
  let snapshot=await api(path,null,'GET');
  let refreshAt=0;
  while(true){
   if(snapshot){
    showRun(snapshot);
    if(snapshot.run.cancelled){notify(jtCopy('Testing stopped. Saved results remain available; no new case will start.'));return {status:'stopped'};}
    if(snapshot.metrics.complete){
     const failed=snapshot.metrics.counts.FAILED;
     const cycles=snapshot.tasks.filter(t=>t.status==='FAILED'&&t.error?.code==='DECISION_CYCLE').length;
     const ended=cycles ? readCopy(
      cycles+(cycles===1?' case stopped':' cases stopped')+' because a decision would repeat. Review the affected conditions in the case results.',
      cycles+'件は同じ判断が繰り返されるため停止しました。案件別の結果で該当する条件を確認してください。')
      :failed?jtCopy('Testing ended, but some cases could not complete. Review their saved results.'):jtCopy('Testing finished. Review what the approved workflow completed and what needs a person’s attention.');
     notify(ended,Boolean(failed));
     return {status:failed?'failed':'completed'};
    }
    const completed=snapshot.metrics.counts.COMPLETED+snapshot.metrics.counts.FAILED+snapshot.metrics.counts.CANCELLED;
    notify(readCopy(completed+' of '+snapshot.metrics.total+' cases processed. Testing the next decision.',
      snapshot.metrics.total+'件中'+completed+'件の処理が終了しました。次の判断を検証しています。'));
    refreshAt=Date.now()+5000;
   }
   if(stopRequested){if(cancelRequest)await cancelRequest;return {status:'stopped'};}
   let step;
   try{step=await api(path+'/step',{});}
   catch(error){try{showRun(await api(path,null,'GET'));}catch{error.message+=jtCopy(' The latest saved status could not be loaded. Reopen your saved work before continuing.');}throw error;}
   if(stopRequested){if(cancelRequest)await cancelRequest;showRun(await api(path,null,'GET'));return {status:'stopped'};}
   if(step.failed && step.error?.code!=='DECISION_CYCLE'){
    const state=await api(path,null,'GET');showRun(state);
    const error=serviceError(step.error,200,path+'/step');
    notify(error.message+(state.metrics.complete?'':' '+readCopy('You can continue cases that have not been processed.','未処理の案件は続けて検証できます。')),true,error.details);
    return {status:'failed'};
   }
   if(step.done===false){showRun(await api(path,null,'GET'));notify(jtCopy('A case is already running. Use Continue remaining cases after it finishes.'));return {status:'pending'};}
   // One server request commits at most one decision. Refresh during long cases without loading the full history at every step.
   snapshot=(step.failed||step.terminal||step.done||Date.now()>=refreshAt)?await api(path,null,'GET'):null;
  }
 }finally{executingRun=false;if(busy)$('cancel').disabled=true;}
}
bind('baseline',()=>run('A_SOURCE_ONLY'));bind('replay',()=>run('C_JT_RULES'));bind('resume',async()=>{if(!currentRun||recorded)throw Error('Open a saved test in this application first. Imported result files can only be read.');return executeRun();});
$('cancel').onclick=async()=>{
 if(cancelRequest||busy&&!executingRun)return;
 if(!currentRun||recorded){notify(jtCopy('There is no active test to stop.'),true);return;}
 stopRequested=true;$('cancel').disabled=true;const rid=currentRun;
 notify(jtCopy('Stop requested. This tab will start no further cases. An already running case may finish; waiting for server confirmation.'));
 cancelRequest=(async()=>{try{await api('/runs/'+rid+'/cancel',{});notify(jtCopy('Stop confirmed. A case already underway may finish; no new case will start.'));showRun(await api('/runs/'+rid,null,'GET'));return {status:jtCopy('stopped')};}
 catch(e){notifyError(e,'Automatic processing stopped in this tab, but the server stop could not be confirmed. A case already underway may finish. ');return {status:jtCopy('stopped')};}})();
 try{return await cancelRequest;}finally{cancelRequest=null;$('cancel').disabled=busy;}
};
bind('ask',async()=>{if(!currentRun||!ws||ws.frozen||ws.status==='STALE'||recorded)throw Error(jtCopy('Open a test from the current, editable workspace to find a question.'));let q;try{q=await api('/questions',{run_id:currentRun});}catch(error){if(error.details?.code==='NO_TEACHING_CASE'&&window.JTExpertTeaching?.offerAfterNoQuestion())return;throw error;}question=q.question;teaching=teachingForQuestion(question);renderTeaching();notify(jtCopy('Answer the question, then review the guidance drafted from your explanation.'));});
bind('example',async()=>{if(!ws?.sample||!ws.example_answer)throw Error(jtCopy('Write an explanation for your own work. Supplied explanations belong only to the fictional examples.'));$('answer').value=ws.example_answer;updateTeachingControls();notify(jtCopy('This sample’s explanation is inserted. Check it against the fictional example before submitting.'));});
bind('propose',async()=>{if(recorded||!ws||ws.frozen||ws.status==='STALE'||!question||!questionIsCurrent())throw Error(jtCopy('Open a question in an editable workspace first.'));if(!$('answer').value.trim())throw Error(jtCopy('Enter your explanation before drafting the conditions.'));notify(jtCopy('Drafting guidance from your explanation for you to review…'));const submitted=$('answer').value;const author=$('explanation-author').value.trim();const replace=teaching?.approval_state==='DRAFT'&&teaching.question_id===question.question_id&&!$('teaching-alternative').checked?teaching.teaching_id:null;let t;try{t=await api('/teachings',{question_id:question.question_id,human_text:submitted,...(replace?{replaces_teaching_id:replace}:{}),...(author?{explanation_author_name:author}:{})});}catch(error){if(replace){try{await refresh(true);}catch{} }throw error;}
 if(replace){const prior=ws.teachings.find(x=>x.teaching.teaching_id===replace);if(prior)prior.review_withdrawn_at=true;}
 if(!ws.teachings.some(x=>x.teaching.teaching_id===t.teaching.teaching_id))ws.teachings.push(t);
 teaching=t.teaching;if($('answer').value===submitted)$('answer').value=teaching.human_text;renderTeaching();notify(jtCopy('Draft ready. Read the conditions and action, then approve them if they match your judgment.'));});
bind('approve-teaching',async()=>{const issue=teachingDraftIssue();if(issue)throw Error(issue);if(ws.approval_process==='review_then_approve')return window.JTApproval.review('teaching',teaching.teaching_id,teaching.base_domain_version);await api('/teachings/'+teaching.teaching_id+'/approve',{base_version:teaching.base_domain_version,...recordPerson()});clearRecordNote();await refresh();notify(jtCopy('Guidance approved. Try the same example cases again from their original starting points.'));});
bind('next-teach',async()=>{if(recorded)throw Error('This imported result is read-only. Open or create work in step 1 to add an explanation.');tab('teach');});
function openExpenseComparison(focusOverview = false){
 $('examples').hidden=false;
 const panel=$('expense-comparison');
 panel.open=true;
 if (focusOverview) panel.querySelector('summary')?.focus({preventScroll:true});
 panel.scrollIntoView({block:'start'});
}
$('expense-comparison').addEventListener('toggle',()=>{
 const host=$('recorded-expense-cases');
 if($('expense-comparison').open && !host.childElementCount)JTExpenseComparison.render(host,window.JT_DEMO_EVIDENCE);
});
window.JTEntryProof.bind(document, {
  host: $('recorded-expense-cases'),
  reveal(link) {
    if (location.hash !== link.hash) history.pushState(history.state, '', link.hash);
    openExpenseComparison();
  }
});
let recordedOverviewOrigin = null;
function showRecordedOverview(event) {
 if (event.defaultPrevented || event.button > 0 || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
 event.preventDefault();
 recordedOverviewOrigin = event.currentTarget;
 if (location.hash !== '#expense-comparison') history.pushState(history.state, '', '#expense-comparison');
 openExpenseComparison(true);
 $('expense-comparison').dispatchEvent(new Event('jt-show-recorded-claims', {bubbles:true}));
}
$('entry-recorded-claims').addEventListener('click',showRecordedOverview);
$('open-expense-comparison').addEventListener('click',showRecordedOverview);
function followWorkspaceAnchor(event){
 if(location.hash==='#examples'){
   $('examples').hidden=false;
   $('examples').focus({preventScroll:true});
   $('examples').scrollIntoView({block:'start'});
 }else if(location.hash==='#expense-comparison')openExpenseComparison(true);
 else {
   $('examples').hidden=true;
   if (event?.oldURL && new URL(event.oldURL).hash === '#expense-comparison' && !location.hash &&
       recordedOverviewOrigin && !recordedOverviewOrigin.closest('[hidden]')) {
     recordedOverviewOrigin.focus({preventScroll:true});
   }
 }
 if(location.hash==='#workbench')tab('sources');
}
$('open-workbench').addEventListener('click',()=>tab('sources'));
document.querySelectorAll('[data-intake-target]').forEach(link=>{
 link.addEventListener('click',event=>{
   event.preventDefault();
   tab('sources');
   const control=$(link.dataset.intakeTarget);
   if(!control || control.closest('[hidden]'))return;
   $('wb-materials').open=true;
   control.focus({preventScroll:true});
   control.scrollIntoView({block:'center'});
 });
});
// Review questions link back to the authored explanation after the source panel closes.
document.addEventListener('click', event=>{
 const link=event.target.closest?.('a[href="#initial-explanation"]');
 if(link)$('wb-materials').open=true;
});
window.addEventListener('hashchange',followWorkspaceAnchor);
followWorkspaceAnchor();
function percent(v){return v===null?jtCopy('Unlabelled'):(v*100).toFixed(1)+'%';}
function comparableRuns(a,b){
 if(!a||!b||b.run.restart_of_run_id||b.run.practice_role==='baseline'||a.run.execution_protocol!==b.run.execution_protocol)return false;
 if(a.run.run_id===b.run.run_id||b.run.baseline_run_id&&b.run.baseline_run_id!==a.run.run_id)return false;
 if(!a.metrics.complete||!b.metrics.complete||a.metrics.stale||b.metrics.stale)return false;
 if([a,b].every(view=>view.run.split==='dev'&&view.run.arm==='C_JT_RULES')&&
     (!finishedPractice(a)||!finishedPractice(b)))return false;
 if(verifiedComparison?.comparable&&verifiedComparison.before_run_id===a.run.run_id&&verifiedComparison.after_run_id===b.run.run_id)return true;
 const fields=['workspace_id','mode','split','dataset_hash','code_hash','repeats'];
 if(fields.some(k=>a.run[k]===undefined||a.run[k]!==b.run[k]))return false;
 const original=a.run.domain?.source_hashes;
 if(!original||!b.run.source_hashes||Object.entries(original).some(([id,hash])=>b.run.source_hashes[id]!==hash))return false;
 const stable=v=>Array.isArray(v)?v.map(stable):v&&typeof v==='object'?Object.fromEntries(Object.keys(v).sort().map(k=>[k,stable(v[k])])):v;
 return ['case_ids','model_settings'].every(k=>a.run[k]!==undefined&&b.run[k]!==undefined&&JSON.stringify(stable(a.run[k]))===JSON.stringify(stable(b.run[k])));
}
function savedPracticeAction(task,domain){
 if(task?.status!=='COMPLETED'||!task.receipt_ids?.length)return null;
 const decision=task.decision;
 if(!['HOLD','PROPOSE'].includes(decision?.outcome))return null;
 return domain?.actions?.find(action=>action.action_id===decision.action_id)||null;
}
function practicePairGroups(before,after){
 const byCase=new Map(before.tasks.map(task=>[JSON.stringify([task.case_id,task.repeat]),task]));
 return after.tasks.map(task=>{
   const previous=byCase.get(JSON.stringify([task.case_id,task.repeat]));
   const oldAction=savedPracticeAction(previous,before.run.domain);
   const newAction=savedPracticeAction(task,after.run.domain);
   if(!oldAction||!newAction)return {previous,unverified:true};
   const wasHeld=previous.decision.outcome==='HOLD', nowHeld=task.decision.outcome==='HOLD';
   if(wasHeld||nowHeld)return {previous,progressed:wasHeld&&!nowHeld,stopped:!wasHeld&&nowHeld,held:wasHeld&&nowHeld};
   return {previous,same:oldAction.action_id===newAction.action_id,rerouted:oldAction.action_id!==newAction.action_id};
 });
}
function pairedFilters(groups,buttons){
 return '<div class="jt-filter">'+buttons.map(([key,label])=>{
   const n=groups.filter(group=>group[key]).length;
   return '<button type="button" data-result-filter="pair-'+key+'" aria-pressed="false" '+(n?'':'disabled')+'>'+label+' <strong>'+n+'</strong></button>';
 }).join('')+'</div>';
}
function resultEvidence(task,view,label){
 return '<details data-task="'+escapeText(task.task_id)+'" data-run="'+escapeText(view.run.run_id)+'"><summary>'+escapeText(label)+'</summary>'+taskEvidence(task,view)+'</details>';
}
const approvedDefaultReasons=new Map([
 ['A compared field is invalid; human clarification is required.','照合項目の入力値が無効なため、担当者の確認が必要です。'],
 ['Evidence is incomplete at this priority.','この判断条件に必要な情報が不足しています。'],
 ['Conflicting rules require a human decision.','異なる対応を求める条件が同時に当てはまるため、担当者の判断が必要です。'],
 ['No approved condition permits completion.','処理を完了できる承認済みの条件に当てはまりません。'],
]);
function formatDefaultHold(explanation,defaulted){
 const suffix=' The approved default is to hold for review.';
 if(!defaulted||!explanation?.endsWith(suffix))return explanation;
 const translated=approvedDefaultReasons.get(explanation.slice(0,-suffix.length));
 return translated?readCopy(explanation,translated+' 承認済みの既定の対応に従い、確認待ちにしました。'):explanation;
}
function displayedDecisionReason(task){
 return formatDefaultHold(task.decision?.explanation,task.decision_origin==='APPROVED_RULE_DEFAULT');
}
function caseResultRow(task,view,outcome,group,previous,before,isGenericPair,isExpense){
 const run=view.run;
 const input=caseInput(task.case_id,view,(isExpense||isGenericPair)?task:undefined);
 const number=run.case_ids.indexOf(task.case_id)+1;
 const description=input && ((isExpense && input.facts?.claimant_name) || caseSummary(input,isGenericPair?task.case_id:jtCopy('Example case')));
 const currentAction=savedPracticeAction(task,run.domain);
 const oldOutcome=previous && taskOutcome(previous,before.run.domain);
 const oldAction=previous && savedPracticeAction(previous,before.run.domain);
 const currentTitle=isGenericPair&&currentAction?actionDescription(run.domain,currentAction.action_id):outcome.title;
 const beforeTitle=isGenericPair&&oldAction?actionDescription(before.run.domain,oldAction.action_id):oldOutcome?.title;
 const next=isGenericPair&&currentAction&&outcome.kind==='done'?currentTitle:outcome.next;
 const reason=outcome.reason||displayedDecisionReason(task);
 const beforeEvidence=isGenericPair&&previous?resultEvidence(previous,before,jtCopy('Evidence before the explanation')):'';
 const evidence=resultEvidence(task,view,isGenericPair?jtCopy('Evidence with the approved guidance'):jtCopy('Why this happened and what changed'));
 return jtCopyTemplate`<tr role="row" data-result-group="${group}"><td role="cell" data-label="Case"><strong>Case ${number}</strong>
   ${description?'<p>'+escapeText(description)+'</p>':''}
   ${run.repeats>1?'<span class="muted">Repeat '+escapeText(task.repeat)+'</span>':''}</td>
   <td role="cell" data-label="What happened"><span class="result-pill ${outcome.kind}">${escapeText(currentTitle)}</span>
   ${beforeTitle?jtCopy('<p class="before-outcome"><strong>Before the explanation:</strong> ')+escapeText(beforeTitle)+'</p>':''}
   ${reason?jtCopy('<p><strong>Reason:</strong> ')+escapeText(reason)+'</p>':''}
   <p class="muted">${task.status==='FAILED'&&task.receipt_ids?.length?readCopy('Last saved state: ','停止前に保存した状態　'):task.receipt_ids?.length?jtCopy('Saved result: '):jtCopy('Current case status: ')}${escapeText(stateDescription(task.state,run.domain))}</p></td>
   <td role="cell" data-label="What to do next"><p>${escapeText(next)}</p>${beforeEvidence}${evidence}</td></tr>`;
}
function cycleReason(error,domain){
 const action=domain?.actions?.find(a=>a.action_id===error.action_id);
 if(!action||!Number.isInteger(error.attempted_step)||!Number.isInteger(error.first_step))return serviceError(error).message;
 const label=actionDescription(domain,action.action_id);
 return readCopy('At step '+error.attempted_step+', “'+label+'” would return to the information used at the start of step '+error.first_step+'.',
  error.attempted_step+'回目の「'+label+'」を適用すると、'+error.first_step+'回目の判断前と同じ情報に戻ります。');
}
function taskOutcome(task,domain){
 const receipts=task.receipt_ids||[];
 if(task.status==='FAILED'&&task.error?.code==='DECISION_CYCLE')return {
  title:readCopy('Stopped before repeating a decision','判断の繰り返しを検出して停止'),
  reason:cycleReason(task.error,domain),
  next:readCopy('Check the approved condition and decide where the case should end or what must change before continuing.','どの対応で案件を終えるか、次の判断に必要な変化は何かを、承認した条件と原文で確認してください。'),kind:'failed'};
 if(task.status==='FAILED')return {title:jtCopy('Could not complete'),next:jtCopy('Review the failure details. This case has no completed result.'),kind:'failed'};
 if(task.status==='CANCELLED')return {title:jtCopy('Stopped'),next:jtCopy('No further step will start for this case.'),kind:'pending'};
 if(task.status==='LEASED')return {title:jtCopy('Still processing'),next:jtCopy('Wait for the saved result. You can stop new cases.'),kind:'pending'};
 if(task.status!=='COMPLETED')return {title:jtCopy('Waiting to finish'),next:jtCopy('Continue the remaining cases to get a result.'),kind:'pending'};
 if(!receipts.length)return {title:jtCopy('Result not verified'),next:jtCopy('There is no saved confirmation of an action. Inspect the result details.'),kind:'failed'};
 if(task.decision?.outcome==='HOLD')return {title:jtCopy('Waiting for review'),next:task.decision.missing_fields?.length?jtCopy('Information needed: ')+task.decision.missing_fields.map(id=>fieldLabel(domain,id)).join(', ')+'.':jtCopy('Check the explanation: more information or permission is needed before proceeding.'),kind:'held'};
 if(task.score?.labelled&&task.score.correct===false)return {title:jtCopy('Action needs review'),next:jtCopy('The saved action did not match the expected result for this case. Check the explanation before using this guidance.'),kind:'review'};
 return {title:actionDescription(domain,task.decision?.action_id),next:task.score?.labelled&&task.score.correct?jtCopy('The saved action matches the expected result for this case.'):jtCopy('The action was saved. No expected-answer check is available; a person must verify it.'),kind:'done'};
}
function taskEvidence(t,value){
 const domain=value.run.domain,receipts=(value.receipts||[]).filter(r=>(t.receipt_ids||[]).includes(r.receipt_id));
 const traces=(value.traces||[]).filter(r=>(t.trace_ids||[]).includes(r.trace_id));
 if(t.status==='FAILED'&&t.error?.code==='DECISION_CYCLE'){
  const rules=(t.error.rule_ids||[]).map(id=>domain.rules.find(rule=>rule.rule_id===id)).filter(Boolean);
  const evidence=rules.map(rule=>'<p>'+escapeText(rule.statement)+'</p>'+sourceReferences(rule.source_refs,value.source_metadata||value.run.evidence_sources_snapshot||[],{approvalVersion:domain.version})).join('');
  const history=(t.receipt_ids||[]).map(id=>receipts.find(receipt=>receipt.receipt_id===id)).filter(Boolean);
  const saved=history.map(receipt=>'<li>'+escapeText(actionDescription(domain,receipt.action_id))+' · '+
     escapeText(stateDescription(receipt.after_state,domain))+'</li>').join('');
  return '<p>'+escapeText(cycleReason(t.error,domain))+'</p>'+evidence+(saved?'<h4>'+
   readCopy('Steps saved before stopping','停止前に記録した工程')+'</h4><ol>'+saved+'</ol>':'');
 }
 const rules=(t.decision?.rule_ids||[]).map(id=>domain?.rules?.find(rule=>rule.rule_id===id)?.statement||humanize(id));
 const savedAction=savedPracticeAction(t,domain);
 const actionRecord=savedAction?jtCopy('<p><strong>Recorded action:</strong> ')+escapeText(actionDescription(domain,savedAction.action_id))+
   ' · '+escapeText(domain.title)+' v'+escapeText(domain.version)+'</p>'+
   (savedAction.description?'<p>'+escapeText(savedAction.description)+'</p>':''):'';
 const c=caseInput(t.case_id,value,t);
 return actionRecord+'<p>'+escapeText(t.status==='FAILED'&&t.error?(t.error.code==='INTERNAL_ERROR'?'This case did not complete. Review the saved details. Only unprocessed cases can be continued.':serviceError(t.error).message):displayedDecisionReason(t)||jtCopy('A final explanation is not available yet.'))+'</p>'+(t.decision?'<p class="muted">'+escapeText(t.decision_origin?.startsWith('APPROVED_RULE')?jtCopy('Applied from the approved conditions.'):jtCopy('Model-proposed decision.'))+jtCopy('</p><h4>Source evidence</h4>')+sourceReferences(t.decision.source_refs,value.source_metadata||value.run.evidence_sources_snapshot||[],{approvalVersion:domain.version}):'')+(c?jtCopy('<h4>Information used</h4>')+caseFacts(c,domain):'')+(rules.length?jtCopy('<h4>Guidance used</h4>')+rules.map(rule=>'<p>'+escapeText(rule)+'</p>').join(''):jtCopy('<p>No approved action rule is cited for this result.</p>'))+receipts.map(r=>jtCopy('<div class="receipt"><strong>Saved change in this practice case</strong><p>Before: ')+escapeText(stateDescription(r.before_state,domain))+jtCopy('</p><p>After: ')+escapeText(stateDescription(r.after_state,domain))+'</p><p class="muted">'+escapeText(r.committed_at)+'</p></div>').join('')+(!(t.receipt_ids||[]).length?jtCopy('<p>There is no saved confirmation of an action. No completed change is verified here.</p>'):!receipts.length?jtCopy('<p>A saved change is referenced. Open these details while connected to load the full record.</p>'):'')+jtCopy('<details><summary>Original decision, receipts and technical details</summary><pre>')+escapeText(JSON.stringify({case_id:t.case_id,status:t.status,error:t.error||null,decision_origin:t.decision_origin||'MODEL',proposed:t.raw_decision,applied:t.decision,state:t.state,receipt_ids:t.receipt_ids,receipts,traces:traces.map(x=>({trace_id:x.trace_id,mode:x.mode,purpose:x.purpose,elapsed_ms:x.elapsed_ms,attempts:x.attempts,error:x.error}))},null,2))+'</pre></details>';
}
function renderHandover(reference){
 const {approval, rules, sources, cases, actions} = reference;
 const fieldDefinitions = {input_fields: reference.fields};
 const action = id => actions.find(item => item.action_id === id);
 const defaultAction = action(reference.default_action_id);
 const status = {
   current: jtCopy('This version is current in this workspace.'),
   superseded: jtCopy('A later version is approved. These conditions describe the selected test.'),
   source_changed: jtCopy('The source material has changed since this test. Review current instructions before using these conditions.')
 };
 const caseList = cases.map(item => {
   const matched = item.rule_ids.map(id => rules.find(rule => rule.rule_id === id)?.statement || id);
   return jtCopyTemplate`<li><strong>${escapeText(item.case_id)}</strong> · ${escapeText(item.action_label)}
     <p>${matched.length ? escapeText(matched.join(' ')) : jtCopy('The default action applied.')}</p>
     <small>Receipt <code>${escapeText(item.receipt_id)}</code></small></li>`;
 }).join('');
 const ruleList = rules.map(rule => {
   const examples = cases.filter(item => item.steps.some(step => step.rule_ids.includes(rule.rule_id)));
   const result = action(rule.action_id);
   return jtCopyTemplate`<article class="rule">
     <h4>${escapeText(rule.action_label)}</h4>
     <p>${escapeText(rule.statement)}</p>
     <div class="rule-conditions">${escapeText(conditions(rule, fieldDefinitions))}</div>
     ${result?.description ? '<p>' + escapeText(result.description) + '</p>' : ''}
     <details><summary>Source passages and tested cases</summary>
       ${sourceReferences(rule.source_refs, sources,{workspaceId:reference.workspace_id,recordId:approval.record_id})}
       <p>${examples.length ? jtCopy('Matched in this test: ') + examples.map(item => escapeText(item.case_id)).join(', ') : jtCopy('No case in this test matched this condition.')}</p>
       <p class="muted">Rule priority ${escapeText(rule.priority)} · ${escapeText(rule.rule_id)}</p>
     </details></article>`;
 }).join('');
 const sourcesList = sources.map(source => `<li><strong>${escapeText(source.name || source.source_id)}</strong>${source.current_matches ? '' : ' · changed or unavailable'}<br><code>${escapeText(source.version_hash)}</code></li>`).join('');
 return jtCopyTemplate`<h3>${escapeText(reference.title)}</h3><p>${escapeText(reference.goal)}</p>
   <p><strong>Approved version ${escapeText(reference.version)}</strong> · ${escapeText(approval.reviewer_name)} · <time>${escapeText(approval.approved_at)}</time></p>
   <p class="${reference.currency === 'current' ? 'muted' : 'warning'}">${escapeText(status[reference.currency] || jtCopy('The status of these conditions could not be confirmed.'))}</p>
   ${reference.mode === 'MOCK' ? jtCopy('<p class="warning">This test used simulated data processing.</p>') : ''}
   ${ruleList}<div class="guide-stop"><h4>When no rule permits an action</h4><p>${escapeText(defaultAction?.label || reference.default_action_id)}${defaultAction?.description ? ' · ' + escapeText(defaultAction.description) : ''}</p></div>
   <details><summary>Final case actions and limits of this test</summary><ul>${caseList}</ul><ul>${reference.limitations.map(limit => '<li>' + escapeText(limit) + '</li>').join('')}</ul></details>
   <details><summary>Approval record and source versions</summary><p>Approval <code>${escapeText(approval.record_id)}</code></p><p>Test <code>${escapeText(reference.run_id)}</code></p><ul>${sourcesList}</ul></details>`;
}
function prepareHandover(value){
 const host = $('handover-reference');
 host.replaceChildren();
 const run = value.run;
 if (recorded || currentRun !== run.run_id || run.arm !== 'C_JT_RULES' || run.split !== 'dev' ||
     run.execution_protocol !== 'APPROVED_RULE_ENGINE_V1' || run.cancelled || !value.metrics.total || value.metrics.counts.COMPLETED !== value.metrics.total) return;
 const panel = document.createElement('details');
 const summary = document.createElement('summary');
 summary.textContent = jtCopy('Open the handover guide for this test');
 const body = document.createElement('div');
 panel.append(summary, body);
 host.append(panel);
 let requestNumber = 0;
 panel.addEventListener('toggle', async () => {
   const request = ++requestNumber;
   body.replaceChildren();
   if (!panel.open) return;
   body.textContent = jtCopy('Loading the approved conditions…');
   const stillSelected = () => panel.isConnected && panel.open && request === requestNumber &&
     !recorded && currentRun === run.run_id;
   try {
     const reference = await api('/runs/' + encodeURIComponent(run.run_id) + '/handover', null, 'GET');
     if (stillSelected() && reference.run_id === run.run_id) body.innerHTML = renderHandover(reference);
   } catch (error) {
     if (stillSelected()) body.textContent = jtCopy('The handover guide could not be opened. ') + error.message;
   }
 });
}
/* Owner-only comparison of completed runs in this workspace. */
let ownedComparisonState = null;
let savedTestOpening = 0;
let ambiguousComparisonFor = null;

function showOriginalRunRecords(available, expanded = false) {
  const comparison = $('comparison');
  const table = $('results-table');
  if (!comparison || !table) return;
  let button = $('workflow-original-toggle');
  if (available && !button) {
    button = document.createElement('button');
    button.id = 'workflow-original-toggle';
    button.type = 'button';
    button.className = 'secondary';
    button.setAttribute('aria-controls', 'results-table');
    const question = comparison.querySelector('.jt-compare-question');
    if (question) question.after(button);
    else comparison.prepend(button);
  }
  if (available) {
    button.textContent = document.documentElement.lang === 'ja' ? '元の検証記録と採点' : 'Original test records and scores';
    button.setAttribute('aria-expanded', String(expanded));
    button.onclick = () => {
      if (!ownedComparisonState) return;
      ownedComparisonState.originalOpen = !ownedComparisonState.originalOpen;
      showOriginalRunRecords(true, ownedComparisonState.originalOpen);
    };
  } else if (button) button.remove();
  for (const item of [...comparison.children, table]) {
    if (item === button || item.classList.contains('jt-compare-question')) continue;
    if (available && !expanded && !item.hidden) {
      item.dataset.foldedByComparison = '1';
      item.hidden = true;
    } else if ((!available || expanded) && item.dataset.foldedByComparison) {
      delete item.dataset.foldedByComparison;
      item.hidden = false;
    }
  }
}

function revealOriginalRunRecords() {
  if (!ownedComparisonState || !$('workflow-original-toggle')) return;
  ownedComparisonState.originalOpen = true;
  showOriginalRunRecords(true, true);
}

function clearOwnedComparison() {
  const host = $('workflow-run-comparison');
  ownedComparisonState = null;
  showOriginalRunRecords(false);
  if (!host) return;
  window.JTWorkflowComparison?.clear(host);
  host.textContent = '';
  host.hidden = true;
}

function ownedComparisonNotice(host, message, retry) {
  host.hidden = false;
  const status = document.createElement('p');
  status.className = 'muted';
  status.setAttribute('role', 'status');
  status.textContent = message;
  host.textContent = '';
  host.append(status);
  if (!retry) return;
  const button = document.createElement('button');
  button.type = 'button';
  button.className = 'secondary';
  button.textContent = document.documentElement.lang === 'ja' ? '再読み込み' : 'Try again';
  button.onclick = retry;
  host.append(button);
}

function showOwnedComparison(before, after, pairIsLinked, options) {
  const host = $('workflow-run-comparison');
  if (!host) return;
  const run = after.run;
  const workspaceId = ws?.workspace_id;
  const language = document.documentElement.lang === 'ja' ? 'ja' : 'en';
  const say = (en, ja) => language === 'ja' ? ja : en;
  if (recorded || !workspaceId || workspaceId !== run.workspace_id || run.arm !== 'C_JT_RULES' ||
      run.split !== 'dev' || !(run.domain?.version > 0)) {
    clearOwnedComparison();
    return;
  }
  if (ws.status === 'STALE' || !pairIsLinked || !before || before.run.workspace_id !== workspaceId) {
    clearOwnedComparison();
    const message = ambiguousComparisonFor === run.run_id
      ? say('More than one earlier test matches. The saved record does not identify which one to compare.', '条件に合う補足前の検証が複数あり、どれと比較するかを記録から特定できません。')
      : !after.metrics.complete
      ? say('The comparison will appear when both tests finish.', '補足前と補足後の検証が終わると、案件の比較を表示します。')
      : say('A matching earlier test could not be verified for this workflow.', '同じ案件で比較できる補足前の検証記録を確認できません。');
    ownedComparisonNotice(host, message);
    return;
  }
  const left = before.run.run_id;
  const right = run.run_id;
  const key = JSON.stringify([workspaceId, left, right]);
  const permission = admin;
  if (!ownedComparisonState || ownedComparisonState.key !== key || ownedComparisonState.permission !== permission) {
    clearOwnedComparison();
    ownedComparisonState = {key, permission, exports: new Map(), reads: new Map(), models: new Map(), revision: 0};
  }
  const state = ownedComparisonState;
  if (state.models.size) showOriginalRunRecords(true, state.originalOpen);
  const revision = ++state.revision;
  const samePair = () => ownedComparisonState === state && !recorded && admin === permission &&
    ws?.workspace_id === workspaceId && ws.status !== 'STALE' && visibleRunSnapshot?.run.run_id === right;
  const active = () => samePair() && state.revision === revision;
  // Source bytes are language-independent. A language refresh preserves rights to this exact pair.
  const sourceActive = () => samePair() && state.models.size > 0;
  function loadExport(view) {
    if (Array.isArray(view.receipts) && Array.isArray(view.traces)) return Promise.resolve(view);
    const id = view.run.run_id;
    if (!state.exports.has(id)) {
      const request = api('/exports/' + encodeURIComponent(id), null, 'GET')
        .then(result => {
          if (result?.run?.run_id !== id || result.run.workspace_id !== workspaceId ||
              !Array.isArray(result.receipts) || !Array.isArray(result.traces)) throw Error('WRONG_EXPORT');
          return result;
        }).catch(error => {state.exports.delete(id); throw error;});
      state.exports.set(id, request);
    }
    return state.exports.get(id);
  }
  async function openSource(citation) {
    if (!sourceActive()) throw Error('STALE_COMPARISON');
    const path = citation?.href;
    if (typeof path !== 'string' || !/^\/api\/v1\/history\/[A-Za-z0-9_-]+\/sources\/[^/?#]+$/.test(path) ||
        path.split('/').pop() !== encodeURIComponent(citation.sourceId))
      throw Error('INVALID_SOURCE');
    const response = await fetch(path, {headers: permission ? {'X-JT-Admin': permission} : {}, credentials: 'same-origin', redirect: 'error'});
    if (!response.ok || !sourceActive()) throw Error('SOURCE_UNAVAILABLE');
    const blob = await response.blob();
    if (!crypto.subtle || !/^[0-9a-f]{64}$/.test(citation.versionHash)) throw Error('UNVERIFIED_SOURCE');
    const digest = await crypto.subtle.digest('SHA-256', await blob.arrayBuffer());
    const hash = Array.from(new Uint8Array(digest), value => value.toString(16).padStart(2, '0')).join('');
    if (hash !== citation.versionHash) throw Error('UNVERIFIED_SOURCE');
    if (!sourceActive()) throw Error('STALE_COMPARISON');
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.download = citation.name || citation.sourceName || path.split('/').pop();
    a.href = url;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  function mount(model) {
    if (!active()) return;
    host.hidden = false;
    window.JTWorkflowComparison.mount(host, model, {...options, language, openSource});
    showOriginalRunRecords(true, state.originalOpen);
  }
  const path = '/comparisons/' + encodeURIComponent(left) + '/' + encodeURIComponent(right);
  async function load() {
    if (!active()) return;
    if (state.models.has(language)) { mount(state.models.get(language)); return; }
    if (!state.models.size) {
      ownedComparisonNotice(host, say('Checking the saved case decisions…', '保存済みの判断記録を照合しています。'));
    }
    try {
      const checked = verifiedComparison?.before_run_id === left && verifiedComparison.after_run_id === right
        ? verifiedComparison : await api(path, null, 'GET');
      if (!active()) return;
      if (!checked?.comparable || checked.before_run_id !== left || checked.after_run_id !== right) throw Error('PAIR_UNAVAILABLE');
      if (!state.reads.has(language)) {
        const request = api(path + '/evidence?language=' + language, null, 'GET')
          .catch(error => {state.reads.delete(language); throw error;});
        state.reads.set(language, request);
      }
      const evidence = await state.reads.get(language);
      if (!active()) return;
      if (evidence.before_run_id !== left || evidence.after_run_id !== right || !Array.isArray(evidence.cards)) throw Error('PAIR_UNAVAILABLE');
      const [prior, current] = await Promise.all([loadExport(before), loadExport(after)]);
      if (!active()) return;
      const model = window.JTWorkflowComparisonModel.build({before: prior, after: current, comparison: checked, evidence});
      if (!model || !Array.isArray(model.rows) || !model.rows.length) throw Error('PAIR_UNAVAILABLE');
      state.models.set(language, model);
      mount(model);
    } catch (error) {
      if (!active()) return;
      state.models.clear();
      showOriginalRunRecords(false);
      window.JTWorkflowComparison?.clear(host);
      const denied = [401, 403, 404].includes(error.details?.status);
      const unverified = error.message === 'PAIR_UNAVAILABLE' || error.message === 'WRONG_EXPORT' ||
        ['COMPARISON_UNAVAILABLE', 'INVALID_EVIDENCE'].includes(error.details?.code);
      const message = denied ? say('This comparison is unavailable with your current access.', '現在のアクセス権では、この比較を表示できません。')
        : unverified ? say('The records for this comparison could not be verified.', '補足前後の記録を照合できないため、この比較は表示できません。')
        : say('The saved comparison could not be loaded.', '保存済みの比較を読み込めませんでした。');
      ownedComparisonNotice(host, message, denied || unverified ? null : load);
    }
  }
  host.hidden = false;
  if (state.models.has(language)) { mount(state.models.get(language)); return; }
  if (!state.models.size) ownedComparisonNotice(host, say('Checking the saved case decisions…', '保存済みの判断記録を照合しています。'));
  // Reaching a linked result is the loading boundary. Browsing workspaces and single runs does not export evidence.
  load();
}

function showRun(value){
 visibleRunSnapshot=value;
 prepareHandover(value);
 
 const r=value.run,m=value.metrics;$('resume').hidden=!currentRun||recorded||m.complete||r.code_hash!==activeCodeHash;$('cancel').hidden=!currentRun||recorded||m.complete||r.code_hash!==activeCodeHash;$('next-teach').hidden=Boolean(ws?.frozen)||recorded;$('download').hidden=!currentRun||recorded;$('fix-result').hidden=!currentRun||recorded||!m.complete;if(startingTest(r))beforeRun=value;else if(r.arm==='C_JT_RULES')afterRun=value;updateRunControls();
 const armNames={A_SOURCE_ONLY:jtCopy('Original instructions'),B_TEXT_ADDED:jtCopy('Instructions and task owner’s explanation'),C_JT_RULES:jtCopy('Instructions and approved guidance')};
 $('run-status').textContent=jtCopyTemplate`${recorded?jtCopy('Recorded result · '):''}${r.execution_protocol?jtCopy('Approved workflow · '):''}${armNames[r.arm]||humanize(r.arm)} · ${m.counts.COMPLETED} of ${m.total} cases finished${m.counts.FAILED?' · '+m.counts.FAILED+jtCopy(' could not complete'):''}${m.counts.CANCELLED?' · '+m.counts.CANCELLED+jtCopy(' stopped'):''}${r.cancelled?' · Processing stopped (a case already underway may still finish)':''}${m.stale?' · Instructions have changed since this test':''}`;
 const comparable=comparableRuns(beforeRun,afterRun);
 const outcomes=value.tasks.map(t=>taskOutcome(t,r.domain));
 const isExpense = JTExpenseComparison.matches(r.domain);
 if(isExpense)value.tasks.forEach((t,i)=>{
   const outcome=outcomes[i], action=t.decision?.action_id;
   if(!action || !['done','held'].includes(outcome.kind))return;
   const facts=caseInput(t.case_id,value,t)?.facts;
   if(JTExpenseComparison.completed(action))outcome.title=jtCopy('Document check complete');
   if(r.arm==='C_JT_RULES' && (r.execution_protocol==='APPROVED_RULE_ENGINE_V1'||t.decision_origin?.startsWith('APPROVED_RULE'))) {
     const guidance=JTExpenseComparison.handoff({after:action,facts,rule_ids:t.decision.rule_ids,
       missing_fields:t.decision.missing_fields,decision_origin:t.decision_origin,version:r.domain.version});
     outcome.next=guidance.next;
     outcome.reason=guidance.reason;
   }
 });
 const count=kind=>outcomes.filter(x=>x.kind===kind).length;
 const category=(task,outcome)=>outcome.kind==='held'&&task.decision?.missing_fields?.length?'missing':
   ['held','review'].includes(outcome.kind)?'review':outcome.kind==='done'?'done':'unverified';
 const groups=value.tasks.map((t,i)=>category(t,outcomes[i]));
 const missing=groups.filter(k=>k==='missing').length;
 $('comparison').innerHTML=[[r.execution_protocol?jtCopy('Workflow proceeded'):jtCopy('AI proceeded'),count('done'),jtCopy('An action was saved in the tested case. Check its result and supporting evidence.')],[jtCopy('Information to clarify'),missing,jtCopy('Supply the listed missing information, then test the case again.')],[jtCopy('Needs a person’s review'),count('held')-missing+count('review'),jtCopy('Check why the case stopped, or why the saved action needs correction.')],[jtCopy('Not verified'),count('pending')+count('failed'),jtCopy('These cases have no verified result. Technical failures are shown separately in each case.')]].map(([label,n,detail],i)=>`<button type="button" class="metric result-filter" data-result-filter="${['done','missing','review','unverified'][i]}" aria-pressed="false" ${n?'':'disabled'}><span class="metric-heading"><span class="metric-label">${label}</span><strong>${n}</strong></span><span>${detail}</span></button>`).join('');
 const expensePair=isExpense && comparable && afterRun?.run.run_id===r.run_id;
 const linkedBaseline=beforeRun && (r.baseline_run_id===beforeRun.run.run_id ||
   verifiedComparison?.comparable && verifiedComparison.before_run_id===beforeRun.run.run_id && verifiedComparison.after_run_id===r.run_id);
 const genericPair=!isExpense && !recorded && comparable && linkedBaseline && r.split==='dev' &&
   r.arm==='C_JT_RULES' && r.execution_protocol==='APPROVED_RULE_ENGINE_V1' &&
   beforeRun.run.domain.domain_id===r.domain.domain_id && beforeRun.run.domain.version<r.domain.version &&
   afterRun?.run.run_id===r.run_id;
 let pairedGroups=null;
 if(expensePair){
   const done=(t)=>t?.status==='COMPLETED' && t.receipt_ids?.length && JTExpenseComparison.completed(t.decision?.action_id);
   const hold=(t)=>t?.status==='COMPLETED' && t.receipt_ids?.length && t.decision?.outcome==='HOLD';
   pairedGroups=value.tasks.map(t=>{
     const prev=beforeRun.tasks.find(p=>p.case_id===t.case_id && p.repeat===t.repeat);
     return {before:Boolean(done(prev)),after:Boolean(done(t)),gained:Boolean(prev?.status==='COMPLETED' && prev.receipt_ids?.length && !done(prev) && done(t)),held:Boolean(hold(prev)&&hold(t))};
   });
   const counts=key=>pairedGroups.filter(group=>group[key]).length;
   const buttons=[['before',jtCopy('Complete before')],['after',jtCopy('Complete after')],['gained',jtCopy('Newly complete')],['held',jtCopy('Still on hold')]];
   $('comparison').innerHTML=jtCopy('<div class="paired-summary"><h3>Document checks completed: ')+counts('before')+' → '+counts('after')+jtCopy('</h3><p>Same ')+value.tasks.length+(r.repeats>1?jtCopy(' case attempts'):jtCopy(' claims'))+jtCopy(' before and after approved guidance.</p>')+pairedFilters(pairedGroups,buttons)+'</div>'+$('comparison').innerHTML;
 }else if(genericPair){
   pairedGroups=practicePairGroups(beforeRun,value);
   const buttons=[['progressed',jtCopy('Moved off hold')],['stopped',jtCopy('Newly on hold')],['rerouted',jtCopy('Different action')],['same',jtCopy('Same action')],['held',jtCopy('Still on hold')]];
   if(pairedGroups.some(group=>group.unverified))buttons.push(['unverified',jtCopy('No paired decision')]);
   $('comparison').innerHTML=jtCopy('<div class="paired-summary"><h3>What changed with the approved guidance?</h3><p>Same ')+value.tasks.length+
     (r.repeats>1?jtCopy(' practice case attempts'):jtCopy(' practice cases'))+jtCopy(' · approved v')+escapeText(beforeRun.run.domain.version)+' → v'+escapeText(r.domain.version)+
     jtCopy('. Select a group to compare its saved decisions and source passages.</p>')+pairedFilters(pairedGroups,buttons)+'</div>'+$('comparison').innerHTML;
 }
 if(r.mode==='MOCK')$('comparison').innerHTML+=jtCopy('<p class="warning">Simulation mode. These are simulated outcomes, not measured AI performance.</p>');
 const reviewNote=comparable&&verifiedComparison?.code_review?'<p class="muted">'+escapeText(verifiedComparison.code_review)+'</p>':'';
 const scores=[[jtCopy('This test'),value],...(comparable?[[jtCopy('Before the explanation'),beforeRun],[jtCopy('With the approved guidance'),afterRun]]:[])];
 const scoreDetails=jtCopyTemplate`<details id="measured-scores" class="score-details"><summary>Measured scores and test details</summary><p>A correct hold is a correct decision, but not an autonomous completion. Correctness rates require an expected answer for each case.</p><div class="scroll"><table><thead><tr><th>Test</th><th>Correct autonomous completion</th><th>Correct decisions, including hold</th><th>Critical errors</th><th>Task owner’s supplements</th><th>Tokens used</th><th>Execution time</th></tr></thead><tbody>${measurementRows(scores)}</tbody></table></div><p class="muted">Supplements count approved explanations. Tokens include recorded input, output and thinking tokens, including retries. Execution time totals the recorded decision traces. Rule-engine traces contain no model calls. Preparation and time spent by people are separate.</p>${!Array.isArray(value.traces)&&!recorded?jtCopy('<button id="load-measurements" class="secondary">Load token usage from the saved record</button>'):''}<p class="muted">${m.total} case attempts / ${m.unique_cases} unique cases · ${m.holds} holds · ${m.counts.FAILED} technical failures</p>${beforeRun&&afterRun&&!comparable?jtCopy('<p class="warning">No before/after score comparison: both runs must be complete and use the same cases, repeats, model settings and code, with unchanged source evidence.</p>'):''}${comparable&&(beforeRun.metrics.counts.FAILED||afterRun.metrics.counts.FAILED||beforeRun.metrics.counts.CANCELLED||afterRun.metrics.counts.CANCELLED)?jtCopy('<p class="warning">Technical failures remain in these rates. The difference alone does not establish a teaching benefit.</p>'):''}${reviewNote}<p class="muted">Execution: ${escapeText(r.execution_protocol?jtCopy('Approved conditions'):r.mode)} · Preparation model: ${escapeText(r.model_settings?.model||'not recorded')} · Rule version: ${escapeText(r.domain?.version??'not recorded')} · Started: ${escapeText(r.created_at||'not recorded')}</p><details><summary>Original metrics and run identifiers</summary><pre>${escapeText(JSON.stringify({run_id:r.run_id,arm:r.arm,code_hash:r.code_hash,model_settings:r.model_settings,metrics:m},null,2))}</pre></details></details>`;
 const rows=value.tasks.map((task,i)=>{
   const previous=genericPair?pairedGroups[i].previous:expensePair?beforeRun.tasks.find(t=>t.case_id===task.case_id&&t.repeat===task.repeat):null;
   return caseResultRow(task,value,outcomes[i],groups[i],previous,beforeRun,genericPair,isExpense);
 });
 $('results-table').innerHTML=jtCopy('<div class="case-table-wrap"><table class="case-results" role="table"><thead role="rowgroup"><tr role="row"><th scope="col" role="columnheader">Case</th><th scope="col" role="columnheader">What happened</th><th scope="col" role="columnheader">What to do next</th></tr></thead><tbody role="rowgroup">')+rows.join('')+'</tbody></table></div>'+scoreDetails;
 const filters=$('comparison').querySelectorAll('[data-result-filter]');
 function selectResults(key){
   filters.forEach(b=>b.setAttribute('aria-pressed',String(key===b.dataset.resultFilter)));
   $('results-table').querySelectorAll('[data-result-group]').forEach((row,i)=>{row.hidden=key.startsWith('pair-') ? !pairedGroups?.[i]?.[key.slice(5)] : Boolean(key && key!==row.dataset.resultGroup);});
   $('show-all-result-cases').hidden=!key;
 }
 $('results-table').insertAdjacentHTML('afterbegin',jtCopy('<button type="button" class="secondary" id="show-all-result-cases" hidden>Show all case results</button>'));
 $('show-all-result-cases').onclick=()=>selectResults('');
 filters.forEach(b=>{b.onclick=()=>selectResults(b.getAttribute('aria-pressed')==='true'?'':b.dataset.resultFilter);});
 if($('load-measurements'))bind('load-measurements',async()=>{const items=[...new Map(scores.map(([,v])=>[v.run.run_id,v])).values()];const loaded=await Promise.all(items.map(v=>Array.isArray(v.traces)?v:api('/exports/'+v.run.run_id,null,'GET')));for(const full of loaded){if(startingTest(full.run))beforeRun=full;else if(full.run.arm==='C_JT_RULES')afterRun=full;}showRun(loaded.find(v=>v.run.run_id===r.run_id));$('measured-scores').open=true;notify(jtCopy('Recorded token usage loaded. No AI request was made.'));});
 const evidenceViews=new Map([[r.run_id,value]]);
 if(genericPair)evidenceViews.set(beforeRun.run.run_id,beforeRun);
 const exportsByRun=new Map();
 if(!recorded)$('results-table').querySelectorAll('details[data-task]').forEach(details=>{
   const runId=details.dataset.run;
   if(evidenceViews.get(runId)?.receipts)return;
   details.addEventListener('toggle',async()=>{
     if(!details.open||details.dataset.loaded)return;
     details.dataset.loaded='loading';
     try{
       if(!exportsByRun.has(runId))exportsByRun.set(runId,api('/exports/'+encodeURIComponent(runId),null,'GET'));
       const full=await exportsByRun.get(runId);
       const task=full.tasks.find(t=>t.task_id===details.dataset.task);
       if(full.run.run_id!==runId||!task)throw Error('This saved decision was not found in the selected test.');
       const label=details.querySelector('summary').textContent;
       details.innerHTML='<summary>'+escapeText(label)+'</summary>'+taskEvidence(task,full);
       details.dataset.loaded='true';
     }catch(error){
       details.dataset.loaded='';
       exportsByRun.delete(runId);
       const message=document.createElement('p');
       message.textContent=jtCopy('The saved change could not be loaded. ')+error.message;
       details.append(message);
     }
   });
 });
 showOwnedComparison(beforeRun, value, Boolean(linkedBaseline && (genericPair || expensePair)), r.mode==='LOCAL_OV'?{}:{
   askCase(caseId) {
     const matches = value.tasks.map((task, index) => ({task, index})).filter(row => row.task.case_id === caseId);
     if (matches.length !== 1 || visibleRunSnapshot?.run.run_id !== r.run_id) return;
     selectResults('');
     const container = $('results-table');
     const row = container.querySelectorAll('tr[data-result-group]')[matches[0].index];
     const detail = [...(row?.querySelectorAll('details[data-run]') || [])].find(node => node.dataset.run === r.run_id);
     const input = $('comparison').querySelector('.jt-compare-question input');
     if (!detail || !input) return;
     container.querySelectorAll('details[open][data-run]').forEach(node => { if (node !== detail) node.open = false; });
     detail.open = true;
     input.focus();
   }
 });
 if (!recorded && ws?.workspace_id===r.workspace_id) window.JTFollowup?.mount(value);
 if (!recorded && linkedBaseline && (genericPair || expensePair) && window.JTComparisonQuestions) {
   const questionHost = document.createElement('section');
   questionHost.lang = document.documentElement.lang;
   $('comparison').prepend(questionHost);
   const rowsForCases = () => [...$('results-table').querySelectorAll('tr[data-result-group]')];
   window.JTComparisonQuestions.mount(questionHost, {
     onDevice: r.mode === 'LOCAL_OV',
     selection: {kind: 'runs', before_run_id: beforeRun.run.run_id, after_run_id: r.run_id},
     ownerHeaders: () => admin ? {'X-JT-Admin': admin} : {},
     selectedCase: () => {
       const active = rowsForCases().map((row, index) => row.querySelector('details[open][data-run]') ? index : -1).filter(index => index >= 0);
       return active.length === 1 ? value.tasks[active[0]].case_id : undefined;
     },
     open: item => {
       revealOriginalRunRecords();
       selectResults('');
       const index = value.tasks.findIndex(task => task.case_id === item.case_id && task.repeat === item.repeat);
       const row = rowsForCases()[index];
       const detail = [...(row?.querySelectorAll('details[data-run]') || [])].find(node => node.dataset.run === r.run_id);
       if (detail) {
         detail.open = true;
         detail.querySelector('summary')?.focus();
         detail.scrollIntoView({block: 'center'});
       }
     },
   });
 } else if (typeof JTResultQuestions!=='undefined') JTResultQuestions.mount($('results-table'),value,{
   outcomes, imported:recorded, before:!recorded && linkedBaseline && (genericPair||expensePair) ? beforeRun : null,
   open:row=>{
     selectResults('');
     const tr=$('results-table').querySelectorAll('tr[data-result-group]')[row.index];
     const detail=[...(tr?.querySelectorAll('details[data-run]')||[])].find(d=>d.dataset.run===r.run_id);
     if(detail){detail.open=true;detail.querySelector('summary').focus();detail.scrollIntoView({block:'center'});}
   }
 });
 updateNextStep();
}
function recordPerson(){const name=$('reviewer-name').value.trim();if(!name){$('reviewer-name').focus?.();$('reviewer-name').scrollIntoView?.({block:'center'});throw Error(jtCopy('Enter the responsible person’s name before finalizing this record.'));}return {reviewer_name:name,memo:$('record-memo').value};}
function clearRecordNote(){$('record-memo').value='';$('history-list').innerHTML='';$('history-comparison').innerHTML='';}
const historyKinds={requirements_review:jtCopy('Requirements review'),workflow_approval:jtCopy('Conditions approved'),workflow_reuse:jtCopy('Earlier conditions reused'),case_confirmation:jtCopy('Case facts confirmed'),manual_case_change:jtCopy('Case data confirmed'),teaching_approval:jtCopy('Explanation approved'),evaluation_lock:jtCopy('Evaluation locked'),test_result:jtCopy('Test result finalized')};
function fixedRecordView(record){
 const reviewed=record.task_owner_review,ja=document.documentElement.lang==='ja';
 const reviewTrail=reviewed?'<dl class="approval-trail"><dt>'+ (ja?'担当者の確認':'Reviewed by the task owner')+'</dt><dd>'+escapeText(reviewed.reviewer_name)+' · '+escapeText(reviewed.reviewed_at)+'</dd>'+(reviewed.review_note?'<dd>'+escapeText(reviewed.review_note)+'</dd>':'')+'<dt>'+(ja?'責任者の承認':'Approved by the responsible person')+'</dt><dd>'+escapeText(record.reviewer_name)+' · '+escapeText(record.recorded_at)+'</dd></dl>':'';
 const s=record.snapshot,heading='<p class="muted">'+escapeText(historyKinds[record.kind]||humanize(record.kind))+' · '+escapeText(record.reviewer_name)+' · '+escapeText(record.recorded_at)+'</p>'+reviewTrail+JTEvidenceText.html(record.memo);
 let body='';
 if(s.checks)body='<p>'+escapeText(s.summary)+'</p>'+s.checks.map(c=>'<h4>'+escapeText(humanize(c.aspect))+'</h4><p>'+escapeText(c.finding)+'</p>'+sourceReferences(c.source_refs,record.source_metadata,{recordId:record.record_id})).join('');
 else if(s.domain)body='<h3>'+escapeText(s.domain.title)+'</h3><p>'+escapeText(s.domain.goal)+'</p>'+renderRules(s.domain.rules,s.domain,record.source_metadata,{recordId:record.record_id});
 else if(s.case){
  const failure=caseReadFailure(s);
  const manual=failure?'<p>'+failure+readCopy(' The reviewer confirmed the case fields.','担当者が案件の項目を確認しました。')+'</p>':'';
  body=manual+'<p>'+escapeText(s.case.raw_text)+'</p>'+caseFacts(s.case,{input_fields:s.input_fields||[],state_fields:[]});
 }
 else if(s.cases)body=s.cases.map(c=>'<p>'+escapeText(c.raw_text)+'</p>'+caseFacts(c,{input_fields:s.input_fields||[],state_fields:[]})).join('');
 else if(s.metrics){
  const {COMPLETED:completed,FAILED:failed}=s.metrics.counts;
  const counts=ja?`完了 ${completed}件 · 処理エラー ${failed}件 · 確認待ち ${s.metrics.holds}件`:`${completed} completed · ${failed} technical failures · ${s.metrics.holds} held for review`;
  body='<p>'+escapeText(counts)+'</p>'+s.tasks.map(t=>'<h4>'+escapeText(t.case_id)+'</h4>'+
   (t.decision?.explanation?JTEvidenceText.html(displayedDecisionReason(t),{tag:'p'}):'<p>'+escapeText(humanize(t.status))+'</p>')).join('');
 }
 else body=jtCopy('<p>Evaluation settings and evidence versions were finalized.</p>');
 const files=record.source_metadata.map(src=>'<li><button class="text-button" data-history-source="'+escapeText(src.source_id)+'" data-history-record="'+escapeText(record.record_id)+'" data-source-name="'+escapeText(src.name)+'">'+escapeText(src.name)+'</button></li>').join('');
 return heading+body+jtCopy('<details><summary>Evidence and original record</summary><ul>')+files+jtCopy('</ul><p>Record hash: ')+escapeText(record.record_hash)+'</p><pre>'+escapeText(JSON.stringify(record,null,2))+'</pre></details>';
}
function bindHistorySources(){document.querySelectorAll('[data-history-source]').forEach(button=>{button.onclick=()=>action(async()=>{const path='/api/v1/history/'+encodeURIComponent(button.dataset.historyRecord)+'/sources/'+encodeURIComponent(button.dataset.historySource),response=await fetch(path,{credentials:'same-origin',headers:admin?{'X-JT-Admin':admin}:{}});if(!response.ok)throw Error(jtCopy('The original evidence file could not be opened.'));const url=URL.createObjectURL(await response.blob()),a=document.createElement('a');a.href=url;a.download=button.dataset.sourceName;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);notify(jtCopy('Original evidence downloaded from the finalized record.'));});});}
async function loadHistory(){
 if(!ws)throw Error(jtCopy('Open a workspace first.'));const {records}=await api('/workspaces/'+ws.workspace_id+'/history',null,'GET');
 $('history-comparison').innerHTML='';
 if(!records.length){$('history-list').textContent=jtCopy('No finalized records in this workspace.');return;}
 const opts=records.map(r=>'<option value="'+escapeText(r.record_id)+'">'+escapeText((historyKinds[r.kind]||r.kind)+' · '+r.reviewer_name+' · '+r.recorded_at)+'</option>').join('');
 $('history-list').innerHTML=jtCopy('<label for="history-current">Record</label><select id="history-current">')+opts+jtCopy('</select><label for="history-previous">Compare with (optional)</label><select id="history-previous"><option value="">No comparison</option>')+opts+jtCopy('</select><div class="history-actions"><button id="compare-history" class="secondary">Read selected records</button><button id="delete-history" class="text-button danger">Delete selected record</button><button id="reset-history" class="text-button danger">Reset history</button></div>');
 const currentRecord=$('history-current'), comparisonRecord=$('history-previous');
 comparisonRecord.value='';
 const syncComparisonOptions=()=>{
  if(comparisonRecord.value===currentRecord.value)comparisonRecord.value='';
  for(const option of comparisonRecord.options)option.disabled=option.value===currentRecord.value;
 };
 currentRecord.onchange=syncComparisonOptions;
 syncComparisonOptions();
 bind('compare-history',async()=>{
  const currentId=currentRecord.value, comparisonId=comparisonRecord.value;
  const left=await api('/history/'+currentId,null,'GET');
  const right=comparisonId&&comparisonId!==currentId?await api('/history/'+comparisonId,null,'GET'):null;
  $('history-comparison').innerHTML='<div class="history-compare '+(right?'two-records':'')+'"><article>'+fixedRecordView(left)+'</article>'+(right?'<article>'+fixedRecordView(right)+'</article>':'')+'</div>';
  bindHistorySources();
  notify(jtCopy('Finalized records opened. No evidence, decision or AI result has been changed.'));
 });
 bind('delete-history',async()=>{
  const selected=records.find(r=>r.record_id===$('history-current').value);if(!selected)throw Error(jtCopy('Select a record first.'));
  if(!window.confirm(jtCopy('Delete this finalized record?\n\n')+(historyKinds[selected.kind]||humanize(selected.kind))+' · '+selected.reviewer_name+'\n'+selected.recorded_at+jtCopy('\n\nThis cannot be undone. Current materials, approved conditions and test results will remain.')))return;
  await api('/history/delete',{workspace_id:ws.workspace_id,record_id:selected.record_id,confirmed:true});await loadHistory();notify(jtCopy('The selected history record was deleted.'));
 });
 bind('reset-history',async()=>{
  if(!window.confirm(jtCopy('Delete all ')+records.length+' finalized records in this workspace?\n\nThis cannot be undone. Current materials, approved conditions and test results will remain.'))return;
  await api('/history/reset',{workspace_id:ws.workspace_id,record_ids:records.map(r=>r.record_id),confirmed:true});await loadHistory();notify(jtCopy('Decision history was reset for this workspace.'));
 });
}
bind('load-history',loadHistory);
bind('fix-result',async()=>{if(!currentRun||recorded)throw Error(jtCopy('Open a completed test in this application first.'));await api('/history/fix',{run_id:currentRun,...recordPerson()});clearRecordNote();await refresh();notify(jtCopy('Result finalized with its responsible person, note, timestamp and original evidence.'));});
bind('download',async()=>{if(!currentRun||recorded)throw Error(jtCopy('Open a saved test in this application to download its full result.'));const value=await api('/exports/'+currentRun,null,'GET');const url=URL.createObjectURL(new Blob([JSON.stringify(value,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download=currentRun+'.json';a.click();URL.revokeObjectURL(url);});
$('recorded').onchange=()=>action(async()=>{const file=$('recorded').files[0];if(!file||file.size>20*1024*1024)throw Error(jtCopy('Choose an exported result file (.json) under 20 MiB.'));const value=JSON.parse(await file.text());if(value.export_version!=='1.0'||!value.run||!value.metrics||!Array.isArray(value.tasks))throw Error(jtCopy('This is not a Judgment Transfer export.'));recorded=true;beforeRun=afterRun=null;currentRun=null;$('mode').textContent='Saved result · '+modeLabel(value.run.mode);showRun(value);notify(jtCopy('Saved result opened for reading. No AI request was made.'));});
if(evaluationLogin){
 evaluationLogin.onsubmit=async event=>{
   event.preventDefault();
   const input=$('admin-token'),submit=$('admin-login'),status=$('evaluation-error');
   if(submit.disabled||admin||!input.value)return;
   const token=input.value;
   input.value='';
   status.textContent='';
   submit.disabled=true;
   try{
     const verified=await requestApi('/session',null,'GET',null,'',token);
     if(!verified.admin)throw serviceError({code:'UNAUTHORIZED'},401,'/session');
     admin=token;
     sessionPermission=token;
     activeSession=verified;
     showSession(verified);
     $('evaluation-gate').hidden=true;
     $('evaluation-workspace').hidden=false;
     $('mode').hidden=false;
     $('workbench').focus();
     notify(jtCopy('Administrator access enabled for this tab. Create or reopen an evaluation workspace.'));
   }catch(error){
     status.textContent=error.message;
     input.focus();
   }finally{submit.disabled=false;}
 };
 bind('open-workspace',async()=>{if(!admin)return;const id=$('open-workspace-id').value.trim();if(!/^ws_[a-f0-9]{32}$/.test(id))throw Error(jtCopy('Enter the saved Workspace ID.'));ws=await api('/workspaces/'+id,null,'GET');recorded=false;renderWorkspace();await loadSavedTests();const latest=[...savedRuns].reverse().find(v=>v.run.split==='dev'&&v.run.domain.version>0&&v.metrics.complete)||savedRuns.at(-1);if(latest)await openSavedTest(latest.run.run_id);else tab('sources');notify(jtCopy('Saved workspace opened. Completed actions are preserved.'));});
 bind('freeze',async()=>{if(!ws||!admin)throw Error(jtCopy('Use administrator access and approve the work and an explanation before locking the evaluation.'));await api('/workspaces/freeze',{workspace_id:ws.workspace_id,...recordPerson()});clearRecordNote();await refresh();notify(jtCopy('Cases, expected answers and approved guidance are locked for comparison. Use the saved workspace ID in the administrator’s step 07.'));});
}
(async()=>{
 try{
   if(evaluationLogin){renderTeaching();return;}
   restoreIntakeDraft(null);
   const inTab=sessionStorage.getItem('jt-workspace'),workspaceId=inTab||window.JTReviewJobs.remembered();
   savedWork=workspaceId?{workspaceId,runId:inTab?sessionStorage.getItem('jt-run'):null}:null;
   $('saved-work').hidden=!savedWork;
   renderTeaching();
   await sessionInfo();
   const sample=location.search&&new URLSearchParams(location.search).get('start');
   if(sample)await action(()=>openSampleWorkspace(sample));
   else {
    const linked=new URL(location.href).searchParams.get('review_workspace');
    if(window.JTReviewJobs.validWorkspace(linked)&&!ws)await action(async()=>{
     ws=await api('/workspaces/'+linked,null,'GET');renderWorkspace();await loadSavedTests();tab('sources');
     notify(readCopy('Saved workspace opened.','保存した作業を開きました。'));
    });
   }
 }catch(e){notifyError(e);}
})();

document.addEventListener?.('jt-language-change', () => {
  const filter = $('comparison').querySelector('[data-result-filter][aria-pressed="true"]')?.dataset.resultFilter;
  const restoreQuestion = JTLanguageContext.rememberQuestion($('comparison').querySelector('.jt-compare-question'));
  const sections = ['source-list','requirements-review','workflow','observations','case-editor','dev-cases','question','rules','handover-reference','results-table'];
  const restoreDetails = sections.map(id => JTLanguageContext.details($(id), id==='results-table' ? JTLanguageContext.resultKey : undefined));
  const drafts = [...document.querySelectorAll('input[id],textarea[id],select[id]')]
    .filter(el => el.type !== 'file' && el.type !== 'password')
    .map(el => [el.id, el.value, el.checked]);
  if (ws) renderWorkspace(true);
  else renderTeaching();
  if (visibleRunSnapshot) {
    showRun(visibleRunSnapshot);
    restoreQuestion($('comparison').querySelector('.jt-compare-question'));
    if(filter) [...$('comparison').querySelectorAll('[data-result-filter]')].find(b=>b.dataset.resultFilter===filter)?.click();
  }
  restoreDetails.forEach(restore=>restore());
  window.JTFreshChecks?.relabel();
  for (const [id, value, checked] of drafts) {
    const el = $(id);
    if (!el) continue;
    if (el.tagName !== 'SELECT' || [...el.options].some(o => o.value === value)) el.value = value;
    if (el.type === 'checkbox' || el.type === 'radio') el.checked = checked;
  }
  if (operation?.message) {
    operation.message = window.JTLocale.notice(operation.message);
    paintNotice();
  }
  if (displayedPackageVersion) $('version').textContent = jtCopy('Version ') + displayedPackageVersion;
  if(evaluationLogin && !admin)$('evaluation-error').textContent=window.JTLocale.notice($('evaluation-error').textContent);
  if (!ws && !recorded && (!evaluationLogin || admin)) sessionInfo().catch(notifyError);
});
