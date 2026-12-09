(() => {
  const panel = document.getElementById('reason-study');
  if (!panel) return;
  const sides = ['predecessor','successor'];
  const select = $('reason-pack');
  let current = null;
  let context = null;
  const path = () => '/workspaces/'+encodeURIComponent(current)+'/reason-comparisons';
  const tr = (en,ja) => readCopy(en,ja);
  const note = side => $('reason-'+side);
  const term = (pack,key,choice) => pack.slots[key]?.choices[choice] || choice;
  function paragraph(parent,text) {
    const p=document.createElement('p');p.textContent=text;parent.append(p);
  }
  function shownResult() {
    const holder=$('reason-result');
    holder.replaceChildren();
    const stored=context?.comparisons[select.value];
    if(!stored || !unchanged())return;
    const r=stored.result;
    if(r.status==='FOUND'){
      paragraph(holder,tr('The two interpretations differ on this practice case.','この練習案件で二人の判断が分かれます。'));
      for(const [key,[from,to]] of Object.entries(r.diff))paragraph(holder,key+'　'+from+' → '+to);
      for(const side of sides){
        const result=r.interpretations[side];
        const who=side==='predecessor'?tr('Predecessor','前任'):tr('Successor','後任');
        const pack=context.packs[select.value];
        const code=r.facts.discipline;
        const band=result.band_start==null?'':(code==='SWIM_INDIVIDUAL'?result.band_start+'–'+(result.band_start+4):result.band_start+'+');
        const label=pack.outcomes?.[result.action]?.label||result.action;
        const facts=[label,band,result.basis_date,result.age==null?'':String(result.age)+tr(' years','歳')].filter(Boolean);
        paragraph(holder,who+'　'+facts.join(' · '));
      }
    }else{
      const messages={NO_WITNESS_IN_DOMAIN:tr('The tested range produced the same decisions.','調べた範囲では案内は一致しました。'),
        HISTORY_MISMATCH:tr('The interpretation does not reproduce the recorded practice decision. Check the reason with its author.','練習時の回答を再現できません。本人に理由を確認してください。'),
        SEARCH_LIMIT_REACHED:tr('The search reached its limit.','探索上限に達しました。')};
      paragraph(holder,messages[r.status]||r.status);
    }
  }
  function unchanged() {
    return sides.every(side=>context?.reads[select.value]?.[side]?.state==='unconfirmed'
      && context.reads[select.value][side].text===note(side).value);
  }
  function controls() {
    for(const side of sides){
      const read=context?.reads[select.value]?.[side];
      $('read-'+side).disabled=!context || Boolean(ws?.frozen) || !note(side).value.trim();
      $('result-'+side).hidden=Boolean(read && read.text!==note(side).value);
    }
    $('reason-confirm').disabled=Boolean(ws?.frozen)||!unchanged();
    $('reason-compare').disabled=Boolean(ws?.frozen)||!unchanged()||!$('reason-confirm').checked;
  }
  function render() {
    if(!context)return;
    const pack=context.packs[select.value];
    $('reason-scope').textContent=pack.scope;
    const original=$('reason-practice');original.replaceChildren();
    for(const s of Object.values(pack.sources))paragraph(original,s);
    for(const c of pack.practice_cases)paragraph(original,c.id+'　'+Object.values(c.facts).join(' · ')+' → '+c.observed_key.join(' · '));
    for(const side of sides) {
      const value=context.reads[select.value]?.[side],holder=$('result-'+side);
      holder.replaceChildren();
      note(side).value=value?.text||'';
      if(value?.state==='needs_clarification')paragraph(holder,value.question);
      for(const [key,entry] of Object.entries(value?.bindings||{})){
        paragraph(holder,pack.slots[key].label+'　'+term(pack,key,entry.choice)+'　「'+entry.quote+'」');
      }
    }
    $('reason-confirm').checked=false;
    controls();shownResult();
  }
  async function load() {
    if(!current)return;
    const wid=current, data=await api(path(),null,'GET');
    if(wid!==current)return;
    context=data;render();
  }
  const memory=new Map();
  function remember(){
    if(current && context)memory.set(current+'/'+select.value,sides.map(side=>note(side).value));
  }
  async function open(){
    await load();
    const edits=memory.get(current+'/'+select.value);
    if(edits)sides.forEach((s,i)=>{note(s).value=edits[i];});
    controls();shownResult();
  }
  panel.ontoggle=()=>{if(panel.open&&current)open().catch(notifyError);else remember();};
  let previousPack=select.value;
  select.onchange=()=>{
    if(current&&context)memory.set(current+'/'+previousPack,sides.map(s=>note(s).value));
    previousPack=select.value;render();
    const edits=memory.get(current+'/'+select.value);
    if(edits)sides.forEach((s,i)=>{note(s).value=edits[i];});
    controls();shownResult();
  };
  for(const side of sides){
    note(side).oninput=()=>{remember();$('reason-confirm').checked=false;controls();shownResult();};
    bind('read-'+side,async()=>{
      const wid=current,name=select.value;
      const submitted=note(side).value;
      const saved=await api(path()+'/read',{pack:name,side,text:submitted});
      if(wid!==current||name!==select.value)return;
      const notes=sides.map(s=>note(s).value);
      context.reads[name]??={};context.reads[name][side]=saved;delete context.comparisons[name];
      render();sides.forEach((s,i)=>{note(s).value=notes[i];});
      remember();controls();shownResult();
    });
  }
  $('reason-confirm').onchange=controls;
  bind('reason-compare',async()=>{
    const wid=current,pack=select.value;
    const reads=Object.fromEntries(sides.map(s=>[s,context.reads[pack][s].read_id]));
    const result=await api(path(),{pack,reads,confirmed:$('reason-confirm').checked});
    if(wid===current&&pack===select.value){context.comparisons[pack]=result;shownResult();}
  });
  window.JTReasonComparison={sync(){
    const wid=ws&&!recorded?ws.workspace_id:null;
    panel.hidden=!wid;
    sides.forEach(s=>{note(s).readOnly=Boolean(ws?.frozen);$('read-'+s).disabled=Boolean(ws?.frozen);});
    $('reason-study-title').textContent=tr('Compare two people’s reasons','二人の判断理由を比較する');
    $('reason-pack-label').textContent=tr('Public practice case','公開練習の業務');
    $('reason-practice-label').textContent=tr('Practice evidence and observed decisions','練習時に二人が出した案内と参照資料');
    $('reason-pre-label').textContent=tr('Predecessor’s original explanation','前任の説明（原文）');
    $('reason-suc-label').textContent=tr('Successor’s original explanation','後任の説明（原文）');
    $('read-predecessor').textContent=tr('Read the predecessor’s explanation','前任の理由をSE100のAIで読む');
    $('read-successor').textContent=tr('Read the successor’s explanation','後任の理由をSE100のAIで読む');
    $('reason-confirm-label').textContent=tr('I checked both quotes and interpretations','二人分の原文と解釈を確認した');
    $('reason-compare').textContent=tr('Find a case where the decisions differ','判断が分かれる案件を調べる');
    select.options[0].textContent=tr('Sports age categories','競技の年齢区分');
    select.options[1].textContent=tr('Expense allocation','宿泊費の突合');
    if(wid!==current){remember();current=wid;context=null;panel.open=false;sides.forEach(s=>{note(s).value='';});}
    controls();
  }};
})();
