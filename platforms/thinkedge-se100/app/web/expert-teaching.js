'use strict';
window.JTExpertTeaching = (() => {
  const host=document.getElementById('expert-teach');
  const tr=(en,ja)=>document.documentElement.lang==='ja'?ja:en;
  const node=(tag,text)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;return n;};
  let stateKey='', lastOrigin=null, opened=false;
  function choices(workspace, snapshot, runId, readOnly) {
    const run=snapshot?.run;
    if(!run||!workspace||readOnly||workspace.frozen||workspace.status!=='READY'||workspace.approved_count>=3||
       run.run_id!==runId||run.workspace_id!==workspace.workspace_id||run.split!=='dev'||
       run.arm!=='C_JT_RULES'||run.domain?.version!==workspace.version)return [];
    const rows=[];
    const cases=new Map((workspace.dev_cases||[]).map(c=>[c.case_id,c]));
    const byId=new Map();
    for(const task of snapshot.tasks||[]){
      const saved=savedPracticeAction(task,run.domain);
      if(!saved||!cases.has(task.case_id))continue;
      if(!byId.has(task.case_id))byId.set(task.case_id,new Set());
      byId.get(task.case_id).add(actionDescription(run.domain,saved.action_id));
    }
    for(const [i,id] of run.case_ids.entries()){
      const decisions=byId.get(id);if(!decisions?.size)continue;
      const text=caseSummary(cases.get(id),'');
      const title=tr('Case ','案件 ')+(i+1)+(text?' · '+text:'');
      rows.push({id,title,decisions:[...decisions].join(' / ')});
    }
    return rows;
  }
  function render(){
    const rows=choices(ws,visibleRunSnapshot,currentRun,recorded);
    if(!rows.length){stateKey='';opened=false;host.replaceChildren();host.hidden=true;return;}
    const run=visibleRunSnapshot.run;
    const key=JSON.stringify([run.workspace_id,run.run_id,document.documentElement.lang,rows]);
    if(key===stateKey)return;
    stateKey=key;host.hidden=false;
    const details=node('details'), summary=node('summary',tr('Select a case and add an explanation','案件を選んで説明を加える'));
    details.id='expert-teach-panel';summary.id='expert-teach-open';
    const form=node('form');
    const label=node('label',tr('Case and recorded decision','案件と記録された判定'));
    const select=node('select');select.id='expert-teach-case';label.htmlFor=select.id;select.required=true;
    const empty=node('option',tr('Choose a completed case','完了した案件を選択'));empty.value='';select.append(empty);
    for(const row of rows){
      const opt=node('option',row.title+'　'+tr('Decision','判定')+'　'+row.decisions);opt.value=row.id;select.append(opt);
    }
    const reasonLabel=node('label',tr('What would you like to clarify? (optional)','この案件で何を補足しますか（任意）'));
    const reason=node('textarea');reason.rows=2;reason.maxLength=600;reason.id='expert-teach-question';reasonLabel.htmlFor=reason.id;
    const start=node('button',tr('Write an explanation for this case','この案件について説明を書く'));
    start.id='expert-teach-start';start.type='submit';start.className='secondary';
    const intro=node('p',tr('Choose a saved case when an exception, reason or handoff needs an explanation. The person responsible reviews the proposed conditions before they are used.',
      '例外の扱いや判断の理由、次の担当者への引継ぎを補足したい案件を選んでください。説明から作った条件案は、責任者が承認すると案件に適用できます。'));
    form.append(label,select,reasonLabel,reason,start);
    details.append(summary,intro,form);host.replaceChildren(details);details.open=opened;
    details.ontoggle=()=>{opened=details.open;};
    form.onsubmit=e=>{
      e.preventDefault();
      if(!select.value||!rows.some(r=>r.id===select.value)||stateKey!==key)return;
      const id=select.value;
      void action(async()=>{
        const q=await api('/questions',{run_id:run.run_id,initiation:'expert',case_ids:[id],question_text:reason.value.trim(),language:document.documentElement.lang});
        if(ws?.workspace_id!==run.workspace_id||currentRun!==run.run_id)return;
        // Keep the original question and its version together until the next workspace refresh.
        lastOrigin={id:q.question.question_id,workspaceId:run.workspace_id,origin:q.origin};
        ws.questions=ws.questions.filter(v=>v.question?.question_id!==q.question.question_id).concat(q);
        question=q.question;teaching=teachingForQuestion(question);renderTeaching();
        details.open=false;opened=false;
        notify(tr('The case is selected. Enter your explanation, then review the proposed conditions.','案件を選択しました。担当者の説明を入力し、提案された条件を確認してください。'));
        $('answer').focus();
      });
    };
  }
  function offerAfterNoQuestion(){
    render();
    const details=document.getElementById('expert-teach-panel');
    if(!details||host.hidden)return false;
    details.open=true;opened=true;
    notify(tr('The automatic check found no case to ask about. You can select a completed case to explain an exception or a decision.','今回の自動確認では対象案件が見つかりませんでした。補足したい案件を選び、例外の扱いや判断の理由を記録できます。'));
    document.getElementById('expert-teach-case').focus();
    return true;
  }
  function showOrigin(q){
    if(!q)return;
    const doc=ws?.questions?.find(v=>v.question?.question_id===q.question_id);
    const origin=doc?.origin || (lastOrigin?.id===q.question_id&&lastOrigin?.workspaceId===ws?.workspace_id?lastOrigin.origin:null);
    if(origin!=='EXPERT_INITIATED')return;
    const badge=node('p',tr('Case selected by the task owner','担当者が選んだ案件への補足'));badge.id='expert-teach-origin';badge.className='muted';
    const list=node('ul');
    const titleFor=id=>{
      const c=ws.dev_cases.find(v=>v.case_id===id);
      return c&&caseSummary(c,'') || tr('Selected case','選択した案件');
    };
    const prior=visibleRunSnapshot?.run;
    const approved=prior?.run_id===doc?.run_id&&prior?.domain_hash===doc?.domain_hash?prior.domain:null;
    for(const id of q.affected_dev_case_ids){
      const outcomes=(doc?.selected_trials||[]).filter(t=>t.case_id===id)
        .map(t=>approved?.actions.find(a=>a.action_id===t.action_id))
        .filter(Boolean).map(a=>actionDescription(approved,a.action_id));
      const unique=[...new Set(outcomes)];
      list.append(node('li',titleFor(id)+(unique.length?' · '+tr('Recorded decision','記録された判定')+'　'+unique.join(' / '):'')));
    }
    $('question').replaceChildren(badge,node('h3',q.text),list);
  }
  return {render,offerAfterNoQuestion,showOrigin,choices};
})();
