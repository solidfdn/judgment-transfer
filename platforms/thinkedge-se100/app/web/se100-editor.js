/* On-device editing uses the same draft, source checks and approval as AI proposals. */
window.JTSe100Editor = (() => {
  'use strict';
  const panel = document.getElementById('se100-editor');
  const body = document.getElementById('se100-editor-body');
  let currentKey, ports, workspace, fields, actions, rules, passages, basis;
  const t = (en, ja) => ports.readCopy(en, ja);
  function element(tag, content) {
    const el = document.createElement(tag);
    if (content) el.textContent = content;
    return el;
  }
  function button(text, fn) {
    const el = element('button', text);
    el.type = 'button';
    el.className = 'secondary';
    el.onclick = fn;
    return el;
  }
  function input(label, value, setter) {
    const holder = element('label', label);
    const el = element('input');
    el.setAttribute('aria-label',label);
    el.value = value ?? '';
    el.type = 'text';
    el.oninput = () => setter(el.value);
    holder.append(el);
    return holder;
  }
  function select(label, options, value, setter) {
    const holder = element('label', label);
    const el = element('select');
    el.setAttribute('aria-label',label);
    for (const [id, name] of options) el.add(new Option(name, id));
    el.value = value ?? '';
    el.onchange = () => setter(el.value);
    holder.append(el);
    return holder;
  }
  function remove(list, item) {
    return button(t('Remove', '削除'), () => { list.splice(list.indexOf(item), 1); render(); });
  }
  function group(title, list, factory, add, make) {
    const area = element('section');
    area.append(element('h3', title), ...list.map(factory),
      button(add, () => { list.push(make()); render(); }));
    return area;
  }
  function row(...children) {
    const el = element('div');
    el.className = 'se100-editor-row';
    el.append(...children);
    return el;
  }
  const blankCondition = () => ({field_id:'', operator:'eq', value:'', rhs_field_id:''});
  function render() {
    const fieldOptions = [['', t('Choose a field','項目を選択')], ...fields.map(f=>[f.field_id, f.label || f.field_id])];
    const actionOptions = [['', t('Choose an action','対応を選択')], ...actions.map(a=>[a.action_id, a.label || a.action_id])];
    const operators = [['eq','='],['ne','≠'],['lt','<'],['lte','≤'],['gt','>'],['gte','≥'],
      ['exists',t('Present','記載あり')],['missing',t('Missing','記載なし')]];
    const choices = [['', t('Choose original wording','原文を選択')], ...passages.map((p,i)=>[
      String(i), `${workspace.sources.find(s=>s.source_id===p.source_id)?.name ?? ''} · ${p.locator} · ${p.quote.slice(0,140)}`
    ])];
    const field = f => row(input(t('Field key','項目キー（英数字）'), f.field_id, x=>{f.field_id=x;}),
      input(t('Field name','項目名'), f.label, x=>{f.label=x;}),
      select(t('Type','型'), [['string',t('Text','文字')],['number',t('Number','数値')],['boolean',t('True or false','真偽')]],
        f.type, x=>{f.type=x;}), remove(fields,f));
    const route = a => row(input(t('Action name','対応名'), a.label, x=>{a.label=x;}),
      select(t('Disposition','進めるか保留するか'), [['PROPOSE',t('Proceed','次へ進める')],['HOLD',t('Hold','人の確認を待つ')]],
        a.disposition, x=>{a.disposition=x;}), remove(actions,a));
    const rule = (r,index) => {
      const fieldset=element('fieldset');
      fieldset.append(element('legend', t('Rule ', '条件 ') + (index+1)));
      const conditionGroup = (conditions, title, add) => {
        if (conditions.length) fieldset.append(element('h4',title));
        for (const c of conditions) {
          const presence = c.operator === 'exists';
          const comparison = presence && isMissing(c) ? 'missing' : c.operator;
          const changeOperator = value => {
            c.operator = value === 'missing' ? 'exists' : value;
            if (c.operator === 'exists') c.value = value !== 'missing';
            render();
          };
          const comparisons = row(select(t('Field','項目'),fieldOptions,c.field_id,x=>{c.field_id=x;}),
            select(t('Operator','比較'),operators,comparison,changeOperator));
          if (!presence) comparisons.append(
            input(t('Literal value (true/false for boolean)','比較する値（真偽はtrue/false）'),c.value,x=>{c.value=x;}),
            select(t('Or compare with a field','比較先の項目'),[['',t('Use the literal value','値を使う')],...fieldOptions.slice(1)],
              c.rhs_field_id,x=>{c.rhs_field_id=x;}));
          comparisons.append(remove(conditions,c));
          fieldset.append(comparisons);
        }
        fieldset.append(button(add,()=>{conditions.push(blankCondition());render();}));
      };
      conditionGroup(r.when.all,t('All conditions must match','すべて満たす条件'),t('Add AND condition','すべて満たす条件を追加'));
      conditionGroup(r.when.any,t('At least one condition must match','いずれかを満たす条件'),t('Add OR condition','いずれかを満たす条件を追加'));
      for (let i=0; i<r.source_refs.length; i++) {
        const ref=r.source_refs[i];
        const choice=passages.findIndex(p=>p.source_id===ref?.source_id && p.locator===ref?.locator);
        fieldset.append(row(select(t('Supporting passage','根拠の原文'),choices,choice<0?'':String(choice),
          x=>{r.source_refs[i]=x===''?null:passages[Number(x)];}),
          button(t('Remove','削除'),()=>{r.source_refs.splice(i,1);render();})));
      }
      fieldset.append(button(t('Add supporting passage','根拠を追加'),()=>{r.source_refs.push(null);render();}),
        row(select(t('Then','次の対応'),actionOptions,r.action_id,x=>{r.action_id=x;}),
            input(t('Priority (lowest number first)','優先順位（数字が小さい順）'),r.priority,x=>{r.priority=x;}),
            remove(rules,r)));
      return fieldset;
    };
    body.replaceChildren(element('p',t('Select the exact wording for each rule. Cases without a matching rule wait for review.',
      '条件ごとに根拠の原文を選びます。適用できる条件がない案件は、人の確認を待ちます。')),
      group(t('Case facts','案件で確認する項目'),fields,field,t('Add field','項目を追加'),()=>({field_id:'field_'+crypto.randomUUID().slice(0,8),label:'',type:'string',required:false})),
      group(t('Next actions','条件を満たしたときの対応'),actions,route,t('Add action','対応を追加'),()=>({action_id:'route_'+crypto.randomUUID().slice(0,8),label:'',disposition:'PROPOSE',effects:[],terminal:true})),
      button(t('Refresh the lists below','条件欄に入力した項目・対応を反映'),render),
      group(t('Conditions and original wording','判断条件と根拠'),rules,rule,t('Add rule','条件を追加'),()=>({
        rule_id:'rule_'+crypto.randomUUID().slice(0,8),priority:rules.length+1,when:{all:[blankCondition()],any:[]},
        action_id:'',source_refs:[null],approved_by:null
      })),
      button(t('Save draft for human review','人が確認する条件案として保存'),()=>ports.action(save)));
  }
  const isMissing = condition => condition.value === false || condition.value === 'false';
  function typed(c) {
    const result={field_id:c.field_id,operator:c.operator};
    if (c.operator==='exists') return {...result,value:!isMissing(c)};
    if (c.rhs_field_id) return {...result,rhs_field_id:c.rhs_field_id};
    const kind=fields.find(f=>f.field_id===c.field_id)?.type;
    let value=c.value;
    if (kind==='number' && String(value).trim() && Number.isFinite(Number(value))) value=Number(value);
    if (kind==='boolean' && ['true','false'].includes(String(value))) value=String(value)==='true';
    return {...result,value};
  }
  async function save() {
    const valid = fields.length && actions.length && rules.length &&
      fields.every(f=>f.field_id.trim() && f.label.trim()) && actions.every(a=>a.label.trim()) &&
      rules.every(r=>r.when.all.length+r.when.any.length && r.action_id && r.source_refs.length &&
        r.source_refs.every(Boolean) && Number.isInteger(Number(r.priority)) && Number(r.priority)>=1);
    if (!valid) throw Error(t('Enter fields, actions, conditions and source passages.','項目、対応、条件、根拠の原文を入力してください。'));
    const hold=basis?.actions.find(a=>a.action_id===basis.default_action_id) ??
      {action_id:'hold_review',label:t('Hold for review','人の確認待ち'),effects:[],terminal:true,disposition:'HOLD'};
    const goal=workspace.goal || document.getElementById('goal').value.trim();
    if (!goal) throw Error(t('Enter the workflow purpose above.','画面上部で業務の目的を入力してください。'));
    const domain={
      schema_version:'1.0',version:workspace.version+1,domain_id:basis?.domain_id || 'workflow_'+crypto.randomUUID().replaceAll('-',''),
      title:basis?.title || goal.slice(0,140),goal:goal.slice(0,2000),default_action_id:hold.action_id,
      input_fields:fields.map(f=>({...f,description:f.description || f.label})),
      state_fields:basis?.state_fields || [{field_id:'jt_case_state',label:'Status',description:'Case status',type:'string',required:false}],
      actions:[...actions.map(a=>({...a,description:a.description || a.label})),{...hold,description:hold.description || hold.label}],
      rules:rules.map(r=>({...r,approved_by:null,priority:Number(r.priority),statement:actions.find(a=>a.action_id===r.action_id)?.label || hold.label,
        when:{all:r.when.all.map(typed),any:r.when.any.map(typed)}})),
      source_hashes:Object.fromEntries(workspace.sources.map(s=>[s.source_id,s.version_hash]))
    };
    if (basis?.default_handoff) domain.default_handoff=basis.default_handoff;
    await ports.api('/domains/draft',{workspace_id:workspace.workspace_id,domain});
    panel.open=false;
    await ports.refresh();
    ports.notify(t('Draft saved. Review and approve it before using it.','条件案を保存しました。内容を確認し、承認してから案件に適用してください。'));
    document.getElementById('workflow-card')?.scrollIntoView({block:'start'});
  }
  async function start() {
    const w=workspace;
    const result=await ports.api('/workspaces/'+w.workspace_id+'/passages',null,'GET');
    if (workspace!==w) return;
    passages=result.passages;
    basis=w.draft?.base_version===w.version?w.draft.domain:w.domain;
    fields=structuredClone(basis?.input_fields || []);
    actions=structuredClone(basis?.actions.filter(a=>a.action_id!==basis.default_action_id) || []);
    rules=structuredClone(basis?.rules || []);
    render();
  }
  panel.addEventListener('toggle',()=>{
    if(panel.open && ports && !body.childElementCount) ports.action(start);
  });
  function sync(w,p) {
    ports=p;
    workspace=w;
    panel.hidden=!w.sources.length;
    document.getElementById('se100-editor-label').textContent=t('Edit workflow conditions','判断条件を入力・修正する');
    const key=JSON.stringify([w.workspace_id,w.draft?.draft_id,w.version,w.sources.map(x=>x.version_hash)]);
    if (key!==currentKey) {
      currentKey=key;
      panel.open=false;
      body.replaceChildren();
    }
  }
  return {sync};
})();
