'use strict';

(() => {
  const $ = id => document.getElementById(id);
  let lang = window.JTLanguage.current;
  const text = (en,ja) => lang === 'ja' ? ja : en;
  const capability = /^#(approval_[a-f0-9]{32})\.([a-f0-9]{64})$/.exec(location.hash);
  const credentials = capability ? {request_id:capability[1],token:capability[2]} : null;
  let csrf = '', proposal = null, receipt = null, pending = false;
  let errorCode = '', feedback = '', signatureKey = null;
  const node = (tag, value) => {
    const el = document.createElement(tag);
    if (value !== undefined && value !== null) el.textContent = value;
    return el;
  };

  function message(code) {
    switch (code) {
      case 'link': return text('Open the full approval link provided by the person who reviewed the conditions.','条件を確認した担当者から受け取った承認リンクを開いてください。');
      case 'STALE': case 'VERSION_CONFLICT': case 'FROZEN':
        return text('This proposal has changed, has been approved, or is no longer open. Ask the person who reviewed it for its current status.','この提案は変更・承認済み、または受付終了です。確認担当者に現在の状況をご確認ください。');
      case 'CONFIRMATION_REQUIRED':
        return text('Enter the designated approver’s name as shown and check the confirmation box.','指定された責任者名を表示どおり入力し、確認欄を選択してください。');
      case 'SESSION_EXPIRED': case 'CSRF_REQUIRED':
        return text('The session expired. Reload this approval link to try again.','接続の有効期間が終了しました。承認リンクを開き直してください。');
      case 'FORBIDDEN': case 'INVALID_INPUT': case 'APPROVAL_LINK_INVALID': case 'APPROVAL_EXPIRED': case 'EXPIRED': case 'NOT_FOUND':
        return text('This approval link is invalid or has expired. Ask the reviewer to issue a current link.','承認リンクが無効か、有効期間が終了しています。確認担当者に新しいリンクの発行を依頼してください。');
      case 'busy': return text('Recording the approval…','承認を記録しています…');
      default: return text('The approval service could not confirm the request. Check the connection and try again.','承認サービスから結果を確認できませんでした。通信状態を確認して再度お試しください。');
    }
  }

  async function api(path, body, key) {
    const headers = {};
    if (body) {
      headers['Content-Type'] = 'application/json';
      headers['X-CSRF-Token'] = csrf;
      headers['Idempotency-Key'] = key || crypto.randomUUID();
    }
    const response = await fetch('/api/v1' + path,{method:body?'POST':'GET',credentials:'same-origin',
      cache:'no-store',headers,body:body?JSON.stringify(body):undefined});
    const data = await response.json();
    if (!response.ok || data.error) throw Object.assign(Error('Approval request failed'),{code:data.error?.code || 'transport'});
    return data;
  }

  function list(items) {
    const el = node('ul');
    items.forEach(item => el.append(node('li', item)));
    return el;
  }

  function details(title) {
    const el = node('details');
    el.append(node('summary',title));
    return el;
  }

  function term(dl, name, value) {
    const row = node('div');
    row.append(node('dt',name),node('dd',value));
    dl.append(row);
  }

  function stamp(value) {
    const date = new Date(value);
    return Number.isNaN(date.getTime()) ? value : new Intl.DateTimeFormat(lang==='ja'?'ja-JP':'en-GB',
      {year:'numeric',month:'short',day:'numeric',hour:'2-digit',minute:'2-digit',timeZoneName:'short'}).format(date);
  }

  function valueOf(value) {
    if (value === null) return text('Not supplied','記載なし');
    if (value === true) return text('Yes','はい');
    if (value === false) return text('No','いいえ');
    if (Array.isArray(value)) return value.map(valueOf).join(' / ');
    return String(value);
  }

  function condition(c,fields) {
    const left = fields.get(c.field_id)?.label || c.field_id;
    if (c.operator === 'exists') {
      return c.value === false ? text(left+' is not supplied',left+'の記載がない') : text(left+' is supplied',left+'の記載がある');
    }
    const right = c.rhs_field_id ? (fields.get(c.rhs_field_id)?.label || c.rhs_field_id) : valueOf(c.value);
    const symbols = {eq:'=',ne:'≠',gt:'>',gte:'≥',lt:'<',lte:'≤'};
    if (c.operator === 'in') return text(left+' is one of '+right,left+' が次のいずれかに一致：'+right);
    return left+' '+(symbols[c.operator] || c.operator)+' '+right;
  }

  function renderAction(holder, action, fields, fallback) {
    if (!action) return;
    holder.append(node('h4',text('Permitted action','許可する対応')),node('p',action.label));
    if (action.description) holder.append(node('p',action.description));
    holder.append(node('h4',text('Changes to the practice case','検証案件に記録する変更')));
    if (action.effects?.length) holder.append(list(action.effects.map(e =>
      (fields.get(e.field_id)?.label || e.field_id)+' → '+valueOf(e.value))));
    else holder.append(node('p',text('No state change is defined for this action.','この対応には状態変更の指定がありません。')));
    holder.append(node('small',action.terminal || action.disposition==='HOLD' || action.action_id===fallback
      ? text('This action ends the practice case.','この対応で検証案件は終了します。')
      : text('The practice case may require another step.','この対応の後に次の手順が残る場合があります。')));
  }

  function showRules(p,fields,actions) {
    const host = $('approval-rules');
    const opened = [...host.querySelectorAll('details')].map(el=>el.open);
    host.replaceChildren();
    window.JTGuidedEdit?.appendEvidence(host,p.guided_corrections,r=>p.sources[r.source_id]);
    window.JTActionDispositions.review(host,p.actions,p.fallback);
    window.JTDefaultHandoff.show(host,p.default_handoff,r=>p.sources[r.source_id]);
    const ordered = [...p.rules].sort((a,b)=>a.priority-b.priority);
    if (!ordered.length) host.append(node('p',text('No action conditions were proposed.','対応を許可する条件は提案されていません。')));
    for (const r of ordered) {
      const item=node('article');item.className='rule';
      const priority=node('p',text('Priority ','優先順位 ')+r.priority);
      priority.className='version';
      item.append(priority,node('h3',r.statement));
      if (r.source_refs?.some(ref=>ref.locator==='human:1')) {
        for (const line of window.JTTeachingHandoff.describe(r)) item.append(node('p',line));
      } else {
        if (r.followup_step) item.append(node('p',text('Next step · ','次の対応　') + r.followup_step));
        if (r.followup_owner) item.append(node('p',text('Responsible person or team · ','次の担当　') + r.followup_owner));
      }
      const target=actions.get(r.action_id);
      item.append(node('p',text('Then · ','対応 · ')+(target?.label || r.action_id)));
      const ruleDetails=details(text('Conditions and permitted action','適用条件と許可する対応'));
      if (r.when.all.length) ruleDetails.append(node('h4',text('All of the following','すべて満たす条件')),list(r.when.all.map(c=>condition(c,fields))));
      if (r.when.any.length) ruleDetails.append(node('h4',text('At least one of the following','少なくとも1つ満たす条件')),list(r.when.any.map(c=>condition(c,fields))));
      renderAction(ruleDetails,target,fields,p.fallback);
      ruleDetails.append(node('small',text('Rule ID · ','条件ID · ')+r.rule_id));
      const citations=details(text('Supporting passages','判断を支える資料の記載'));
      for (const ref of r.source_refs || []) {
        const caption = node('p',(p.sources[ref.source_id] || ref.source_id)+' · '+ref.locator);
        caption.className='note';
        citations.append(JTEvidenceText.node(ref.quote,{language:lang}),caption);
        if(ref.version_hash) citations.append(node('code',ref.version_hash));
      }
      if (!r.source_refs?.length) citations.append(node('p',text('No passage was cited for this rule.','この条件に紐づく引用はありません。')));
      item.append(ruleDetails,citations);
      host.append(item);
    }
    [...host.querySelectorAll('details')].forEach((d,i)=>d.open=Boolean(opened[i]));
  }

  function render() {
    document.documentElement.lang=lang;
    document.title=text('Approve decision conditions · Judgment Transfer','判断条件の承認 · Judgment Transfer');
    $('approval-heading').textContent=receipt?text('Approval recorded','承認を記録しました'):text('Review the proposed conditions','提案された判断条件を確認する');
    document.querySelectorAll('[data-lang]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.lang===lang)));
    $('approval-status').textContent=errorCode?message(errorCode):!proposal&&!receipt?text('Opening the proposal…','提案を開いています…'):'';
    $('approval-retry').textContent=text('Try again','もう一度試す');
    $('approval-retry').hidden=errorCode!=='transport';
    $('approval-proposal').hidden=!proposal||Boolean(receipt);
    $('approval-receipt').hidden=!receipt;
    if (receipt) {
      const dl=node('dl');term(dl,text('Approved version','承認した版'),'v'+receipt.version);
      term(dl,text('Recorded at','記録日時'),stamp(receipt.approved_at));term(dl,text('Approval record','承認記録ID'),receipt.record_id);
      $('approval-receipt').replaceChildren(node('h2',proposal?.title || text('Approval','承認')),dl);
      return;
    }
    if (!proposal) return;
    const p=proposal;
    $('approval-version').textContent=text('Proposed approval · v','承認対象 · v')+p.version;
    $('approval-title').textContent=p.title;$('approval-goal').textContent=p.goal;
    const summary=$('approval-review');summary.replaceChildren();
    term(summary,text('Reviewed by','確認担当者'),p.reviewer_name);
    term(summary,text('Reviewed at','確認日時'),stamp(p.reviewed_at));
    if(p.review_note)term(summary,text('Reviewer’s note','確認担当者のメモ'),p.review_note);
    term(summary,text('Designated approver','指定された責任者'),p.approver_name);
    $('rule-heading').textContent=text('Decision conditions','判断条件');
    $('order-help').textContent=text('Lower priority numbers are checked first. Open a rule for its comparisons, proposed action and supporting passages.',
      '優先順位の数値が小さい順に確認します。条件ごとに、比較する値・対応・根拠となる記載を開けます。');
    const fields=new Map([...p.input_fields,...p.state_fields].map(f=>[f.field_id,f]));
    const actions=new Map(p.actions.map(a=>[a.action_id,a]));
    showRules(p,fields,actions);
    $('fallback-heading').textContent=text('When the case must wait','人の確認が必要になる場合');
    $('fallback-help').textContent=text('If a priority cannot be resolved, equally ranked rules point to different actions, or no condition authorizes a next action, the workflow uses the following response.',
      'その優先順位の条件を確認できない場合、同じ優先順位で対応が分かれる場合、どの条件にも該当しない場合は、次の対応を使います。');
    $('approval-fallback').replaceChildren();renderAction($('approval-fallback'),actions.get(p.fallback),fields,p.fallback);
    $('sign-heading').textContent=text('Record your approval','責任者として承認する');
    $('sign-help').textContent=text('This link authorizes a decision on this proposal only. Enter the designated name shown above to record your approval.',
       'このリンクで承認できるのは、ここに表示された提案だけです。上に指定された責任者名を入力してください。');
    $('name-label').textContent=text('Approver name','責任者名');
    $('memo-label').textContent=text('Approval note (optional)','承認メモ（任意）');
    $('attest-label').textContent=text('I have checked this proposal and approve the conditions shown for version ','この提案の判断条件を確認し、次の版として承認します：v')+(lang==='en'?'v':'')+p.version;
    $('approval-confirm').textContent=text('Approve these conditions','この条件を承認する');
    $('approval-confirm').disabled=pending;
    $('approval-feedback').textContent=feedback?message(feedback):'';
  }

  async function start() {
    if (!credentials) {errorCode='link';render();return;}
    errorCode='';render();
    try {
      const session=await api('/session');
      csrf=session.csrf;
      if(typeof csrf!=='string'||!csrf)throw Error('Session unavailable');
      proposal=await api('/approval-requests/preview',credentials);
    } catch (e) {errorCode=e.code || 'transport';}
    render();
  }

  $('approval-form').addEventListener('submit',async event=>{
    event.preventDefault();
    if (!proposal||pending||receipt||!$('approval-form').reportValidity())return;
    const name=$('approval-name').value.trim();
    if(name!==proposal.approver_name||!$('approval-attest').checked){feedback='CONFIRMATION_REQUIRED';render();return;}
    const payload={...credentials,reviewer_name:name,confirmed:true,memo:$('approval-memo').value.trim()};
    const signature=JSON.stringify([payload.reviewer_name,payload.memo]);
    if (signatureKey?.signature!==signature)signatureKey={signature,key:crypto.randomUUID()};
    pending=true;feedback='busy';render();
    try {
      receipt=await api('/approval-requests/confirm',payload,signatureKey.key);
      feedback='';
    } catch(e) {
      feedback=e.code||'transport';
      if(feedback==='STALE'||feedback==='FROZEN'||feedback==='VERSION_CONFLICT'){proposal=null;errorCode=feedback;}
    } finally {
      pending=false;render();
      if(receipt)$('approval-receipt').focus();
    }
  });
  $('approval-retry').addEventListener('click',start);
  document.querySelectorAll('[data-lang]').forEach(b=>b.addEventListener('click',()=>{
    lang=window.JTLanguage.select(b.dataset.lang);
    render();
  }));
  start();
})();
