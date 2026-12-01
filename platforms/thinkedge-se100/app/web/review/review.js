'use strict';
const $ = id => document.getElementById(id);
const ui = JTUiCopy, ja = () => JTLocale.language === 'ja';
const l = (en,jp) => ja() ? jp : en;
const translate = original => window.JTReviewEvidenceJa?.translate(original);
const esc = s => String(s ?? '').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const arms = ['A_SOURCE_ONLY','B_TEXT_ADDED','C_JT_RULES'];
const labels = () => [l('Initial instructions only','当初の手順のみ'),l('Owner’s explanation added','手順と担当者の説明文'),l('Approved conditions','承認済みの判断条件')];
const staticText = [...document.querySelectorAll('[data-ja]')].map(el=>[el,el.textContent]);
const pct = v => (100*v).toFixed(1)+'%';
const hashPanel = location.hash.slice(1);
let current=null,summary=null,loadSequence=0,loadError=false;
let panel=['sources','teach','results'].includes(hashPanel) ? hashPanel : 'sources';

function details(key,title,body) {
  return `<details data-detail="${esc(key)}"><summary>${esc(title)}</summary>${body}</details>`;
}
function evidence(original) {
  return JTEvidenceText.html(original,{language:ja()?'ja':'en',tag:'div',className:'source',originalLanguage:'en'});
}
function loc(ref) {
  const location=String(ref.locator || '');
  if (!ja()) return location;
  return location.replace(/^line:(\d+)(?:-(\d+))?$/,(_,a,b)=>b?a+'〜'+b+'行目':a+'行目')
    .replace(/^human:(\d+)$/,(_,n)=>'担当者の説明 '+n).replace(/^page:(\d+)$/,(_,n)=>n+'ページ');
}
function refs(items) {
  return items.map(ref=>`<div>${evidence(ref.quote)}<p class="hash">${esc(loc(ref))} · ${esc(ref.source_id)} · ${esc(ref.version_hash)}</p></div>`).join('');
}
function stateText(state,domain) {
  return Object.entries(state||{}).map(([id,value])=>ui.field(domain,id).label+l(': ','：')+ui.state(domain,id,value)).join(' · ') || l('No saved state','状態の記録なし');
}
function resultText(task,domain) {
  if (task.status==='FAILED') return l('Could not complete','判定未完了');
  if (task.status!=='COMPLETED') return l('No completed result','完了した判定なし');
  return task.decision?.outcome==='HOLD' ? l('Waiting for clarification','追加確認まで保留') : ui.action(domain,task.decision?.action_id);
}
function show(name) {
  panel=name;
  for(const id of ['sources','teach','results']) $(id).hidden=id!==name;
  document.querySelectorAll('[data-panel]').forEach(b=>b.setAttribute('aria-selected',String(b.dataset.panel===name)));
  if(location.hash!=='#'+name)history.replaceState(history.state,'','#'+name);
}
window.addEventListener('hashchange',()=>{
  const destination=location.hash.slice(1);
  if(['sources','teach','results'].includes(destination))show(destination);
});
document.addEventListener('click',event=>{
  const b=event.target.closest('button[data-panel],button[data-next]');
  if(!b)return;
  show(b.dataset.panel||b.dataset.next);
  if(b.dataset.next)window.scrollTo({top:0,behavior:'smooth'});
});

