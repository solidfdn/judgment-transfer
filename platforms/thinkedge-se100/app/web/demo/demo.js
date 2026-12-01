'use strict';
const demoLanguage=()=>window.JTLanguage?.current||'en';
window.JTLocale={get language(){return demoLanguage();}};
let evidence=window.JT_DEMO_EVIDENCE;const $=id=>document.getElementById(id);
const esc=value=>String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const money=value=>new Intl.NumberFormat('en-US',{style:'currency',currency:evidence.currency||'JPY'}).format(value);
const names={ready_for_approval:'Precheck complete',hold_case:'Needs a person',ready_for_business_approval:'Precheck complete',hold:'Needs a person',return_for_correction:'Return for correction'};
const steps=['Find the missing rule','Verify the change','Apply the clarified conditions'];let step=1,caseIndex=1;
const detail=(title,body,key)=>`<details${key?' data-evidence-key="'+esc(key)+'"':''}><summary>${esc(title)}</summary>${body}</details>`;
function facts(c){const f=c.facts;const rows=[['Employee',f.claimant_name],['Receipt addressed to',f.receipt_addressed_to],['Named guest',f.guest_name??'Not stated'],['Claimed amount',money(f.claimed_amount)],['Employee-paid amount',f.receipt_employee_paid_amount===null?'Not stated':money(f.receipt_employee_paid_amount)],['Employee payment status',f.receipt_payment_status??'Not stated'],['Approved stay',f.approved_start_date+' → '+f.approved_end_date],['Actual stay',f.actual_start_date+' → '+f.actual_end_date]];return '<dl class="facts">'+rows.map(([k,v])=>`<div><dt>${esc(k)}</dt><dd>${esc(v)}</dd></div>`).join('')+'</dl>';}
function record(c){return detail('Recorded reasoning and trace',`<p>${esc(c.explanation)}</p><pre>${esc(JSON.stringify({case_id:c.id,run_id:c.run_id,trace_id:c.trace_id,decision_origin:c.decision_origin||'MODEL',action:c.after},null,2))}</pre>`);}
function scenarioCopy(){return evidence.scenario_id==='PERSONAL_RECEIPT_139'?{
 heading:'When is an employee-addressed receipt acceptable?',
 original:'Company-addressed receipts follow the recorded policy.',
 gapTitle:'A receipt addressed to the employee',
 gap:'Sam claims $348. His receipt records his own paid amount, but it is addressed to him. The instructions do not say when this receipt can be accepted.',
 note:'The missing condition is receipt acceptance. The payment and stay-date checks already exist.',
 owner:'The owner defines when an employee-addressed receipt is acceptable. The existing payment checks can then apply.',
 checklist:'Accept an employee-addressed receipt only when its addressee and guest match the claimant, both stay dates match the approval, and the employee-paid amount is explicitly stated and marked PAID.'
}:{heading:'Who paid the hotel bill?',original:'Check names and approved stay dates.',gapTitle:'A receipt addressed to the company',gap:'The hotel records both a company payment and an employee payment. The instructions do not say when this receipt is acceptable.',note:'A paid total is not enough to identify the amount the employee paid.',owner:'The owner allows a company-addressed receipt when the employee’s own payment is explicitly identified and paid.',checklist:'For a company-addressed receipt, identify the employee-paid amount and confirm PAID.'};}
// Use the recorded text and case identifiers for the expense walkthrough.
function receiptLink(c, label, page) {
 const file = window.JT_RECEIPT_FILES?.[c?.id];
 if (!file || !/^USD-[0-9]+\.pdf$/.test(file)) return '';
 return `<a class="receipt-file" href="/assets/samples/receipts/${encodeURIComponent(file)}${page ? '#page='+page : ''}" target="_blank" rel="noopener">${esc(label)} · ${esc(file)} ↗</a>`;
}

function citedInstruction(lineNumber) {
 const line = evidence.source?.split(/\r?\n/)[lineNumber - 1];
 if (!line) return '';
 return `<figure class="jt-citation"><figcaption>Expense policy used in the first test · line ${lineNumber}</figcaption><blockquote>${esc(line)}</blockquote></figure>`;
}

