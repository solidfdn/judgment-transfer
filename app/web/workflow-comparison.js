/* Read-only inspector for a comparison already verified by the workflow model. */
window.JTWorkflowComparison = (() => {
  'use strict';
  const views = new WeakMap();
  const pageSize = 15;
  const changed = new Set(['progressed','stopped','rerouted']);
  const unchanged = new Set(['same','held']);
  const bucket = row => changed.has(row.group) ? 'changed' : unchanged.has(row.group) ? 'same' : 'unverified';
  const present = value => typeof value === 'string' ? Boolean(value.trim()) : typeof value === 'number' && Number.isFinite(value);
  const shown = (value,fallback) => present(value) ? String(value) : fallback;
  function node(tag, cls, value) {
    const el=document.createElement(tag);
    if (cls) el.className=cls;
    if (value!==undefined) el.textContent=value;
    return el;
  }
  function button(cls,title,click) {
    const b=node('button',cls,title);
    b.type='button';b.addEventListener('click',click);
    return b;
  }
  function lang(view) {
    const preferred = typeof view.options.language==='function' ? view.options.language() : view.options.language;
    return preferred==='en' || preferred==='ja' ? preferred : document.documentElement.lang;
  }
  function copy(view,en,ja) {return lang(view)==='ja' ? ja : en;}
  function filters(view) {
    return {all:copy(view,'All','すべて'),changed:copy(view,'Changed','変更あり'),
      same:copy(view,'Unchanged','変更なし'),unverified:copy(view,'Unverified','照合できず')};
  }
  const states={
    progressed:['Moved off hold','保留から進行'],rerouted:['Action changed','対応を変更'],
    stopped:['Newly on hold','新たに保留'],held:['Still on hold','保留を継続'],
    same:['Same decision','同じ判断'],unverified:['Unverified','照合できず']
  };
  function stateBadge(view,row) {
    const key=Object.prototype.hasOwnProperty.call(states,row.group)?row.group:'unverified';
    const badge=node('span','wf-state',copy(view,...states[key]));
    badge.dataset.workflowState=key;
    return badge;
  }
  function actionLabel(view,action) {
    if (!action) return copy(view,'No saved decision','判断の記録なし');
    return shown(action.label, shown(action.actionId,shown(action.outcome,copy(view,'Decision label not recorded','判断名の記録なし'))));
  }
  function field(dl,label,value) {
    dl.append(node('dt','',label),node('dd','',value));
  }
  function included(view) {
    return view.model.rows.filter(row=>view.filter==='all' || bucket(row)===view.filter);
  }
  function focus(el) { if(el)el.focus({preventScroll:true}); }
  function quoteReady(c) {
    return c && present(c.quote) && present(c.locator) && (present(c.sourceId)||present(c.sourceName));
  }
  function figure(view,c) {
    const t=(en,ja)=>copy(view,en,ja);
    const fig=node('figure','wf-cite');
    const previouslyApproved=c.role==='matched' && c.isHumanExplanation===true;
    const role=c.role==='added_match' ? t('Approved explanation matched in this run','実行で一致した追加説明') :
      previouslyApproved ? t('Previously approved explanation matched in this run','実行で一致した、以前からある担当者の説明') :
      c.role==='matched' ? t('Source matched in this run','実行で一致した資料') : t('Cited source','引用資料');
    const source=shown(c.sourceName,shown(c.sourceId,t('Source name not recorded','資料名の記録なし')));
    fig.append(node('figcaption','',source+' · '+c.locator));
    const q=JTEvidenceText.node(c.quote,{language:lang(view),originalLanguage:c.language});
    fig.append(q,node('p','wf-meta',role));
    const fields=node('dl','wf-fields');
    field(fields,t('Explanation author (self-reported)','説明した担当者（申告名）'),
      shown(c.role==='added_match' || previouslyApproved ? c.explainer : null,t('Explanation author not recorded','説明者の記録なし')));
    if (present(c.sourceName)&&present(c.sourceId)&&c.sourceName!==c.sourceId) field(fields,t('Source ID','資料ID'),c.sourceId);
    fig.append(fields);
    if (!view.options.offline && typeof view.options.openSource==='function' && present(c.sourceId) && present(c.href)) {
      const notice=node('span','wf-meta');notice.setAttribute('role','status');
      const open=button('wf-action',t('Open source record','出典記録を開く'),async()=>{
        open.disabled=true;notice.textContent='';
        try {
          const result=await view.options.openSource(c);
          if(result===false)throw Error('unavailable');
        } catch {
          notice.textContent=t('The source record could not be opened.','出典記録を開けませんでした。');
        } finally {open.disabled=false;}
      });
      fig.append(open,notice);
    }
    return fig;
  }

  function recordedValue(view,value) {
    if (value===undefined || value===null) return copy(view,'Not recorded','記録なし');
    if (typeof value==='boolean') return value ? copy(view,'Yes (true)','はい（true）') : copy(view,'No (false)','いいえ（false）');
    if (typeof value==='string') return value==='' ? '""' : value;
    return typeof value==='number' ? String(value) : JSON.stringify(value);
  }

  function inputs(view,row) {
    const t=(en,ja)=>copy(view,en,ja);
    const facts=Array.isArray(row.facts)?row.facts:null;
    const conditions=Array.isArray(row.conditions)?row.conditions:[];
    const box=node('section','wf-values');
    box.append(node('h4','',t('Conditions and case values','適用条件と案件の値')));
    if (!facts?.length && !conditions.length) {
      box.append(node('p','wf-meta',t('No verified case input values are available.','照合できる案件の入力値はありません。')));
      return box;
    }
    const missing=(facts||[]).filter(f=>f.missing===true);
    const allKnown=Boolean(facts?.length && facts.every(f=>f.recorded===true));
    if (missing.length) {
      box.append(node('p','',t('Inputs recorded as missing: ','不足として記録された項目　')+
        missing.map(f=>shown(f.label,f.id)).join(t(', ','、'))));
    } else if (row.defaultHold===true && allKnown) {
      box.append(node('p','',t('All input fields have values. The run recorded the default hold without applying an individual approved rule.',
        '入力値はすべて記録されています。個別の承認条件は適用されず、既定の保留が記録されました。')));
    } else if (row.defaultHold===true) {
      box.append(node('p','wf-meta',t('The run recorded the default hold. A specific missing input cannot be verified.',
        '既定の保留が記録されています。不足と照合できる個別項目はありません。')));
    }
    const disclosure=node('details','wf-input');disclosure.open=view.factsOpen;
    disclosure.addEventListener('toggle',()=>{if(disclosure.isConnected && view.selected===row.id)view.factsOpen=disclosure.open;});
    disclosure.append(node('summary','',conditions.length ?
      t('Inspect the applied rule and case inputs','適用された条件と入力値を見る') :
      t('Inspect saved case inputs','案件に記録された入力値を見る')));
    const grouped=new Map();
    for(const condition of conditions) {
      const key=JSON.stringify([condition.ruleId,condition.mode]);
      if(!grouped.has(key))grouped.set(key,[]);
      grouped.get(key).push(condition);
    }
    for(const group of grouped.values()) {
      const rule=group[0];
      const mode=rule.mode==='all'?t('all conditions','すべての条件'):
        rule.mode==='any'?t('any of these conditions','いずれかの条件'):String(rule.mode||'');
      disclosure.append(node('p','wf-rule-name',t('Approved rule ','承認条件　')+rule.ruleId+' · '+mode));
      const table=node('table','wf-table wf-value-table'), head=node('thead'), cols=node('tr'), body=node('tbody');
      const captions=[t('Input field','入力項目'),t('Case value','案件の値'),t('Operator','比較方法'),t('Rule value','条件の値')];
      for(const title of captions){const cell=node('th','',title);cell.scope='col';cols.append(cell);}
      head.append(cols);table.append(head,body);
      for(const c of group) {
        const r=node('tr'), name=node('th','',shown(c.label,c.fieldId));name.scope='row';r.append(name);
        const operators={eq:t('equals','等しい'),ne:t('does not equal','等しくない'),neq:t('does not equal','等しくない'),
          gt:t('greater than','より大きい'),gte:t('at least','以上'),lt:t('less than','より小さい'),lte:t('at most','以下')};
        const target=(present(c.rhsFieldId)?shown(c.rhsLabel,c.rhsFieldId)+' · ':'')+recordedValue(view,c.expected);
        const columnValues=[recordedValue(view,c.observed),shown(operators[c.operator],c.operator),target];
        columnValues.forEach((val,i)=>{const cell=node('td');cell.append(node('span','wf-mobile-label',captions[i+1]),node('span','',val));r.append(cell);});
        body.append(r);
      }
      disclosure.append(table);
    }
    if(facts?.length) {
      disclosure.append(node('p','wf-rule-name',t('Recorded inputs for this trial','この試行に記録された入力値')));
      const list=node('dl','wf-fields');
      for(const f of facts)field(list,shown(f.label,f.id),f.recorded===true?recordedValue(view,f.value):
          f.missing===true?t('Recorded as missing','不足と記録'):t('No verifiable value','確認できる値なし'));
      disclosure.append(list);
    }
    box.append(disclosure);return box;
  }

  function detail(view,row) {
    const t=(en,ja)=>copy(view,en,ja), missing=t('Not recorded','記録なし');
    const e=row.evidence||{}, approval=e.approval||{}, box=node('section','wf-detail');
    box.dataset.workflowDetail=row.id;
    box.dataset.bannerTone=Object.prototype.hasOwnProperty.call(states,row.group)?row.group:'unverified';
    const h=node('h3','wf-case-heading',shown(row.title,row.caseId));h.tabIndex=-1;h.dir='auto';
    box.append(h,stateBadge(view,row));
    const id=node('p','wf-meta',t('Case ID ','案件ID　')+row.caseId+' · '+t('Trial ','試行 ')+row.repeat);box.append(id);
    if(present(row.caseText)) {
      const input=node('details','wf-input');input.open=view.inputOpen;
      input.addEventListener('toggle',()=>{if(input.isConnected && view.selected===row.id)view.inputOpen=input.open;});
      const original=node('p','wf-input-text',row.caseText);original.dir='auto';original.lang='';
      input.append(node('summary','',t('Original case input','案件の入力原文')),original);box.append(input);
    }
    const facts=node('dl','wf-fields');
    field(facts,t('Before explanation','補足前の判断'),actionLabel(view,row.before));
    field(facts,t('After explanation','補足後の判断'),actionLabel(view,row.after));
    for(const [side,sideName] of [[row.before,t('Before','補足前')],[row.after,t('After','補足後')]]){
      if(!side)continue;
      const outcome=side.outcome==='HOLD'?t('Wait for a person','人の確認を待つ'):t('Proceed to the next step','次へ進める');
      const legacy=t('Recorded outcome; no separate classification was approved','実行時の記録。対応の分類は個別に承認されていません');
      field(facts,sideName+t(' · Can work proceed?','・対応後の進行'),outcome+(side.classification==='legacy'?' ('+legacy+')':''));
    }
    field(facts,t('Recorded action description','登録された対応の説明'),shown(row.actionDescription,missing));
    const missingFollowup=t('Not recorded in the approved follow-up fields','承認した条件の引継ぎ項目に記録なし');
    const conflict=t('The applicable instructions disagree. Confirm with the workflow owner.','適用された条件の記載が一致しません。業務責任者への確認が必要です。');
    for (const [key,label] of [['followup_step',t('Next step','次の対応')],['followup_owner',t('Responsible person or team','次の担当')]]) {
      const record=row.followup?.[key];
      const source=record?.sources?.[0];
      field(facts,label,record?.conflict?conflict:source?record.value+' ('+source.sourceName+', '+source.locator+')':missingFollowup);
    }
    const defaultCitation=Object.values(row.followup||{}).flatMap(item=>item.sources||[]).find(s=>s.role==='approved_default_followup');
    if(defaultCitation){
      const section=node('section','wf-cite');
      section.append(node('h4','',t('Source for the default-hold handoff','既定の保留で行う引継ぎの出典')),
        node('p','wf-meta',defaultCitation.sourceName+' · '+defaultCitation.locator),JTEvidenceText.node(defaultCitation.quote,{language:lang(view),originalLanguage:defaultCitation.language}));
      box.append(section);
    }
    const missingInputs=(row.facts||[]).filter(f=>f.missing===true);
    if (missingInputs.length) field(facts,t('Information to confirm','追加で確認する項目'),missingInputs.map(f=>f.label).join(t(', ','、')));
    box.append(facts,node('h4','',t('Connection to the explanation','担当者の説明との関係')));
    const cites=(Array.isArray(e.citations)?e.citations:[]).filter(quoteReady);
    const confirmed=e.status==='added_match' && cites.some(c=>c.role==='added_match');
    const matched=(e.status==='matched'||e.status==='added_match') && cites.some(c=>c.role==='matched');
    const previousExplanation=matched && cites.some(c=>c.role==='matched' && c.isHumanExplanation===true);
    box.append(node('p','',confirmed ?
      t('The saved execution matched an approved rule that cites the added explanation.','この試行で、追加説明を引用した承認済みの条件が一致しました。') :
      previousExplanation ? t('This trial matched an approved rule that cites a previously recorded explanation.','この試行で、以前からある担当者の説明を引用した承認済みの条件が一致しました。') :
      matched ? t('The execution matched a cited source. A link to an added explanation is unverified.','この試行で一致した資料があります。追加説明が関与したかは確認できません。') :
      t('The available records do not establish whether the explanation was used in this trial.','この試行で担当者の説明が使われたかは、記録から確認できません。')));
    box.append(node('h4','',t('Original passages and sources','根拠の原文と出典')));
    if (cites.length) for(const citation of cites)box.append(figure(view,citation));
    else box.append(node('p','wf-meta',t('No original passage with a verified source and location is available.','原文と出典箇所を合わせて確認できる記録がありません。')));
    if ((e.citations||[]).length>cites.length && cites.length)
      box.append(node('p','wf-meta',t('Some citations lack a passage or a source location.','他の引用には、原文または出典箇所の記録が欠けています。')));
    box.append(inputs(view,row),node('h4','',t('Approval record','承認記録')));
    const approved=node('dl','wf-fields');
    field(approved,t('Approver','承認者'),shown(approval.name,t('Approver not recorded','承認者の記録なし')));
    field(approved,t('Approved at','承認日時'),shown(approval.at,missing));
    if(present(approval.version))field(approved,t('Approved version','承認した版'),approval.version);
    box.append(approved);
    const audit=node('details','wf-audit');audit.open=view.audit;
    audit.addEventListener('toggle',()=>{if(audit.isConnected && view.selected===row.id)view.audit=audit.open;});
    audit.append(node('summary','',t('Saved run and rule references','実行・条件の記録を確認')));
    const refs=node('dl','wf-fields');
    for(const [label,val] of [[t('Before run','補足前の実行ID'),view.model.beforeRunId],[t('After run','補足後の実行ID'),view.model.afterRunId],
        [t('Before task','補足前のタスクID'),row.before?.taskId],[t('After task','補足後のタスクID'),row.after?.taskId],
        [t('Before action ID','補足前の対応ID'),row.before?.actionId],[t('After action ID','補足後の対応ID'),row.after?.actionId],
        [t('Decision trace','判定の記録ID'),e.traceId],[t('Matched rule IDs','一致した条件ID'),Array.isArray(e.ruleIds)?e.ruleIds.join(', '):null]])field(refs,label,shown(val,missing));
    audit.append(refs);box.append(audit);
    if(!view.options.offline && typeof view.options.askCase==='function' &&
        view.model.rows.filter(other=>other.caseId===row.caseId).length===1) {
      const ask=button('wf-action',t('Ask Gemini about this case','この案件についてGeminiに質問する'),()=>view.options.askCase(row.caseId,row.repeat));
      box.append(ask);
    }
    return box;
  }

  function resetSelection(view) {
    view.selected=null;
    view.audit=false;
    view.inputOpen=false;
    view.factsOpen=false;
  }

  function distribution(view,counts,amount) {
    const box=node('details','wf-distribution'), summary=node('summary','wf-distribution-control');
    const line=node('span','wf-distribution-line'), bar=node('span','wf-bar'), legend=node('ul','wf-legend');
    bar.setAttribute('aria-hidden','true');
    const label=copy(view,'Decision breakdown','状態別の内訳'), captions=[];
    for(const [key,count] of Object.entries(counts)) {
      if(!count)continue;
      const caption=copy(view,...states[key])+' '+amount(count);
      const segment=node('span','wf-segment'), swatch=node('span','wf-swatch'), item=node('li');
      segment.dataset.group=swatch.dataset.group=key;segment.dataset.count=String(count);
      segment.style.flexGrow=String(count);swatch.setAttribute('aria-hidden','true');
      bar.append(segment);item.append(swatch,document.createTextNode(caption));legend.append(item);captions.push(caption);
    }
    summary.setAttribute('aria-label',label+' — '+captions.join(copy(view,', ','、')));
    line.append(bar,node('span','wf-distribution-label',label));summary.append(line);box.append(summary,legend);
    box.open=Boolean(view.breakdownOpen);
    box.addEventListener('toggle',()=>{if(box.isConnected)view.breakdownOpen=box.open;});
    return box;
  }

  function banner(view,rows,filtered,row,hasRepeats) {
    const t=(en,ja)=>copy(view,en,ja);
    const amount=n=>t(n+' '+(hasRepeats?(n===1?'trial':'trials'):(n===1?'case':'cases')),n+(hasRepeats?'試行':'件'));
    const counts={progressed:0,rerouted:0,stopped:0,held:0,same:0,unverified:0};
    for(const item of filtered) counts[Object.prototype.hasOwnProperty.call(states,item.group)?item.group:'unverified']++;
    const held=counts.held+counts.stopped, different=counts.progressed+counts.rerouted+counts.stopped;
    let tone,title,context;
    if(row) {
      tone=Object.prototype.hasOwnProperty.call(states,row.group)?row.group:'unverified';
      title=copy(view,...states[tone]);
      const name=shown(row.title,row.caseId);
      context=t('Selected case','選択中の案件')+'　'+name+(name!==row.caseId?' · '+row.caseId:'')+
        (hasRepeats?' · '+t('Trial ','試行 ')+row.repeat:'');
    } else {
      const uniqueCases=hasRepeats?new Set(rows.map(item=>item.caseId)).size:0;
      const fullScope=hasRepeats?t(uniqueCases+(uniqueCases===1?' case':' cases')+' · '+amount(rows.length),
        uniqueCases+'案件・'+amount(rows.length)):amount(rows.length);
      context=view.filter==='all' ? t('Comparing '+fullScope,'比較対象 '+fullScope) :
        t('Filtered to '+amount(filtered.length)+' of '+rows.length,'全'+amount(rows.length)+'のうち、対象 '+amount(filtered.length));
      if(held) {
        tone=counts.stopped && !counts.held?'stopped':'held';
        title=t(amount(held)+' on hold','保留中 '+amount(held));
        if(different)context+='　·　'+t(different+' changed','判断の変更 '+amount(different));
        if(counts.unverified)context+='　·　'+t(counts.unverified+' unverified','照合できず '+amount(counts.unverified));
      } else if(counts.unverified) {
        tone='unverified';title=t(amount(counts.unverified)+' unverified','照合できず '+amount(counts.unverified));
      } else if(!filtered.length) {
        tone='same';title=t('No matching records','該当する記録なし');
      } else {
        const uniform=Object.keys(counts).find(key=>counts[key]===filtered.length);
        tone=uniform || 'mixed';
        if(uniform)title=t(amount(filtered.length)+' · '+states[uniform][0],states[uniform][1]+' '+amount(filtered.length));
        else title=t(amount(different)+' with a changed decision','判断の変更 '+amount(different));
      }
    }
    const box=node('section','wf-overview'), copyBlock=node('div','wf-banner-copy');
    const h=node('h3','wf-banner-title',title);
    h.tabIndex=-1;box.dataset.bannerTone=tone;box.dataset.scope=row?'selection':'overview';
    copyBlock.append(h,node('p','wf-total',context));box.append(copyBlock);
    if(row) {
      const back=button('wf-reset',t('Show list summary','一覧の集計に戻す'),()=>{
        resetSelection(view);paint(view);focus(view.host.querySelector('.wf-banner-title'));
      });
      box.append(back);
    }
    if(!row && filtered.length>1)box.append(distribution(view,counts,amount));
    return box;
  }

  function paint(view) {
    const {model,host}=view,t=(en,ja)=>copy(view,en,ja), labels=filters(view);
    const previousBreakdown=host.querySelector('.wf-distribution');
    if(previousBreakdown)view.breakdownOpen=previousBreakdown.open;
    const previous=host.querySelector('.wf-detail');
    if(previous && previous.dataset.workflowDetail===view.selected) {
      view.audit=Boolean(previous.querySelector('details.wf-audit')?.open);
      view.inputOpen=Boolean(previous.querySelector('.wf-input-text')?.parentElement.open);
      view.factsOpen=Boolean(previous.querySelector('.wf-values details')?.open);
    }
    const rows=model.rows, cases=new Set(rows.map(row=>row.caseId)).size, hasRepeats=cases!==rows.length;
    const filtered=included(view), pages=Math.max(1,Math.ceil(filtered.length/pageSize));
    view.page=Math.min(view.page,pages-1);
    const first=view.page*pageSize, pageRows=filtered.slice(first,first+pageSize);
    const head=node('div','wf-head'), title=node('h2','wf-title',shown(model.title,t('Saved workflow comparison','保存した業務の比較')));
    title.dir='auto';head.append(title,node('span','wf-meta',t('Saved decisions before and after the explanation','説明の補足前後に保存された判断')));
    const row=pageRows.find(item=>item.id===view.selected);
    const summary=banner(view,rows,filtered,row,hasRepeats);
    const filterBar=node('div','wf-filters');filterBar.setAttribute('role','group');filterBar.setAttribute('aria-label',t('Filter saved decisions','判断の変化で絞り込む'));
    const totals={all:rows.length,changed:0,same:0,unverified:0};
    for(const row of rows)totals[bucket(row)]++;
    for(const [key,label] of Object.entries(labels)) {
      if(key==='unverified' && !totals.unverified)continue;
      const text=label+' '+totals[key]+(hasRepeats ? t(' trials','試行') : t('','件'));
      const b=button('wf-filter',text,()=>{if(view.filter!==key)resetSelection(view);view.filter=key;view.page=0;paint(view);focus(host.querySelector('.wf-filter[aria-pressed="true"]'));});
      b.dataset.workflowFilter=key;b.setAttribute('aria-pressed',String(key===view.filter));filterBar.append(b);
    }
    const breakdown=summary.querySelector('.wf-distribution');
    summary.insertBefore(filterBar,breakdown);
    const panel=node('section','wf-panel'), count=node('p','wf-count');
    count.setAttribute('role','status');
    count.textContent=filtered.length ? t('Showing '+(first+1)+'–'+(first+pageRows.length)+' of '+filtered.length+' '+(hasRepeats?'trials':'cases'),
      '該当'+filtered.length+(hasRepeats?'試行':'件')+'のうち '+(first+1)+'〜'+(first+pageRows.length)+' を表示') :
      t('No matching cases.','該当する案件はありません。');
    panel.append(count);
    const showNext=rows.some(r=>present(r.nextAction));
    const table=node('table','wf-table'),thead=node('thead'),header=node('tr'),tbody=node('tbody');
    table.setAttribute('aria-label',t('Saved decisions by case and trial','案件・試行ごとの判断'));
    const columns=[t('Case','案件'),t('Before','補足前'),t('After','補足後'),t('Change','判断の変化')];
    if(showNext)columns.push(t('Next action','次の対応'));
    for(const column of columns){const th=node('th','',column);th.scope='col';header.append(th);}
    thead.append(header);table.append(thead,tbody);
    for(const row of pageRows) {
      const tr=node('tr');tr.setAttribute('aria-current',String(view.selected===row.id));
      const rowHead=node('th');rowHead.scope='row';
      const title=shown(row.title,row.caseId);
      const open=button('wf-record',title,()=>{
        if(view.selected!==row.id){view.audit=false;view.inputOpen=false;view.factsOpen=false;}
        view.selected=row.id;paint(view);
        focus(host.querySelector('.wf-case-heading'));
        host.querySelector('.wf-overview')?.scrollIntoView({block:'start'});
      });
      open.setAttribute('aria-label',t('Evidence for '+title+' · '+row.caseId+' · trial '+row.repeat,title+'の判断根拠を読む ・ '+row.caseId+' ・ 試行'+row.repeat));
      open.dataset.workflowRow=row.id;open.dir='auto';
      open.textContent='';open.append(node('span','wf-record-label',title));rowHead.append(open);
      rowHead.append(node('small','wf-row-id', (title!==row.caseId?row.caseId+' · ':'')+t('Trial ','試行 ')+row.repeat));tr.append(rowHead);
      const values=[actionLabel(view,row.before),actionLabel(view,row.after),stateBadge(view,row)];
      if(showNext)values.push(shown(row.nextAction,t('Not recorded','記録なし')));
      values.forEach((value,i)=>{
        const cell=node('td');cell.append(node('span','wf-mobile-label',columns[i+1]),i===2?value:node('span','',value));tr.append(cell);
      });
      tbody.append(tr);
    }
    if(pageRows.length)panel.append(table);
    if(pages>1) {
      const pager=node('div','wf-pages');
      for(const [name,offset,disabled] of [[t('Previous','前のページ'),-1,view.page===0],[t('Next','次のページ'),1,view.page===pages-1]]) {
        const b=button('wf-action',name,()=>{resetSelection(view);view.page+=offset;paint(view);focus(host.querySelector('.wf-pages button:not(:disabled)'));});
        b.disabled=disabled;pager.append(b);
      }
      panel.append(pager);
    }
    host.textContent='';host.append(head,summary);
    if(row)host.append(detail(view,row));
    host.append(panel);
  }

  function clear(host) {
    views.delete(host);host.textContent='';host.removeAttribute('data-jt-workflow-comparison');host.hidden=true;
  }
  function mount(host,model,options={}) {
    if (!host) return null;
    if (!model || !Array.isArray(model.rows) || !model.rows.length) {clear(host);return null;}
    const key=JSON.stringify([model.workspaceId,model.beforeRunId,model.afterRunId]);
    let view=views.get(host);
    if (!view || view.key!==key) view={key,host,selected:null,filter:'all',page:0,audit:false,inputOpen:false,factsOpen:false};
    view.model=model;view.options=options;
    if (view.selected && !model.rows.some(r=>r.id===view.selected)) {view.selected=null;view.audit=false;view.inputOpen=false;view.factsOpen=false;}
    views.set(host,view);host.setAttribute('data-jt-workflow-comparison','');host.hidden=false;paint(view);
    return {relabel(){if(views.get(host)===view)paint(view);}};
  }
  document.addEventListener('jt-language-change',()=>{
    for(const host of document.querySelectorAll('[data-jt-workflow-comparison]')) {
      const v=views.get(host);
      if(v) {if(typeof v.options.language==='string')v.options={...v.options,language:document.documentElement.lang};paint(v);}
    }
  });
  return {mount,clear};
})();