function renderSources() {
  const original=current.runs[0],d=current.runs[2].run.domain,source=original.source_metadata.find(s=>!s.human);
  $('sources').innerHTML=`<div class="grid"><article class="card"><h2>${l('Procedure used in the first test','初回の検証で使った手順')}</h2>${evidence(current.sop)}
    ${details('file',l('Procedure file and version','手順ファイルと版を確認する'),`<p>${esc(source.name)} · ${esc(source.lines)}${l(' lines','行')}</p><p class="hash">SHA-256 ${esc(source.version_hash)}</p>`)}</article>
    <article class="card"><span class="tag">${l('THE JOB BEING TESTED','検証した業務')}</span><h2>${esc(ui.title(d))}</h2><p>${esc(ui.goal(d))}</p>
    <h3>${l('Possible results for a practice case','この業務で選べる対応')}</h3>${d.actions.map(a=>'<p><strong>'+esc(ui.action(d,a.action_id))+'</strong></p>').join('')}
    <p class="note">${l('Each saved action updated the state of a practice case.','対応によって更新されたのは、検証に使った架空の案件の状態です。')}</p>
    <button data-next="teach">${l('Read the task owner’s explanation','担当者が何を補ったか読む')}</button></article></div>`;
}
function rule(r) {
  const d=current.runs[2].run.domain;
  const conditions=[[l('All of these must be true','すべて満たす条件'),r.when.all],[l('At least one of these must also be true','さらに一つ以上を満たす条件'),r.when.any]];
  return `<article class="rule"><div class="row spread"><h3>${esc(ui.action(d,r.action_id))}</h3><span class="tag approved">${l('APPROVED IN THIS RECORD','この検証で承認済み')}</span></div>
    ${conditions.filter(([,cs])=>cs.length).map(([label,cs])=>'<strong>'+label+'</strong><ul>'+cs.map(c=>'<li>'+esc(ui.condition(d,c))+'</li>').join('')+'</ul>').join('')}
    ${details('rule-'+r.rule_id,l('Approved rule, cited passages and approval record','承認済みの条件・引用箇所・承認記録'),evidence(r.statement)+refs(r.source_refs)+
      `<p class="hash">${l('Rule','条件ID')} ${esc(r.rule_id)} · ${l('approval','承認記録')} ${esc(r.approved_by)}</p>`)}</article>`;
}
async function approvedExplanation(run) {
  const source=run.source_metadata.find(s=>s.human);
  if(!source)throw Error('approval');
  const matches=new Set();
  for(const trace of [...run.traces,...(run.shared_preparation_traces||[])]) {
    const text=trace.payload?.human_text;
    if(typeof text!=='string'||!text)continue;
    const bytes=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(text));
    const hash=Array.from(new Uint8Array(bytes),b=>b.toString(16).padStart(2,'0')).join('');
    if(hash===source.version_hash)matches.add(text);
  }
  if(matches.size!==1)throw Error('approval');
  return [...matches][0];
}
function renderTeach() {
  const [original,,approved]=current.runs, existing=new Set(original.run.domain.rules.map(r=>r.rule_id));
  const added=approved.run.domain.rules.filter(r=>!existing.has(r.rule_id));
  $('teach').innerHTML=`<div class="card"><div class="row spread"><h2>${l('What the task owner explained','担当者が補った判断の仕方')}</h2>
    <span class="tag approved">${l('PREVIOUSLY APPROVED · VERSION','当時の承認版')} ${esc(approved.run.domain.version)}</span></div>${evidence(current.human_text)}
    <p class="muted">${l('The same explanation was used both as plain text and as approved conditions in this earlier test. Reading it here does not approve it for a new job.','同じ説明を、そのまま文章で渡した場合と、判断条件にして承認した場合を比べています。')}</p></div>
    <div class="card"><h2>${l('The conditions that were approved','説明をもとに承認された条件')}</h2>${added.map(rule).join('')}
    <p class="note">${l('The original conditions were kept. Before a change was saved, the application checked the approved conditions, their source version and the case facts. When a necessary condition was unknown, the case waited for clarification.','当初の条件も引き続き適用されます。JTは、承認された条件、根拠の版、案件の事実を照合してから状態の変更を記録しました。判断に必要な事実を確認できない案件は保留しました。')}</p>
    <button data-next="results">${l('See the saved results','同じ案件の検証結果を見る')}</button></div>`;
}

