'use strict';
window.JTActionDispositions=(()=>{
  const tr=(en,ja)=>document.documentElement.lang==='ja'?ja:en;
  const node=(tag,text)=>{const el=document.createElement(tag);if(text!==undefined)el.textContent=text;return el;};
  function word(value){
    return value==='HOLD'?tr('Wait for a person','人の確認を待つ'):
      value==='PROPOSE'?tr('Proceed to the next step','次へ進める'):tr('No explicit classification recorded','明示的な分類は未記録');
  }
  function completionText(terminal){
    return terminal?tr('End this practice case here','この判断で案件の試行を終える'):tr('Use the recorded change for the next decision','変更した記録を使い、次の判断に進む');
  }
  function effective(a,d){
    return a.action_id===d.default_action_id||a.disposition==='HOLD'
      ?tr('End the trial and wait for a person','ここで試行を終え、人の確認を待つ'):completionText(a.terminal);
  }
  function completionEditor(ws,isDraft){
    const host=document.getElementById('action-completion-editor');if(!host)return;
    if(!isDraft||!ws?.draft||ws.frozen){host.replaceChildren();host.hidden=true;delete host.dataset.key;return;}
    const draft=ws.draft,d=draft.domain,key=draft.draft_id+'/'+document.documentElement.lang;
    if(host.dataset.key===key)return;host.dataset.key=key;
    const choices=d.actions.filter(a=>a.action_id!==d.default_action_id&&a.disposition!=='HOLD');
    host.hidden=!choices.length;if(!choices.length){host.replaceChildren();return;}
    const issues=draft.action_completion_issues||[],sources=[...(ws.sources||[]),...(draft.recovery_sources||[])].filter(s=>s.human||s.mime==='text/plain'||s.mime==='application/pdf');
    const box=node('details'),form=node('form');box.id='action-completion';box.open=issues.length>0;
    box.append(node('summary',tr('Review where this case ends','案件の試行を終える箇所を確認・修正する')));
    const intro=node('p',tr('Does this decision complete the part of the work being tested? A later handoff to a person can follow a completed trial. Continue only when a changed value is used by a subsequent decision within this same case.',
      'この判断で、今回検証する範囲の仕事は終わりますか。完了後に担当者の作業が続く場合も、ここで試行を終えられます。同じ案件内で変更した記録を使い、もう一度判断する場合に「次の判断に進む」を選んでください。'));
    form.append(intro);
    if(issues.length){
      const warning=node('p',tr('Continuing would repeat the same decision for: ','このままでは、次の対応で同じ判定が繰り返されます。　')+choices.filter(a=>issues.includes(a.action_id)).map(a=>a.label).join('、'));
      warning.className='warning';warning.setAttribute('role','status');form.append(warning);
    }
    function control(tag,id,label){
      const n=node(tag),l=node('label',label);n.id='action-completion-'+id;l.htmlFor=n.id;n.required=true;form.append(l,n);return n;
    }
    function option(n,v,t){const o=node('option',t);o.value=v;n.append(o);}
    const act=control('select','action',tr('Action to review','確認する対応'));
    for(const a of choices)option(act,a.action_id,a.label);
    if(issues.length)act.value=issues[0];
    const end=control('select','kind',tr('After the action is recorded','対応を記録した後'));
    option(end,'end',completionText(true));option(end,'continue',completionText(false));
    const source=control('select','source',tr('Supporting material','根拠となる資料'));for(const s of sources)option(source,s.source_id,s.name);
    const loc=control('input','location',tr('Line number or PDF page','記載箇所（行番号／PDFページ）'));loc.maxLength=40;
    const quote=control('textarea','quote',tr('Original passage showing the end or next decision','完了または次の判断を示す原文'));quote.maxLength=4000;quote.rows=3;
    const save=node('button',tr('Save the end of the trial for approval','試行の終了条件を条件案に保存'));save.type='submit';save.id='action-completion-save';form.append(save);
    const getSource=()=>sources.find(s=>s.source_id===source.value);
    function locationState(){const s=getSource();loc.required=!s?.human;loc.disabled=Boolean(s?.human);if(s?.human)loc.value='1';}
    function loadAction(){
      const a=choices.find(x=>x.action_id===act.value),entry=draft.guided_corrections?.['action_completion:'+act.value];
      const refs=entry?.source_refs||d.rules.filter(r=>r.action_id===act.value).flatMap(r=>r.source_refs);
      const ref=refs.find(r=>r.quote && sources.some(s=>s.source_id===r.source_id&&s.version_hash===r.version_hash));
      end.value=a.terminal?'end':'continue';quote.value=ref?.quote||'';loc.value=ref?.locator.split(':')[1]||'';
      if(ref)source.value=ref.source_id;locationState();
    }
    source.onchange=()=>{loc.value='';quote.value='';locationState();};
    act.onchange=loadAction;loadAction();
    if(!sources.length)form.append(node('p',tr('Add a text, PDF or task-owner explanation documenting the end or next decision, then review the draft again.','終了箇所か次の判断を示す文書・PDF・担当者説明を資料に追加し、条件案を作り直してください。')));
    save.disabled=!sources.length;form.onsubmit=e=>{e.preventDefault();action(async()=>{
      const s=getSource();if(!s)return;
      const ref={source_id:s.source_id,version_hash:s.version_hash,locator:s.human?'human:1':(s.mime==='application/pdf'?'page:':'line:')+loc.value.trim(),quote:quote.value.trim()};
      await api('/domains/draft',{workspace_id:ws.workspace_id,edit_draft_id:draft.draft_id,guided_edit:{kind:'action_completion',action_id:act.value,terminal:end.value==='end',source_ref:ref,language:document.documentElement.lang}});
      await refresh();notify(tr('Trial completion saved for review.','案件の試行をどこで終えるかを条件案に保存しました。'));
    });};
    box.append(form);host.replaceChildren(box);
  }
  function review(holder,actions,fallback) {
    if(!actions?.length)return;
    const box=node('section');box.append(node('h4',tr('When the work can proceed','対応後に業務を進められるか')));
    const list=node('dl');list.className='case-facts';
    for(const a of actions){const row=node('div');row.append(node('dt',a.label),node('dd',word(a.action_id===fallback?'HOLD':a.disposition)));list.append(row);}
    box.append(list,node('h4',tr('Where the practice case ends','この案件の試行を終える箇所')));
    const endList=node('dl');endList.className='case-facts';
    for(const a of actions){const row=node('div');row.append(node('dt',a.label),node('dd',effective(a,{default_action_id:fallback})));endList.append(row);}
    box.append(endList);holder.append(box);
  }
  function editor(ws,isDraft) {
    const host=document.getElementById('action-disposition-editor');if(!host)return;
    if(!isDraft || !ws?.draft || ws.frozen){host.replaceChildren();host.hidden=true;delete host.dataset.key;return;}
    const draft=ws.draft,d=draft.domain,key=draft.draft_id+'/'+document.documentElement.lang;
    if(host.dataset.key===key)return;
    host.dataset.key=key;host.hidden=false;
    const details=node('details');const missing=d.actions.some(a=>a.action_id!==d.default_action_id&&!a.disposition);
    details.open=missing;
    details.append(node('summary',tr('Review which actions wait for a person','各対応で人の確認を待つかを確認・修正する')));
    const form=node('form'),fields=new Map();
    form.append(node('p',tr('Choose what happens after each decision. The default always waits for a person.',
      'この業務で判断した時点で、次の工程に回せるか、人の確認を待って作業を止めるかを選びます。既定の保留では人の確認を待ちます。')));
    for (const a of d.actions){
      const label=node('label'),name=node('strong',a.label),select=node('select');
      name.className='disposition-action-label';label.append(name,select);select.dataset.actionId=a.action_id;
      if(a.description)label.append(node('small',a.description));
      for(const [code,label] of [['',tr('Choose a classification','選択してください')],['HOLD',word('HOLD')],['PROPOSE',word('PROPOSE')]]){
        const opt=node('option',label);opt.value=code;select.append(opt);
      }
      const fallback=a.action_id===d.default_action_id;
      select.value=fallback?'HOLD':(a.disposition || '');select.required=true;select.disabled=fallback;
      fields.set(a.action_id,select);form.append(label);
    }
    const submit=node('button',tr('Save classifications for approval','分類を条件案に保存'));submit.type='submit';submit.id='save-action-dispositions';form.append(submit);
    form.onsubmit=ev=>{ev.preventDefault();action(async()=>{
      const dispositions=Object.fromEntries([...fields].map(([id,s])=>[id,s.value]));
      await api('/domains/draft',{workspace_id:ws.workspace_id,edit_draft_id:draft.draft_id,guided_edit:{
        kind:'action_dispositions',language:document.documentElement.lang,dispositions}});
      await refresh();notify(tr('Classifications saved. Review them before approval.','対応の分類を保存しました。承認画面で確認してください。'));
    });};
    details.append(form);host.replaceChildren(details);
  }
  return {editor,review,word,completionEditor,completionText};
})();