function ownerExplanation() {
 const [acceptance] = evidence.human_text.split(/\r?\n/);
 return `<figure class="jt-citation owner-explanation">
   <figcaption>Task owner’s explanation</figcaption><blockquote>${esc(acceptance)}</blockquote>
  </figure>
  <p class="approval-author">Guidance v${esc(evidence.approval_version)} approved by ${esc(evidence.reviewer_name)}</p>
  ${detail('Read the full explanation', '<p class="source-lines">'+esc(evidence.human_text)+'</p>','guidance')}`;
}

// The rule summaries refer to this archived draft and signed version only.
const signedExpenseComparison = {
 questionTrace: 'trace_f9f3c07719a34994b3e288b1b45aceca',
 draftTrace: 'trace_52eacc5eecd444069f584491418499c9',
 approvalRecord: 'record_8b433f905ca1d8c5d1168acfe18ddbb8',
 version: 1,
 rules: [
  {
   id: 'expense_employee_amount_mismatch',
   title: ['Return the claim for correction', '申請者に金額の修正を依頼'],
   condition: [
    'The addressee and hotel guest both match the claimant. The employee payment is marked PAID, and the amount claimed differs from the amount the employee paid.',
    '領収書の宛名と宿泊者名がともに申請者と一致し、本人の支払いは支払済み。申請額が本人支払額と異なる。'
   ]
  },
  {
   id: 'expense_employee_complete',
   title: ['Send the claim to the manager', '書類確認を終えて上長に回す'],
   condition: [
    'The addressee and hotel guest both match the claimant. Both stay dates match the approved dates. The employee payment is marked PAID and matches the claim.',
    '領収書の宛名と宿泊者名がともに申請者と一致し、宿泊の開始日と終了日も承認どおり。本人の支払いは支払済みで、申請額と本人支払額が一致する。'
   ]
  }
 ]
};

function originalDraftMarkup(e,language) {
 const record = signedExpenseComparison;
 const local = (en,jp) => language === 'ja' ? jp : en;
 const rawDraft = e.guidance_draft;
 const statements = rawDraft?.trace_id === record.draftTrace ? rawDraft.statements : null;
 return Array.isArray(statements) && statements.length &&
  statements.every(value=>typeof value === 'string' && value.trim())
  ? detail(local('Read Gemini’s original wording in English','Geminiの条件案を英語原文で読む'),
    '<ul lang="en" class="original-draft">'+statements.map(value=>'<li>'+esc(value)+'</li>').join('')+'</ul>','original-draft')
  : '';
}

function signedDraftComparison(e, language) {
 const record = signedExpenseComparison;
 if (e.question_trace_id !== record.questionTrace || e.guidance_trace_id !== record.draftTrace ||
     e.approval_version !== record.version) return '';
 const ja = language === 'ja';
 const local = (en, jp) => ja ? jp : en;
 const rules = record.rules.map(rule =>
  '<li><h4>'+esc(local(...rule.title))+'</h4><p>'+esc(local(...rule.condition))+'</p></li>'
 ).join('');
 const original = originalDraftMarkup(e,language);
 const identifiers = [
  [local('Question trace','質問の実行ID'), record.questionTrace],
  [local('Draft trace','条件案の実行ID'), record.draftTrace],
  [local('Rules in both versions','原案と承認版のルールID'), record.rules.map(rule=>rule.id).join('\n')],
  [local('Signed approval','承認記録ID'), record.approvalRecord]
 ].map(([label,value])=>'<dt>'+label+'</dt><dd><code>'+esc(value)+'</code></dd>').join('');
 return '<details class="recorded-draft" data-evidence-key="rule-comparison"><summary>'+
  local('Compare Gemini’s two proposed rules with the approved version','Geminiの条件案2件と、責任者が承認した版を見比べる')+
  '</summary><div class="recorded-review"><section><h3>'+local('Gemini’s draft','Geminiが提案した条件')+
  '</h3><ul class="draft-rules">'+rules+'</ul></section><section class="signed-version"><h3>'+
  local('Approved guidance · Version 1','責任者が承認した第1版')+'</h3><p class="decision-signature">'+
  esc(e.reviewer_name)+'</p><p>'+local('16 October 2026 · 15:20 JST','2026年10月16日 15:20（日本時間）')+
  '</p><p>'+local('Both conditions and both actions were approved as proposed. The manager still decides whether to approve the expense.',
  '2件とも、条件式と対応は原案どおり承認されました。経費を最終承認するのは上長です。')+
  '</p></section></div><div class="draft-original-slot">'+original+'</div>'+
  detail(local('View the original record identifiers','原案と承認版の記録番号を確認する'),'<dl class="record-keys">'+identifiers+'</dl>','rule-ids')+
  '</details>';
}