function study() {
  const m=summary.results, captions=labels();
  const correct=[48,72,69]; // Totals for correct decisions, including holds, in the frozen 216-attempt evaluation.
  return `<div class="card" id="study-results"><h2>${l('All 216 recorded decisions','2業務・全216試行の結果')}</h2>
    <p>${l('The figures below include every attempt in the earlier two-workflow evaluation.','架空の24案件を、3つの条件でそれぞれ3回ずつ検証しました。各条件の72試行には未完了も含みます。')}</p>
    <div class="metrics">${arms.map((a,i)=>`<div class="metric">${captions[i]}<strong>${pct(m[a].correct_completion_rate)}</strong>
      <span>${l('Correct actions completed without a person','人に戻さず、正しい対応を完了した割合')}<br>${m[a].attempts}${l(' recorded decisions','試行')}</span></div>`).join('')}</div>
    <p class="note">${l('Adding the explanation and using approved conditions both reached the same completion rate. This test did not show an accuracy advantage from converting the explanation into conditions. Four incomplete decisions remain in the totals.','説明文を加えた場合と承認済み条件を使った場合は、どちらも48/72件で正しい対応を完了しました。この検証では、条件に書き換えたことによる精度の優位は確認できませんでした。未完了の4試行も集計に含めています。')}</p>
    ${details('scores',l('Complete scores, incomplete decisions and recorded cost','判断の正答・未完了・記録された費用を確認する'),
      `<div class="scroll"><table><thead><tr><th>${l('Information used','使った手順・説明')}</th><th>${l('Correct decisions, including waiting','保留を含む正しい判断')}</th><th>${l('Could not complete','未完了')}</th><th>${l('Recorded model cost','モデル利用料')}</th></tr></thead><tbody>
      ${arms.map((a,i)=>`<tr><td>${captions[i]}</td><td>${correct[i]} / ${m[a].attempts} (${pct(correct[i]/m[a].attempts)})</td><td>${m[a].failures}</td><td>$${m[a].cost_usd.toFixed(4)}</td></tr>`).join('')}</tbody></table></div>
      <p>${l('24 distinct fictional cases × 3 conditions × 3 repeats. Correctly waiting for clarification is a decision, not a completed action. There were no critical wrong actions in this sample. Median model time for the 212 completed decisions: 4.2 seconds. The four incomplete decisions received no model text before the timeout; the shared retry allowance was exhausted. They are failures, not incorrect judgments or successful holds.','正しく保留した場合は「正しい判断」に数えます。自動で対応を完了した件数には含めません。重大な誤対応は0件でした。判定が完了した212試行のモデル応答時間の中央値は4.2秒です。残る4試行は制限時間内に応答がなく、再試行の上限に達した技術的な失敗です。')}</p>
      <p>${l('All 212 completed decisions were served at the provider’s Standard tier after a Priority request. Unknown usage on failed calls retains a conservative cost reservation. The policies were already known during development. These records do not establish production reliability or performance on new jobs.','212試行はすべて優先枠で依頼し、実際には標準枠で処理されました。失敗して利用量を特定できない呼び出しには、余裕をみた費用を計上しています。方針は開発時に既知でした。未知の業務での精度や本番の信頼性は、この検証の測定対象外です。')}</p>
      <a href="/assets/review/summary.json" download>${l('Download the complete evaluation summary','評価の集計データをダウンロード（JSON）')}</a>`)}
    </div>`;
}

