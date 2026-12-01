'use strict';
window.JTGuidedEdit = (() => {
  const host = document.getElementById('guided-edit');
  const tr = (en,ja) => document.documentElement.lang === 'ja' ? ja : en;
  const create = (tag,text) => { const node=document.createElement(tag); if(text!==undefined)node.textContent=text; return node; };
  const item = (value,label) => { const option=create('option',label); option.value=value; return option; };
  const refKey = ref => JSON.stringify([ref.source_id,ref.version_hash,ref.locator,ref.quote]);
  let view='';
  function render(workspace,isDraft) {
    if(!isDraft || workspace.frozen){view='';host.hidden=true;host.replaceChildren();return;}
    const draft=workspace.draft, domain=draft.domain, sources=workspace.sources || [], issues=draft.input_review_issues || [];

    const key=[workspace.workspace_id,draft.draft_id,document.documentElement.lang].join('/');
    if(key===view)return;
    view=key;
    host.hidden=false;
    const details=create('details'), summary=create('summary',tr('Correct an input or comparison','入力項目と照合条件を修正する'));
    const form=create('form'), scope=create('div');
    const fieldSelect=create('select'); fieldSelect.id='guided-field';
    function labeled(parent,title,control,id) {
      if(id)control.id=id;
      const label=create('label',title);label.htmlFor=control.id; parent.append(label,control);
    }
    for(const f of domain.input_fields)fieldSelect.append(item(f.field_id,f.label));
    if(issues.length&&domain.input_fields.some(f=>f.field_id===issues[0].field_id))fieldSelect.value=issues[0].field_id;
    labeled(form,tr('Input to correct','修正する入力項目'),fieldSelect);
    function showField() {
      const f=domain.input_fields.find(v=>v.field_id===fieldSelect.value);
      const mode=create('select');mode.append(item('describe',tr('Read a value already recorded','記録された値を読み取る')));
      const matching=domain.rules.filter(r=>[...r.when.all,...r.when.any].some(c=>c.field_id===f.field_id || c.rhs_field_id===f.field_id));
      const clauses=matching.flatMap(r=>[...r.when.all,...r.when.any]).filter(c=>c.field_id===f.field_id||c.rhs_field_id===f.field_id);
      const canSplit=!workspace.dev_cases?.length&&!workspace.run_ids?.length&&f.type==='boolean'&&clauses.length&&clauses.every(c=>c.field_id===f.field_id&&['eq','ne'].includes(c.operator)&&typeof c.value==='boolean');
      if(canSplit)mode.append(item('compare',tr('Compare two values from the materials','元資料にある二つの値を照合する')));
      scope.replaceChildren();
      if(canSplit)labeled(scope,tr('How is this value obtained?','この値はどのように確かめますか'),mode,'guided-mode');
      const controls=create('div'), refsArea=create('div'), note=create('p'), save=create('button',tr('Save the correction for review','修正した条件案を保存'));
      let a,b,description,meaning;
      const error=create('p');error.setAttribute('role','alert');
      const reps=[];
      const candidates=[...matching.flatMap(r=>r.source_refs),...(draft.observations||[]).flatMap(o=>o.source_refs||[]),...(draft.input_record_refs?.[f.field_id]?[draft.input_record_refs[f.field_id]]:[])];
      for(const ref of candidates)if(ref && ref.version_hash===domain.source_hashes[ref.source_id] && !reps.some(x=>refKey(x)===refKey(ref)))reps.push(ref);
      const sourceById=new Map(sources.map(s=>[s.source_id,s]));
      const text = (initial,limit) => {const n=create('input');n.type='text';n.required=true;n.maxLength=limit;n.value=initial;return n;};
      function showMode(){
        controls.replaceChildren();
        if(mode.value==='compare'){
          controls.append(create('p',tr('Copy the names of the two recorded values. The rule compares their exact text. If either value is missing, the comparison stays unresolved.','元資料から二つの項目名を入力してください。条件は記載された文字列の一致・不一致を比較します。どちらかが不明なら、照合結果も未確定です。')));
          a=text('',180);b=text('',180);meaning=create('select');meaning.required=true;
          meaning.append(item('',tr('Choose the meaning','意味を選択')),item('equal',tr('When both values match','二つの記載が一致したとき')),item('different',tr('When both values differ','二つの記載が異なるとき')));
          labeled(controls,tr('When is the original input yes?','元の項目が「はい」になるのはどちらですか'),meaning,'guided-meaning');
          labeled(controls,tr('First source field','元資料の一つ目の項目名'),a,'guided-left');
          labeled(controls,tr('Second source field','元資料の二つ目の項目名'),b,'guided-right');
        }else{
          a=text(f.label,180);description=create('textarea');description.value=f.description;description.rows=2;description.maxLength=1200;description.required=true;
          labeled(controls,tr('Input name','項目名'),a,'guided-label');
          labeled(controls,tr('What should be read from the record?','元資料のどの記載を読み取りますか'),description,'guided-description');
        }
      }
      refsArea.append(create('h4',tr('Original evidence for the correction','修正の根拠になる原文')));
      const choices=[];
      for(const [i,ref] of reps.entries()){
        const wrap=create('div'), c=create('input');c.type='checkbox';c.checked=reps.length===1;c.id='guided-ref-'+i;choices.push(c);
        const label=create('label',(sourceById.get(ref.source_id)?.name || ref.source_id)+' · '+ref.locator);
        label.htmlFor=c.id;wrap.append(c,label);
        if(ref.quote)wrap.append(JTEvidenceText.node(ref.quote));
        refsArea.append(wrap);
      }
      const custom=create('details'), sourceSelect=create('select'), location=text('1',28), quotation=create('textarea');quotation.rows=2;quotation.maxLength=4000;location.required=false;
      custom.append(create('summary',tr('Choose another passage in a source','資料内の別の箇所を指定する')));
      sourceSelect.append(item('',tr('Choose a source','資料を選択')));
      for(const s of sources.filter(s=>['text/plain','application/pdf'].includes(s.mime)))sourceSelect.append(item(s.source_id,s.name));
      labeled(custom,tr('Source document','対象の資料'),sourceSelect,'guided-source');
      labeled(custom,tr('Line (e.g. 2 or 2-4) or PDF page','行番号（例 2、2-4）またはPDFのページ番号'),location,'guided-location');
      labeled(custom,tr('Exact quotation','元資料の文をそのまま記入'),quotation,'guided-quote');
      if(sourceSelect.options.length>1)refsArea.append(custom);
      if(!reps.length)custom.open=true;
      save.type='submit';save.id='guided-save';note.className='muted';
      note.textContent=tr('The corrected draft still requires review and approval.','保存後に、改めて条件案を確認し、承認を依頼します。');
      scope.append(controls,refsArea,error,note,save);
      mode.onchange=showMode;showMode();
      form.onsubmit=event=>{
        event.preventDefault();error.textContent='';
        const refs=reps.filter((_,i)=>choices[i].checked);
        const s=sourceById.get(sourceSelect.value);
        if(s){
          if(!quotation.value.trim()||(!s.human&&!location.value.trim())){error.textContent=tr('Enter the location and its original wording.','原文と記載箇所を入力してください。');return;}
          const ref={source_id:s.source_id,version_hash:s.version_hash,quote:quotation.value.trim(),locator:s.human?'human:1':(s.mime==='application/pdf'?'page:':'line:')+location.value.trim()};
          if(!refs.some(r=>refKey(r)===refKey(ref)))refs.push(ref);
        }
        if(refs.length<1||refs.length>2){error.textContent=tr('Choose one or two source passages.','修正を裏付ける原文を一つ、または二つ選んでください。');return;}
        const edit={kind:mode.value,field_id:f.field_id,source_refs:refs,language:document.documentElement.lang};
        if(mode.value==='compare'){edit.left_label=a.value.trim();edit.right_label=b.value.trim();edit.true_means=meaning.value;}
        else {edit.label=a.value.trim();edit.description=description.value.trim();}
        action(async()=>{
          await api('/domains/draft',{workspace_id:workspace.workspace_id,edit_draft_id:draft.draft_id,guided_edit:edit});
          await refresh();
          notify(tr('Correction saved. Review the updated conditions.','修正した条件案を保存しました。条件と根拠を確認してください。'));
        });
      };
    }
    fieldSelect.onchange=showField;if(domain.input_fields.length)showField();else details.hidden=true;
    details.append(summary,form);form.append(scope);host.replaceChildren(details,window.JTFollowupEditor.panel(workspace),window.JTDefaultHandoff.panel(workspace));
    if(workspace.version===-1&&!workspace.dev_cases?.length&&!workspace.run_ids?.length)host.append(addPanel(workspace));
  }
  function addPanel(workspace) {
    const draft=workspace.draft, details=create('details'), form=create('form');
    details.id='guided-add-input';
    details.append(create('summary',tr('Add an input from the materials','元資料にある入力項目を追加')),form);
    form.append(create('p',tr('Add a field that the case records contain. It can be read in each case. A decision changes only when an approved condition uses the field.','条件案に抜けている記録項目を追加すると、案件資料から読み取れるようになります。判断への適用には、その項目を使う条件の承認が必要です。')));
    function control(tag,id,label) {
      const n=create(tag), l=create('label',label);n.id='guided-add-'+id;l.htmlFor=n.id;n.required=true;
      form.append(l,n);return n;
    }
    const name=control('input','name',tr('Field name in the source','元資料に記載された項目名'));name.maxLength=180;
    const type=control('select','type',tr('Value type','値の種類'));type.append(item('',tr('Choose a type','選択してください')),item('boolean',tr('Yes or no','はい／いいえ')),item('number',tr('Number','数値')),item('string',tr('Text','文字列')));
    const desc=control('textarea','description',tr('What should be read from the case?','案件資料のどの記載を読み取りますか'));desc.rows=2;desc.maxLength=1200;
    const source=control('select','source',tr('Source document','対象の資料'));
    const documents=(workspace.sources||[]).filter(s=>['text/plain','application/pdf'].includes(s.mime));
    source.append(item('',tr('Choose a source','資料を選択')));
    for(const s of documents)source.append(item(s.source_id,s.name));
    if(documents.length===1)source.value=documents[0].source_id;
    const location=control('input','location',tr('Line range or PDF page','行番号（例 2、2-4）またはPDFのページ番号'));location.maxLength=28;
    function sourceChanged(){const chosen=documents.find(s=>s.source_id===source.value);location.required=!chosen?.human;location.disabled=Boolean(chosen?.human);if(chosen?.human)location.value='1';}
    source.addEventListener('change',sourceChanged);sourceChanged();
    const quote=control('textarea','quote',tr('Exact passage containing the field name','項目名が記載されている原文'));quote.rows=2;quote.maxLength=4000;
    const submit=create('button',tr('Add the input to the draft','条件案に入力項目を追加'));submit.type='submit';submit.id='guided-add-save';
    const error=create('p');error.setAttribute('role','alert');form.append(error,submit);
    if(!documents.length){error.textContent=tr('Add a text document or a task-owner explanation that names this input, then draft the conditions again.','項目名が書かれた文書または担当者の説明を資料に追加し、条件案を作り直してください。');submit.disabled=true;}
    form.onsubmit=e=>{
      e.preventDefault();error.textContent='';
      const chosen=documents.find(s=>s.source_id===source.value);
      if(!chosen||!name.value.trim()||!quote.value.includes(name.value.trim())){error.textContent=tr('Enter the field name exactly as it appears in the original passage.','引用中の項目名を、そのまま入力してください。');return;}
      const ref={source_id:chosen.source_id,version_hash:chosen.version_hash,quote:quote.value.trim(),locator:chosen.human?'human:1':(chosen.mime==='application/pdf'?'page:':'line:')+location.value.trim()};
      const edit={kind:'add',label:name.value.trim(),description:desc.value.trim(),type:type.value,source_refs:[ref],language:document.documentElement.lang};
      action(async()=>{
        await api('/domains/draft',{workspace_id:workspace.workspace_id,edit_draft_id:draft.draft_id,guided_edit:edit});
        await refresh();notify(tr('The input was added. Review the draft before approving.','条件案に入力項目を追加しました。承認前に内容を確認してください。'));
      });
    };
    return details;
  }
  function appendEvidence(holder, corrections, filename) {
    if(!corrections || !Object.keys(corrections).length)return;
    const section=create('section');
    section.append(create('h4',tr('Reviewer corrections','担当者による修正')));
    for(const edit of Object.values(corrections)){
      const row=create('details');
      if(edit.kind==='action_completion'){
        row.append(create('summary',edit.label),create('p',window.JTActionDispositions.completionText(edit.before)+' → '+window.JTActionDispositions.completionText(edit.after)));
        for(const ref of edit.source_refs)row.append(JTEvidenceText.node(ref.quote),create('p',(filename(ref)||ref.source_id)+' · '+ref.locator));
        section.append(row);continue;
      }
      if(edit.kind==='action_dispositions'){
        row.append(create('summary',tr('Action classifications','対応後の進行の分類')));
        for(const [id,value] of Object.entries(edit.after)){
          if(edit.before[id]!==value)row.append(create('p',id+' · '+window.JTActionDispositions.word(edit.before[id])+' → '+window.JTActionDispositions.word(value)));
        }
        section.append(row);continue;
      }
      if(edit.kind==='followup'){
        window.JTFollowupEditor.evidence(row,edit);
        for(const ref of edit.source_refs)row.append(JTEvidenceText.node(ref.quote),create('p',(filename(ref)||ref.source_id)+' · '+ref.locator));
        section.append(row);continue;
      }
      if(edit.kind==='add'){
        const f=edit.after[0], label=({boolean:tr('Yes or no','はい／いいえ'),number:tr('Number','数値'),string:tr('Text','文字列')})[f.type];
        row.append(create('summary',tr('Input added','入力項目を追加')+' · '+f.label+'（'+label+'）'));
      }else{
        row.append(create('summary',edit.before.label+' → '+edit.after.map(f=>f.label).join(' / ')));
        row.append(create('p',tr('Before','修正前')+'　'+edit.before.description));
      }
      for(const field of edit.after)row.append(create('p',tr('After','修正後')+'　'+field.description));
      for(const ref of edit.source_refs)row.append(JTEvidenceText.node(ref.quote),create('p',(filename(ref)||ref.source_id)+' · '+ref.locator));
      section.append(row);
    }
    holder.append(section);
  }
  return {render,appendEvidence};
})();