function showRecordedQuestion() {
 const language = demoLanguage();
 const ja = language === 'ja';
 const local = (en, jp) => ja ? jp : en;
 const original = (value, tag) => JTEvidenceText.html(value, {language, tag, originalLanguage:'en'});
 const sam = evidence.cases.find(c => c.split === 'dev' && c.before === 'hold_case' && c.after === 'ready_for_approval');
 const amount = sam ? money(sam.facts.claimed_amount) : '';
 const ownerQuote = evidence.human_text.split(/\r?\n/)[0];
 const policyLine = evidence.source.split(/\r?\n/)[9];
 const receipt = sam ? receiptLink(sam,local('Open the hotel receipt','ホテルの領収書を開く'),2) : '';
 return '<div class="stage-heading teaching-heading"><h2>'+
  local('Can Sam’s hotel receipt go to a manager?', 'Samの領収書を、上長に回せますか。')+'</h2><p>'+
  esc(local('Sam claimed '+amount+'. The hotel made the receipt out to him. The usual procedure covers receipts made out to his company.',
  'Samの申請額は'+amount+'。ホテルの領収書は本人宛てですが、元の手順が想定していたのは会社宛ての領収書でした。'))+
  '</p></div><div class="teaching-materials">'+receipt+
  '<a class="policy-workspace" href="/?start=expense&amp;lang='+language+'#workbench" target="_blank" rel="noopener">'+
  local('Register the original policy in a new workspace','同じ手順書を別の作業画面に登録する')+' ↗</a></div>'+
  '<div class="columns teaching-proof recorded-teaching"><article class="card"><h3>'+
  local('What Gemini found in the policy','Geminiは手順書のどこに着目したか')+'</h3>'+
  '<figure class="jt-citation"><figcaption>'+local('Original expense policy · Line 10','元の経費手順・10行目')+
  '</figcaption>'+original(policyLine,'blockquote')+'</figure><h4>'+
  local('Gemini’s question to the task owner','Geminiが担当者に尋ねたこと')+'</h4>'+original(evidence.question,'p')+
  detail(local('Read the full policy','経費手順の全文を読む'),original(evidence.source,'pre')+
  '<a href="/assets/samples/expense_policy.txt" target="_blank" rel="noopener">'+local('Open the original text file','元のテキストファイルを開く')+' ↗</a>','source')+
  '</article><article class="card"><h3>'+local('What the task owner explained','担当者は何を確かめていたか')+
  '</h3><figure class="jt-citation owner-explanation"><figcaption>'+local('From the task owner’s answer','担当者の回答より')+
  '</figcaption>'+original(ownerQuote,'blockquote')+'</figure><p>'+
  local('The claim is compared with the amount paid by the employee. Missing evidence goes back to the employee. A changed stay goes to the manager.',
  '申請額と照合するのは、本人が実際に支払った金額です。支払いを確認できる資料は申請者に求め、宿泊日程の変更は上長に確認します。')+'</p>'+
  detail(local('Read the full answer','担当者の回答全文を読む'),original(evidence.human_text,'pre'),'guidance')+'</article></div>'+
  signedDraftComparison(evidence,language)+'<p class="teaching-provenance">'+
  local('This example replays a saved Gemini 3.5 Flash question and draft. After a person approved the rules, code applied them to the claims.',
  'ここではGemini 3.5 Flashが実際に生成した質問と条件案を、保存記録から表示しています。責任者が承認した条件は、コードで各申請に適用しました。')+'</p>';
}

