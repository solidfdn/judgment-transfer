'use strict';
window.JTFollowupEditor=(()=>{
  const tr=(en,ja)=>document.documentElement.lang==='ja'?ja:en;
  function node(tag,text) {const el=document.createElement(tag);if(text!=null)el.textContent=text;return el;}
  function labeled(form,title,input) {const label=node('label',title);label.append(input);form.append(label);return input;}
  function panel(workspace) {
    const box=node('details'),draft=workspace.draft;
    box.append(node('summary',tr('Review or correct the next step and assignee','次の対応・担当を確認して修正する')));
    const rules=(draft.domain.rules||[]).filter(rule=>rule.source_refs.some(ref=>ref.quote?.trim()));
    if(!rules.length){box.hidden=true;return box;}
    const form=node('form'), select=node('select'), choices=node('div'), quotes=node('select'), excerpt=node('textarea');
    const step=node('input'),owner=node('input'),save=node('button',tr('Save the proposed handoff','引継ぎ内容を条件案に保存'));
    select.id='followup-rule';select.append(...rules.map(r=>{const opt=node('option',r.statement);opt.value=r.rule_id;return opt;}));
    labeled(form,tr('Condition for this handoff','引き継ぐ条件'),select);
    labeled(choices,tr('Source passage','判断の根拠にした原文'),quotes);
    const detail=node('details');
    detail.append(node('summary',tr('View or extend the original quotation','引用原文を確認・補正する')));
    labeled(detail,tr('Exact wording at the same location','同じ記載箇所の原文'),excerpt);
    excerpt.maxLength=4000;excerpt.rows=3;choices.append(detail);
    step.maxLength=480;owner.maxLength=160;step.id='followup-step';owner.id='followup-owner';
    labeled(choices,tr('Next step, as written in the source','次の対応（原文の記載）'),step);
    labeled(choices,tr('Responsible person or team, as written in the source','次の担当者・担当部署（原文の記載）'),owner);
    choices.append(node('p',tr('Leave unstated items blank. Saving updates the draft for review and approval.',
      '記載されていない項目は空欄にします。保存後は、この条件案を確認・承認できます。')));
    function rule(){return rules.find(r=>r.rule_id===select.value);}
    function change(){const r=rule();quotes.replaceChildren();r.source_refs.forEach((ref,index)=>{
      if(!ref.quote?.trim())return;
      const file=workspace.sources.find(s=>s.source_id===ref.source_id);
      const opt=node('option',(file?.name||ref.source_id)+' · '+ref.locator+' · '+ref.quote.slice(0,90));opt.value=index;quotes.append(opt);
    });excerpt.value=r.source_refs[Number(quotes.value)].quote;step.value=r.followup_step||'';owner.value=r.followup_owner||'';}
    select.onchange=change;quotes.onchange=()=>{excerpt.value=rule().source_refs[Number(quotes.value)].quote;};
    change();save.type='submit';choices.append(save);form.append(choices);box.append(form);
    form.onsubmit=event=>{event.preventDefault();action(async()=>{
      await api('/domains/draft',{workspace_id:workspace.workspace_id,edit_draft_id:draft.draft_id,
        guided_edit:{kind:'followup',language:document.documentElement.lang,rule_id:select.value,
          source_index:Number(quotes.value),quote:excerpt.value,followup_step:step.value.trim(),followup_owner:owner.value.trim()}});
      await refresh();notify(tr('The proposed handoff was saved. Review the condition before approval.','引継ぎ内容を条件案に保存しました。条件と根拠を確認してから承認してください。'));
    });};
    return box;
  }
  function evidence(row,edit) {
    row.append(node('summary',tr('Handoff · ','引継ぎ　')+edit.statement));
    for(const [key,title] of [['before',tr('Before','修正前')],['after',tr('After','修正後')]]) {
      const value=edit[key], missing=tr('Not stated','記載なし');
      row.append(node('p',title+' · '+tr('Next step: ','次の対応　')+(value.followup_step||missing)+' / '+tr('Responsible: ','次の担当　')+(value.followup_owner||missing)));
    }
  }
  return {panel,evidence};
})();