function recordedInput(v,task) {
  const trace = v.traces.find(t=>task.trace_ids?.includes(t.trace_id) && t.payload?.case?.case_id===task.case_id);
  return trace?.payload?.case;
}
const jpLabel=value=>window.JTJaResults?.[value] || window.JTJaStatic?.[value] || value;
function explanationFor(v,t,japanese) {
  const d=v.run.domain,recorded=t.decision,action=recorded?.action_id,facts=recordedInput(v,t)?.facts || {};
  const field=id=>jpLabel(ui.field(d,id).label);
  const missing=recorded?.missing_fields || [];
  const nextActions={
    route_approval:['Send the verified invoice to the approval team.','確認済みの請求書を承認担当に回します。'],
    route_high:['Handle the request with priority.','この依頼を優先対応に回します。'],
    route_standard:['Handle the request in the normal order.','この依頼を通常の順番で処理します。'],
    hold_case:['Keep the case on hold and clarify the outstanding facts.','案件を保留し、未確認の事実を確かめます。']
  };
  if (t.status!=='COMPLETED' || !recorded) return {
    reason:japanese?'この試行ではモデルの判定が完了しませんでした。':'This attempt has no completed decision.',
    next:japanese?'この試行から対応先は確定できません。':'No next action was established by this attempt.'
  };
  let next=nextActions[action]?.[japanese?1:0] || ui.action(d,action);
  if(action==='hold_case' && missing.length) next=japanese?'保留を続け、「'+missing.map(field).join('」「')+'」を確認します。':
    'Keep the case on hold and check: '+missing.map(id=>ui.field(d,id).label).join(', ')+'.';
  if (!japanese) return {reason:recorded.explanation || 'No final explanation was recorded.',next};
  const ids=recorded.rule_ids || [];
  const reasons = {
    inv_regular: '取引先と納品を確認済みで、請求書番号の重複はありません。通常の承認条件を満たしました。',
    inv_repeated_staged: '請求書番号は過去と同じですが、有効な分割請求の取り決めがあり、以前とは別の納品であることを確認しました。取引先と今回の納品も確認済みのため、例外の条件を満たしました。',
    sup_wide: '確認済みのサービス中断で、影響は'+facts.affected_users+'人でした。20人以上を優先する条件に該当します。',
    sup_available: '報告内容を確認したところ、サービスは稼働しており、中断はありませんでした。',
    sup_small_high: '影響は'+facts.affected_users+'人と20人未満ですが、期限まで'+facts.hours_to_deadline+'時間の業務が中断し、使える代替手段もありません。少人数でも優先する条件に該当しました。',
    sup_small_standard: '影響は'+facts.affected_users+'人と20人未満です。業務の緊急性、期限までの時間、代替手段の有無を確認し、通常対応の条件に該当しました。'
  };
  let reason=ids.map(id=>reasons[id]).filter(Boolean).join(' ');
  if(!reason && missing.length)reason='必要な事実のうち「'+missing.map(field).join('」「')+'」の記載がなく、先に進む条件を確認できませんでした。';
  if(!reason && action==='hold_case' && d.domain_id==='invoice_routing' && facts.delivery_verified===false) {
    reason='今回の納品を確認できず、承認担当に回すための条件を満たしませんでした。';
    next='請求書は保留にし、今回の納品を裏付ける記録を確認します。';
  }
  return {reason:reason || '記録に対応する日本語の理由を特定できません。保存された判定の原文を確認してください。',next};
}
function renderCase() {
  const id=$('case').value, repeat=Number($('repeat').value);
  const selected=current.runs.map(v=>({v,t:v.tasks.find(t=>t.case_id===id&&t.repeat===repeat)}));
  const {v,t}=selected[2],d=v.run.domain;
  const receipt=v.receipts.find(r=>t.receipt_ids?.includes(r.receipt_id));
  const trace=v.traces.find(x=>t.trace_ids?.includes(x.trace_id)),input=recordedInput(v,t);
  const enSummary=ui.summary(input,'');
  const title=ja()?translate(enSummary) || l('Recorded case','保存された案件'):enSummary || 'Recorded case';
  const {reason,next}=explanationFor(v,t,ja()),captions=labels();
  const actionRecord=receipt ? `<span class="tag approved">${l('SAVED CHANGE','実行記録あり')}</span><p>${l('Before: ','実行前：')}${esc(stateText(receipt.before_state,d))}</p>
    <p>${l('After: ','実行後：')}<strong>${esc(stateText(receipt.after_state,d))}</strong></p><p class="muted">${esc(receipt.committed_at)}</p>` :
    `<span class="tag">${l('NO SAVED CHANGE','実行記録なし')}</span><p>${l('No change is confirmed for this attempt. An incomplete response is not treated as a completed action.','この試行には確定した状態変更がありません。未完了の応答は実行済みに数えていません。')}</p>`;
  const original=t.decision?.explanation;
  $('case-detail').innerHTML=`<p><strong>${esc(title)}</strong></p>
    ${details('facts',l('Facts used for this case','この案件で確認した事実'),(ja()&&enSummary?evidence(enSummary):'')+
      (input ? `<table><tbody>${Object.entries(input.facts || {}).map(([key,val])=>`<tr><td>${esc(ui.field(d,key).label)}</td><td>${esc(ui.value(val))}</td></tr>`).join('')}</tbody></table>` :
        '<p>'+l('No case facts were saved for this attempt.','この試行に案件の事実は保存されていません。')+'</p>'))}
    <div class="metrics">${selected.map(({t,v},i)=>`<article class="metric decision"><span>${captions[i]}</span><div class="result-action"${i===2?' data-case-outcome':''}>${esc(resultText(t,v.run.domain))}</div><p>${esc(stateText(t.state,v.run.domain))}</p></article>`).join('')}</div>
    <div class="grid"><article class="card"><h3>${l('Why this result was recorded','承認済み条件での判断理由')}</h3><p data-case-reason>${esc(reason)}</p>
      <h3>${l('Next action','次の対応')}</h3><p data-case-next>${esc(next)}</p>
      ${details('quote',l('Wording cited from the source','判断に使った引用箇所を読む'),refs(t.decision?.source_refs || []) ||
        '<p>'+l('No source was cited by a completed judgment.','この判定に紐づく引用は記録されていません。')+'</p>')}</article>
     <article class="card"><h3>${l('What changed in the practice case','検証案件の状態がどう変わったか')}</h3>${actionRecord}</article></div>
     ${details('decision',l('Saved decision, errors and execution details','保存された判定原文・エラー・実行記録'),
       (original ? evidence(original) : '')+
       '<pre lang="en">'+esc(JSON.stringify({case_id:id,repeat,decision:t.decision||null,error:t.error||null,receipt:receipt||null,
          trace_id:trace?.trace_id,elapsed_ms:trace?.elapsed_ms,attempts:trace?.attempts,code_hash:v.run.code_hash},null,2))+'</pre>')}
     <div class="row">${arms.map((a,i)=>`<a href="/assets/review/${current.domain}-${a}.json" download>${l('Download: ','記録を保存：')}${captions[i]}</a>`).join('')}</div>`;
}
function renderQuestions(keep) {
  const host=$('results');
  host.querySelector('.result-questions')?.remove();
  const [original,,approved]=current.runs;
  const qpanel=JTResultQuestions.mount(host,approved,{
    archived:true,repeat:Number($('repeat').value),before:JTResultQuestions.archivedPair(original,approved)?original:null,
    prompts:ja()?['保留は何件？','何が変わった？','2件目の理由は？']:['How many are on hold?','What changed?','Why was Case 2 held?'],
    recordedText:(task,japanese)=>({...explanationFor(approved,task,japanese),label:japanese?jpLabel(ui.action(approved.run.domain,task.decision?.action_id)):null}),
    translatePassage:translate, title:ui.title(approved.run.domain),
    open:row=>{
      $('case').value=row.task.case_id;$('repeat').value=String(row.task.repeat);renderCase();
      const detail=$('case-detail').querySelector('[data-detail="quote"]');
      detail.open=true;detail.querySelector('summary').focus();detail.scrollIntoView({block:'center'});
    }
  });
  if(keep?.qOpen){qpanel.open=true;qpanel.querySelector('input').value=keep.qValue;if(keep.answered && keep.qValue)qpanel.querySelector('form').requestSubmit();}
}
function renderResults(keep) {
  const run=current.runs[2].run,defaultCase=run.case_ids[4] || run.case_ids[0];
  $('results').innerHTML=`<div class="card"><h2>${l('Compare the same case','同じ案件の判断を比べる')}</h2>
    <p>${l('Compare what happened under the initial instructions, after the owner explained the exceptions, and after those conditions were approved.','当初の手順のみ・説明文を追加・条件を承認の3通りで、どの対応が選ばれたか確認できます。')}</p>
    <div class="row"><label for="case">${l('Case','案件')}</label><select id="case">${run.case_ids.map((id,i)=>`<option value="${esc(id)}">${l('Example ','案件 ')}${i+1}</option>`).join('')}</select>
    <label for="repeat">${l('Recorded attempt','試行')}</label><select id="repeat">${Array.from({length:run.repeats},(_,i)=>'<option value="'+(i+1)+'">'+(i+1)+l('','回目')+'</option>').join('')}</select></div>
    <div id="case-detail"></div></div>${study()}`;
  $('case').value=keep?.case || defaultCase;
  $('repeat').value=keep?.repeat || '1';
  $('case').onchange=renderCase;
  $('repeat').onchange=()=>{renderCase();renderQuestions();};
  renderCase();renderQuestions(keep);
}
function snapshot() {
  const qpanel=$('results').querySelector('.result-questions');
  return {case:$('case')?.value,repeat:$('repeat')?.value,open:[...document.querySelectorAll('details[data-detail][open]')].map(d=>d.dataset.detail),
    qOpen:qpanel?.open,qValue:qpanel?.querySelector('input').value||'',answered:Boolean(qpanel?.querySelector('[aria-live="polite"]')?.childElementCount)};
}
function render(keep) {
  $('goal').textContent=ui.goal(current.runs[2].run.domain);
  renderSources();renderTeach();renderResults(keep);
  if(keep?.open)document.querySelectorAll('[data-detail]').forEach(d=>{if(keep.open.includes(d.dataset.detail))d.open=true;});
  show(panel);
}
function language() {
  staticText.forEach(([el,english])=>el.textContent=ja()?el.dataset.ja:english);
  document.title=l('Past evaluation records','過去の検証記録')+' — Judgment Transfer';
  $('review-panels').setAttribute('aria-label',l('Evidence walkthrough','検証記録の手順'));
  $('status').textContent=current?'':loadError?l('The saved evidence could not be verified. Reload to try again.','保存された記録を照合できませんでした。ページを再読み込みしてください。'):l('Loading saved evidence…','過去の検証記録を読み込んでいます…');
  if(current)render(snapshot());
}
async function load() {
  const n=++loadSequence,domain=$('workflow').value;
  current=null;loadError=false;$('goal').textContent='';
  for(const id of ['sources','teach','results'])$(id).replaceChildren();
  language();
  try{
    const names=['summary.json',domain+'-sop.txt',...arms.map(a=>domain+'-'+a+'.json')];
    const [results,sop,...runs]=await Promise.all(names.map(async path=>{
      const response=await fetch('/assets/review/'+path,{cache:'no-cache'});
      if(!response.ok)throw Error('record');
      return path.endsWith('.json')?response.json():response.text();
    }));
    if(n!==loadSequence)return;
    if(runs.some(v=>v.run.mode!=='LIVE'||!v.metrics.complete))throw Error('incomplete');
    const human_text=await approvedExplanation(runs[1]);
    if(n!==loadSequence)return;
    summary=results;current={domain,sop,runs,human_text};render();$('status').textContent='';
  } catch(_) {if(n===loadSequence){current=null;loadError=true;language();}}
}
$('workflow').onchange=load;
document.addEventListener('jt-language-change',language);
load();