function holdoutCard(c) {
 const f = c.facts;
 const guidance = JTExpenseComparison.handoff(c);
 const completed = ['ready_for_approval','ready_for_business_approval'].includes(c.after);
 const amountsKnown = Number.isFinite(f.claimed_amount) && Number.isFinite(f.receipt_employee_paid_amount);
 const comparison = amountsKnown ? `<dl class="holdout-amounts">
    <div><dt>Claimed</dt><dd>${esc(money(f.claimed_amount))}</dd></div>
    <div><dt>Employee paid</dt><dd>${esc(money(f.receipt_employee_paid_amount))}</dd></div>
    ${guidance.line === 8 ? `<div><dt>Difference</dt><dd>${esc(money(Math.abs(f.claimed_amount - f.receipt_employee_paid_amount)))}</dd></div>` : ''}
   </dl>` : '';
 const result = completed ? 'Document check complete · Awaiting manager approval' : (names[c.after] || c.after);
 const reason = JTExpenseComparison.holdoutReason(c) || c.note;
 const next = guidance.next;
 const relevantPolicy = guidance.line ? citedInstruction(guidance.line) : '';
 return `<article class="card holdout-record"><h3>${esc(f.claimant_name)}</h3>
  <dl class="holdout-decision"><dt>Result</dt><dd><strong>${esc(result)}</strong></dd>
   <dt>Reason</dt><dd>${esc(reason)}</dd><dt>Next action</dt><dd>${esc(next)}</dd></dl>
  ${comparison}${receiptLink(c, 'Open claim and hotel receipt')}
  ${detail('Check the underlying facts',facts(c))}
  ${detail('See the policy and approved guidance', relevantPolicy+ownerExplanation())}
  ${record(c)}</article>`;
}

let jamieChoice = null;

function jamiePracticeCase() {
 // The USD 160 prepayment is transcribed from page 2 of this specific claim.
 return evidence.cases.find(c => c.id === 'expense_review_usd139_holdout_02' &&
  c.trace_id === 'trace_f8413cb8551340dfb384af3bc6b60604' && c.after === 'return_for_correction' &&
  c.facts.claimed_amount === 424 && c.facts.receipt_employee_paid_amount === 264 &&
  c.facts.receipt_payment_status === 'PAID');
}

function jamiePractice(c) {
 const en = demoLanguage() === 'en';
 const t = (english,japanese) => en ? english : japanese;
 const routes = {
  manager:t('Send to the manager for approval','上長に経費の承認を依頼する'),
  correct:t('Ask Jamie to correct the claim','Jamieに申請額の修正を依頼する'),
  evidence:t('Ask Jamie for missing payment evidence','Jamieに支払いを示す追加資料を求める')
 };
 const facts = [
  [t('Claimed','申請額'),money(c.facts.claimed_amount)],
  [t('Employee paid · PAID','本人支払額・支払済み'),money(c.facts.receipt_employee_paid_amount)],
  [t('Company prepayment','会社の前払額'),money(160)]
 ];
 const receipt = receiptLink(c,t('Inspect the hotel payment statement · Page 2','ホテルの支払明細を開く・2ページ目'),2);
 const options = Object.entries(routes).map(([id,label])=>
  '<button type="button" class="secondary" data-jamie-route="'+id+'">'+esc(label)+'</button>').join('');
 let answer;
 if (jamieChoice) {
  const handoff=JTExpenseComparison.handoff(c);
  const policy=evidence.source.split(/\r?\n/)[handoff.line-1];
  answer='<section id="jamie-reveal" tabindex="-1" aria-labelledby="jamie-recorded-result"><p>'+
   t('Your choice','あなたが選んだ対応')+' · '+esc(routes[jamieChoice])+'</p><h3 id="jamie-recorded-result">'+
   t('Recorded action · Return to Jamie for correction','承認済み条件での結果・Jamieに修正を依頼')+
   '</h3><p>'+esc(JTExpenseComparison.holdoutReason(c))+'</p><p>'+esc(handoff.next)+'</p>'+
   '<figure class="jt-citation"><figcaption>'+t('Original expense policy · Line ','元の経費手順・')+handoff.line+
   (en?'':'行目')+'</figcaption>'+JTEvidenceText.html(policy,{language:demoLanguage(),tag:'blockquote',originalLanguage:'en'})+
   '</figure></section>';
 } else {
  answer='<fieldset class="jamie-options"><legend>'+t('Where would you send the claim?','次に誰へ、何を依頼しますか。')+
   '</legend>'+options+'</fieldset>';
 }
 return '<article class="card jamie-practice" aria-labelledby="jamie-heading"><h2 id="jamie-heading" tabindex="-1">'+
  t('You are reviewing Jamie’s claim','Jamieの申請を確認してください')+'</h2>'+
  '<dl class="holdout-amounts">'+facts.map(([k,v])=>'<div><dt>'+k+'</dt><dd>'+esc(v)+'</dd></div>').join('')+'</dl>'+
  receipt+answer+'<button type="button" id="jamie-finish" class="secondary">'+
  t('View both recorded cases','2件の実行結果を見る')+'</button></article>';
}

