'use strict';
window.JTConditionChat = (() => {
  const host = document.getElementById('condition-discussion');
  const tr = (en,ja) => document.documentElement.lang === 'ja' ? ja : en;
  const el = (tag,text) => { const n=document.createElement(tag); if(text!==undefined)n.textContent=text; return n; };
  const statusLabels = {
    documented:['Documented in the materials','資料で確認'],owner_clarification:['Clarification from the task owner','担当者による補足'],
    missing:['More information needed','情報不足'],conflict:['Conflicting evidence','資料間の矛盾'],out_of_scope:['Outside this workflow','対象外']
  };
  let workspace=null, scope='', data=null, opened=false, entry='', sequence=0, working=false, notice='';
  const path=()=>'/workspaces/'+encodeURIComponent(workspace.workspace_id)+'/condition-discussion';
  const lang=()=>document.documentElement.lang==='ja'?'ja':'en';
  function sync(next) {
    const key=next && JSON.stringify([next.workspace_id,next.version,next.status,next.sources?.map(s=>[s.source_id,s.version_hash]),next.requirements_review?.trace_id,next.frozen,next.mode]);
    if(key===scope) return;
    if(next?.workspace_id!==workspace?.workspace_id){entry='';opened=false;notice='';}
    workspace=next; scope=key; data=null; sequence++; working=false;
    host.hidden=!next?.sources?.length;
    if(!host.hidden){render();if(opened)load();}
  }
  function reset(){workspace=null;scope='';data=null;entry='';notice='';opened=false;working=false;sequence++;host.hidden=true;host.replaceChildren();}
  async function load(){
    if(!workspace)return;
    const turn=++sequence;
    try{const latest=await api(path(),null,'GET');if(turn!==sequence)return;data=latest;render();}
    catch(error){if(turn===sequence){notice=error.details?.message||error.message;render();}}
  }
  function button(text, fn, id){const b=el('button',text);b.type='button';b.className='secondary';if(id)b.id=id;b.disabled=working;b.onclick=fn;return b;}
  async function mutate(fn, success){
    if(working||!workspace)return;
    const wid=workspace.workspace_id;
    working=true;notice='';render();
    try{await fn();if(workspace?.workspace_id!==wid)return;await success();}
    catch(e){if(workspace?.workspace_id===wid)notice=e.details?.message||e.message;}
    finally{if(workspace?.workspace_id===wid){working=false;await load();}}
  }
  function card(t){
    const out=el('article');out.className='rule';out.dataset.turnId=t.turn_id;
    out.append(el('h4',tr(...statusLabels[t.status])),el('p',t.message),el('p',t.answer));
    if(t.follow_up)out.append(el('p',tr('For the task owner: ','担当者に確認　')+t.follow_up));
    for(const ref of t.source_refs){
      const file=workspace.sources?.find(s=>s.source_id===ref.source_id);
      const d=el('details');d.append(el('summary',(file?.name||ref.source_id)+' · '+ref.locator));
      if(ref.quote)d.append(JTEvidenceText.node(ref.quote));
      if(file && file.version_hash===ref.version_hash && window.JTVideoCites){
        const media=window.JTVideoCites.control(ref,file,{workspaceId:workspace.workspace_id});
        if(media)d.insertAdjacentHTML('beforeend',media);
      }
      d.append(el('code','SHA-256 '+ref.version_hash));out.append(d);
    }
    if(t.candidate){out.append(el('h5',tr('Wording to add to the materials','補足資料に加える文面')),el('blockquote',t.candidate));}
    if(t.applied_source_id){out.append(el('p',tr('Added as a clarification source.','補足資料に追加済みです。')));}
    else if(t.candidate && t.context_hash===data.context_hash && !workspace.frozen){
      out.append(button(tr('Add as a clarification source','補足資料として追加'),()=>mutate(
        ()=>api(path()+'/'+encodeURIComponent(t.turn_id)+'/apply',{confirmed:true}),
        async()=>{notice=tr('Source added. Organize the work again, review the draft, then approve the updated conditions.','補足資料を追加しました。「業務を整理する」から条件案を確認し、更新した条件を承認してください。');await refresh(true);}
      )));
    }else if(t.context_hash!==data.context_hash){
      out.append(el('p',tr('From an earlier version of the materials or conditions.','以前の資料・条件の版での記録です。')));
    }
    return out;
  }
  function render(){
    if(!workspace||host.hidden)return;
    host.replaceChildren();
    const local=workspace.mode==='LOCAL_OV';
    const toggleLabel=local
      ? tr('Discuss workflow conditions with on-device AI','判断条件を機内AIに相談')
      : tr('Discuss workflow conditions with Gemini','判断条件をGeminiに相談');
    const toggle=button(toggleLabel,()=>{
      opened=!opened;render();if(opened&&!data)load();
    },'condition-chat-toggle');
    toggle.setAttribute('aria-expanded',String(opened));toggle.setAttribute('aria-controls','condition-chat-body');host.append(toggle);
    if(!opened)return;
    const body=el('div');body.id='condition-chat-body';host.append(body);
    body.append(el('p',tr('Ask about a condition, point out a conflict, or explain how the task owner decides. This discussion is saved with the version of the work materials.','判断条件を尋ねたり、資料の矛盾や普段の判断の仕方を伝えたりできます。会話はその時点の資料・条件の版と一緒に保存されます。')));
    if(data?.turns?.length){
      const log=el('div');log.id='condition-chat-history';for(const t of data.turns)log.append(card(t));body.append(log);
    }
    if(workspace.frozen)body.append(el('p',tr('This evaluation is locked. Its discussion remains available to read.','この検証は確定済みです。保存した会話を参照できます。')));
    else if(!local&&workspace.mode!=='LIVE')body.append(el('p',tr('New discussions require an available AI model. Saved turns remain available.','新しい相談には利用可能なAIが必要です。保存した記録は参照できます。')));
    else{
      const form=el('form'), label=el('label',tr('Your question or clarification','質問または担当者の補足')), input=el('textarea');
      input.id='condition-chat-question';input.maxLength=2000;input.rows=3;input.required=true;input.value=entry;input.disabled=working;
      label.htmlFor=input.id;input.oninput=()=>{entry=input.value;};
      const submit=el('button',local?tr('Ask on-device AI','機内AIに相談する'):tr('Ask Gemini','Geminiに相談する'));
      submit.type='submit';submit.id='condition-chat-send';submit.disabled=working||!data;
      form.onsubmit=event=>{event.preventDefault();if(!data||!entry.trim())return;mutate(
        ()=>api(path(),{message:entry.trim(),language:lang(),context_hash:data.context_hash,previous_turn:data.previous_turn}),
        async()=>{entry='';notice=tr('Discussion saved. Conditions and cases have not been changed.','会話を保存しました。判断条件への反映には担当者の確認が必要です。');}
      );};form.append(label,input,submit);body.append(form);
    }
    const note=el('p',working?tr('Checking the current materials…','現在の資料を確認しています…'):notice);note.setAttribute('role','status');body.append(note);
  }
  document.addEventListener('jt-language-change',render);
  if(typeof ws!=='undefined'&&ws)sync(ws);
  return {sync,reset};
})();
