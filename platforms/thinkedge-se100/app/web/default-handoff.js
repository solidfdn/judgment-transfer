'use strict';
window.JTDefaultHandoff=(()=>{
  const tr=(en,ja)=>document.documentElement.lang==='ja'?ja:en;
  function node(tag,value){const n=document.createElement(tag);if(value!=null)n.textContent=value;return n;}
  function input(form,label,tag,limit){const n=node(tag),l=node('label',label);l.append(n);form.append(l);if(limit)n.maxLength=limit;return n;}
  function panel(ws){
    const d=ws.draft.domain,old=d.default_handoff||{},ref=old.source_ref||{},box=node('details'),form=node('form');
    box.append(node('summary',tr('Handoff for the default hold','既定の保留での引継ぎ')));
    form.append(node('p',tr('Use this only if your source specifies what to do whenever no individual rule matches. Record conditional exceptions on their own rules.',
      '個別条件に一致しないすべての保留で共通の手順が、原文に明記されている場合に設定します。一部の案件だけに適用する対応は、その案件の条件に記録してください。')));
    const candidates=ws.sources.filter(s=>s.human||s.mime==='text/plain'||s.mime==='application/pdf');
    const source=input(form,tr('Supporting material','根拠となる資料'),'select');
    for(const s of candidates){const o=node('option',s.name);o.value=s.source_id;source.append(o);}
    if(ref.source_id)source.value=ref.source_id;
    const loc=input(form,tr('Location · line number or PDF page','記載箇所（行番号／PDFページ）'),'input',70);
    const quote=input(form,tr('Exact source passage','根拠の原文'),'textarea',4000);quote.rows=3;
    const step=input(form,tr('Next step','次の対応'),'input',480),owner=input(form,tr('Responsible person or team','次の担当'),'input',160);
    const all=input(form,tr('The passage applies to every unmatched default hold','この記載は、個別条件に一致しないすべての保留に適用できます'),'input');all.type='checkbox';
    loc.value=(ref.locator||'').split(':')[1]||'';quote.value=ref.quote||'';step.value=old.followup_step||'';owner.value=old.followup_owner||'';
    const save=node('button',tr('Save the proposed default handoff','既定の保留の引継ぎを条件案に保存'));save.type='submit';form.append(save);box.append(form);
    function selected(){return candidates.find(s=>s.source_id===source.value);}
    function show(){loc.disabled=selected()?.human===true;}
    source.onchange=()=>{loc.value='';quote.value='';show();};show();
    form.onsubmit=event=>{event.preventDefault();action(async()=>{
      const s=selected();if(!s)throw Error(tr('Select a text source or PDF.','テキスト資料またはPDFを選択してください。'));
      const r={source_id:s.source_id,version_hash:s.version_hash,locator:s.human?'human:1':(s.mime==='application/pdf'?'page:':'line:')+loc.value.trim(),quote:quote.value.trim()};
      await api('/domains/draft',{workspace_id:ws.workspace_id,edit_draft_id:ws.draft.draft_id,guided_edit:{kind:'default_handoff',
        language:document.documentElement.lang,source_ref:r,followup_step:step.value,followup_owner:owner.value,applies_to_all_default_holds:all.checked}});
      await refresh();notify(tr('Default handoff saved for approval.','既定の保留の引継ぎを条件案に保存しました。'));
    });};return box;
  }
  function show(holder,item,file){
    if(!item)return;
    const s=node('section');s.append(node('h4',tr('Approved scope: all unmatched default holds','適用範囲：個別条件に一致しないすべての保留')));
    if(item.followup_step)s.append(node('p',tr('Next step · ','次の対応　')+item.followup_step));
    if(item.followup_owner)s.append(node('p',tr('Responsible · ','次の担当　')+item.followup_owner));
    s.append(JTEvidenceText.node(item.source_ref.quote),node('p',(file(item.source_ref)||item.source_ref.source_id)+' · '+item.source_ref.locator));holder.append(s);
  }
  return {panel,show};
})();