function showRecordedHoldouts() {
 const holdouts = evidence.cases.filter(c => c.split === 'holdout');
 return `<div class="stage-heading"><h2>Apply the clarified conditions to two other claims</h2>
  <p>The same conditions defined using Sam’s claim were then applied to Casey’s and Jamie’s claims.</p></div>
  <div class="columns teaching-proof">${holdouts.map(holdoutCard).join('')}</div>`;
}

function render(){
 const copy=scenarioCopy();
 const ja=demoLanguage()==='ja';
 $('steps').innerHTML=(ja?JTDemoJa.stepNames:steps).map((title,i)=>`<button data-step="${i+1}" aria-current="${step===i+1?'step':'false'}"><b>${i+1}</b>${esc(title)}</button>`).join('');
 let html='';
 if(step===1 && evidence.scenario_id==='PERSONAL_RECEIPT_139')html=showRecordedQuestion();
 else if(step===1)html=`<div class="stage-heading"><h2>${esc(copy.heading)}</h2><p>The workflow checks reimbursement documents before a manager approves the expense.</p></div><div class="columns"><article class="card"><span class="label">EXPENSE POLICY BEFORE THE OWNER’S EXPLANATION</span><ul class="paper-lines"><li>${esc(copy.original)}</li><li>Match the claim to the employee’s paid amount.</li><li>Hold missing evidence and changed stays.</li></ul>${detail('Read the expense policy used in the first test','<pre>'+esc(evidence.source)+'</pre>')}</article><article class="card tinted"><span class="label">THE GAP AI FOUND</span><h3>${esc(copy.gapTitle)}</h3><p>${esc(copy.gap)}</p>${detail('The question the policy left unanswered','<p>'+esc(evidence.question)+'</p><p class="note">Source: '+esc(evidence.source_id||'expense_policy_124')+' · line 10</p>')}</article></div><p class="note">${esc(copy.note)}</p>`;
 if(step===2 && evidence.scenario_id==='PERSONAL_RECEIPT_139')html='<div id="recorded-expense-cases"></div>';
 else if(step===2){const c=evidence.cases[caseIndex];html=`<div class="stage-heading"><h2>One explanation changes what can proceed.</h2><p>${esc(copy.owner)}</p></div><div class="case-tabs" role="group" aria-label="Development cases">${evidence.cases.slice(0,4).map((x,i)=>`<button data-case="${i}" aria-pressed="${caseIndex===i}">${esc(x.title)}<small>${esc(x.facts.claimant_name)}</small></button>`).join('')}</div><div class="columns results-first"><article class="card"><div class="comparison"><div><small>Before the explanation</small><b>${esc(names[c.before])}</b></div><div><small>After approved guidance</small><b>${esc(names[c.after])}</b></div></div><p class="result-explanation">${esc(c.note)}</p>${record(c)}${detail('What the task owner explained','<blockquote class="quote">'+esc(evidence.human_text).replaceAll('\n','<br>')+'</blockquote><p class="note">Approved by '+esc(evidence.reviewer_name)+' · guidance version 1</p>')}</article><article class="card"><span class="label">THE SAME CASE, FROM THE SAME STARTING STATE</span>${facts(c)}</article></div><p class="note">“Precheck complete” means ready for a person’s business approval. It does not approve or pay the expense.</p>`;}
 if(step===3){html=evidence.scenario_id==='PERSONAL_RECEIPT_139' ? showRecordedHoldouts() : `<div class="stage-heading"><h2>The guidance also worked on two new cases.</h2><p>Neither case was used to generate or repair the guidance. The cases and scoring targets were locked before execution.</p></div><div class="columns">${evidence.cases.slice(4).map(c=>`<article class="card"><span class="label">${esc(c.facts.claimant_name)} · NEW CASE</span><h3>${esc(names[c.after])}</h3><p>${esc(c.note)}</p>${detail('Read the evidence',facts(c))}${record(c)}</article>`).join('')}</div>`;
 html+=`<div class="handover-box"><h3>Now the handover can say what to check.</h3><p>Identify the employee-paid amount. Confirm that payment is paid. Hold missing evidence. Ask a manager about changed stays.</p><div class="action-row"><button id="checklist" class="secondary">Save the handover checklist</button><a class="action-link" href="/">Try your own workflow ↗</a></div><p id="download-status" class="note" role="status"></p></div><p class="note">Six cases support this example. They do not establish reliability across every expense or workflow.</p>`;}
 if(ja && evidence.scenario_id==='PERSONAL_RECEIPT_139'){
  if(step===3)html=JTDemoJa.holdouts(evidence);
 }
 const practice = step === 2 || step === 3 ? jamiePracticeCase() : null;
 const invitation = ja ? 'Jamieの申請を自分で判断する' : 'Decide what to do with Jamie’s claim';
 const direct = $('try-jamie-next');
 direct.hidden = !(step === 2 && practice);
 direct.textContent = invitation;
 if(step === 3 && practice) {
  html = jamieChoice === null ? '<button type="button" id="try-jamie" class="practice-invite">'+invitation+'</button>'+html : jamiePractice(practice);
 }
 // Keep the comparison controller, selected claim, filter and evidence mounted between languages.
 const sameComparison = step===2 && evidence.scenario_id==='PERSONAL_RECEIPT_139' && $('recorded-expense-cases');
 if(!sameComparison) $('stage').innerHTML=html;
 if($('try-jamie')) $('try-jamie').onclick=()=>{jamieChoice='';render();$('jamie-heading').focus();};
 direct.onclick=()=>{goToStep(3,true);$('jamie-heading')?.focus();};
 document.querySelectorAll('[data-jamie-route]').forEach(button=>button.onclick=()=>{
  jamieChoice=button.dataset.jamieRoute;
  render();
  $('jamie-reveal').focus();
 });
 if($('jamie-finish')) $('jamie-finish').onclick=()=>{jamieChoice=null;render();$('try-jamie').focus();};
 if($('recorded-expense-cases'))JTExpenseComparison.render($('recorded-expense-cases'),evidence);$('previous').disabled=step===1;$('next').textContent=step===3?(ja?'最初に戻る':'Start again'):(ja?'次へ':'Next');
 if(evidence.scenario_id==='PERSONAL_RECEIPT_139' && step<3) $('next').textContent=step===1?(ja?'同じ4件の変化を見る':'Compare the four claims'):(ja?'別の2件で確かめる':'Check two other claims');
 $('progress').textContent=step+' / 3';
 document.querySelectorAll('[data-step]').forEach(b=>b.onclick=()=>goToStep(Number(b.dataset.step)));
 document.querySelectorAll('[data-case]').forEach(b=>b.onclick=()=>{caseIndex=Number(b.dataset.case);render();});
 if($('checklist'))$('checklist').onclick=()=>{const text=ja?JTDemoJa.checklist:['Judgment Transfer — Expense handover checklist','','Check claimant and guest names.','Match both stay dates to the approval.',copy.checklist,'Compare the claim to the employee payment; do not subtract company payments or infer missing allocations.','Return a known amount mismatch for correction.','Hold missing evidence; a manager decides changed stays.','','Based on the approved task-owner explanation, version 1.','This is a document precheck, not expense approval or payment.'].join('\n');const url=URL.createObjectURL(new Blob([text],{type:'text/plain;charset=utf-8'})),a=document.createElement('a');a.href=url;a.download='Judgment_Transfer_Expense_Handover_Checklist.txt';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);$('download-status').textContent=ja?'チェックリストを保存しました。':'Checklist saved.';};
}
function goToStep(target, participate=false) {
 if(target===step)return;
 jamieChoice=participate ? '' : null;
 step=target;
 location.hash=step;
 render();
 $('stage').focus({preventScroll:true});
 $('steps').scrollIntoView({block:'start'});
}
$('previous').onclick=()=>goToStep(Math.max(1,step-1));
$('next').onclick=()=>goToStep(step===3?1:step+1);
function ready(){
JTDemoJa.language(demoLanguage());
if(evidence.recorded_at)$('demo-context').textContent='Fictional expense-document check · '+new Date(evidence.recorded_at).toLocaleDateString('en-US',{day:'numeric',month:'short',year:'numeric'});
if(evidence.execution_protocol)document.querySelector('.recording').textContent=JTExpenseComparison.hasBookingReplay(evidence)?'Saved results and reference rule recheck':'Recorded approved-workflow results';
$('scope').textContent=evidence.scope+' Reading this page makes no model request and creates no approval.';$('protocol').textContent=evidence.protocol_note;$('record-note').textContent='Recorded by '+evidence.reviewer_name+' · '+evidence.model_calls+' model attempts during case execution · additional recorded cost USD '+evidence.incremental_cost_usd.toFixed(3)+'.';$('record-ids').textContent=JSON.stringify({scenario_id:evidence.scenario_id,question_trace_id:evidence.question_trace_id,guidance_trace_id:evidence.guidance_trace_id,baseline_run_id:evidence.baseline_run_id,after_run_id:evidence.after_run_id,holdout_run_id:evidence.holdout_run_id,baseline_code_hash:evidence.baseline_code_hash,after_code_hash:evidence.after_code_hash},null,2);
if(JTExpenseComparison.hasBookingReplay(evidence)) $('protocol').textContent='The saved runs document the approved workflow. The version of Jordan’s claim shown here was rechecked separately with both versions of the reference rules and the replacement attachment.';
if(demoLanguage()==='ja')JTDemoJa.study(evidence);
if(evidence.archive_origin==='GOOGLE_CLOUD') {
  const fromCloud = demoLanguage()==='ja' ? 'Google Cloud版で実行し保存した記録' : 'Saved Google Cloud run';
  $('demo-context').textContent = fromCloud + ' · ' + $('demo-context').textContent;
}
step=Math.min(3,Math.max(1,Number(location.hash.slice(1))||1));render();

}
document.querySelectorAll('[data-demo-lang]').forEach(button=>button.addEventListener('click',()=>{if(button.dataset.demoLang===demoLanguage())return;
 const detailKey = (item,index) => {
   if(step!==1 || evidence.scenario_id!=='PERSONAL_RECEIPT_139')return index;
   return item.dataset.evidenceKey || 'original-'+index;
 };
 const restore=JTLanguageContext.details($('stage'),detailKey);
 window.JTLanguage.select(button.dataset.demoLang);ready();
 // The comparison renderer already restores its evidence by key.
 if(step!==2)restore();}));
// The embedded exhibit already includes the replacement hotel booking record.
ready();
fetch('/api/v1/demo/expense',{cache:'no-store'}).then(async response=>{
 if(!response.ok)return;
 const value=await response.json();
 if(value.scenario_id !== 'PERSONAL_RECEIPT_139' || value.currency !== 'USD' || value.kind !== 'RECORDED_LIVE_EXECUTION')return;
 const sameRun=['source_hash','human_hash','question_trace_id','guidance_trace_id','baseline_run_id','after_run_id','holdout_run_id']
  .every(key=>value[key]===evidence[key]);
 if(!sameRun) {
  // A newly published run has its own approvals and references.
  evidence=value;jamieChoice=null;ready();return;
 }
 // Retain the mounted comparison, focused controls and any unfinished question.
 Object.assign(evidence,value);
 const slot=document.querySelector('.draft-original-slot');
 if(slot && !slot.hasChildNodes())slot.innerHTML=originalDraftMarkup(evidence,demoLanguage());
}).catch(()=>{});

window.addEventListener('hashchange',()=>{const target=Math.min(3,Math.max(1,Number(location.hash.slice(1))||1));if(target!==step){jamieChoice=null;step=target;render();}});
