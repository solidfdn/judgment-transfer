'use strict';
function questionCopy(literal) { return globalThis.JTLocale?.copy(literal) ?? literal; }
function questionCopyTemplate(parts,...values) { return parts.reduce((result,part,i)=>result+questionCopy(part)+(i<values.length?String(values[i]):''),''); }

// Questions read the selected run snapshot. No requests, model calls or workspace writes.
globalThis.JTResultQuestions = (() => {
  const english = {
    held: /^(?:(?:how many|which|what) (?:of the |of these |of my )?(?:cases? |claims? |requests? |invoices? |are |were |remain |stayed |is |was )*(?:on hold|held)|(?:show|list) (?:the )?(?:held cases|cases on hold))$/i,
    changed: /^(?:what (?:has )?changed|which cases changed|show changes)(?: (?:with|after) (?:the )?(?:approved guidance|explanation))?$/i,
    progressed: /^(?:which cases (?:moved off hold|can now proceed|could proceed|proceeded)|what moved off hold)$/i,
    whyHeld: /^why (?:was|is|did) (.+?) (?:held|on hold|stay on hold)$/i,
    why: /^(?:why (?:was|is) (.+?) (?:handled this way|routed this way)|(?:why|reason for) (.+))$/i,
    next: /^(?:what(?:'s| is)? (?:the )?next(?: (?:step|action))? for (.+?)|who (?:acts|handles it) next for (.+))$/i
  };
  const japanese = {
    held: /^(?:どの案件(?:が|は)(?:保留|止まっている)(?:ですか)?|(?:保留|保留中)(?:の案件)?(?:は|が)(?:何件|どれ)(?:ですか)?|何件(?:が|を)?保留(?:ですか)?|保留(?:の案件)?(?:一覧|を教えて))$/,
    changed: /^(?:何が(?:どう)?変わった|どの案件(?:の対応)?が変わった|変更点は|何が変更された)(?:の|のですか|か)?$/,
    progressed: /^(?:どの案件が進んだ|保留が(?:解けた|解除された)案件は(?:どれ)?|進めるようになった案件は)(?:の|のですか|か)?$/,
    whyHeld: /^(?:(.+?)(?:が|は)なぜ保留(?:なの|ですか|か)?|なぜ(.+?)(?:が|は)保留(?:なの|ですか|か)?|(.+?)(?:が|は)保留(?:になった理由は|なのはなぜ))$/,
    why: /^(.+?)(?:の(?:判定)?理由(?:は|を教えて)?|をそう判断した理由は)$/,
    next: /^(.+?)(?:の|は)(?:次の(?:対応|担当者?|行動)|次に誰が対応)(?:は|ですか|を教えて)?$/
  };
  const normalize = value => String(value || '').normalize('NFKC').trim().toLowerCase();
  function intent(question) {
    const q = normalize(question).replace(/[？?。.!！]+$/u, '').trim();
    const ja = /[ぁ-んァ-ン一-龯]/u.test(q);
    for (const [key, expression] of Object.entries(ja ? japanese : english)) {
      const match = q.match(expression);
      if (match) return {key, selector: match.slice(1).find(Boolean), ja};
    }
    return {key:'help', ja};
  }
  function recordStatus(task) {
    if (task?.status !== 'COMPLETED' || !task.receipt_ids?.length || !task.decision?.action_id) return null;
    return ['HOLD','PROPOSE'].includes(task.decision.outcome) ? task.decision.outcome : null;
  }
  function archivedPair(a, b) {
    if (!a || !b || !a.metrics?.complete || !b.metrics?.complete || a.metrics.stale || b.metrics.stale) return false;
    const x = a.run, y = b.run;
    return x.arm === 'A_SOURCE_ONLY' && y.arm === 'C_JT_RULES' && x.domain.version < y.domain.version &&
      x.domain.domain_id === y.domain.domain_id && x.mode === 'LIVE' && x.split === 'holdout' &&
      ['workspace_id','mode','split','dataset_hash','code_hash','repeats'].every(k => x[k] != null && x[k] === y[k]) &&
      JSON.stringify(x.case_ids) === JSON.stringify(y.case_ids) &&
      JSON.stringify(x.model_settings) === JSON.stringify(y.model_settings) &&
      Object.keys(x.domain.source_hashes || {}).length > 0 &&
      Object.entries(x.domain.source_hashes).every(([k,v]) => y.source_hashes?.[k] === v);
  }
  function records(view, options) {
    const run = view.run;
    const traces = new Map((view.traces || []).map(t => [t.trace_id,t]));
    const pairs = options.before && new Map(options.before.tasks.map(t => [JSON.stringify([t.case_id,t.repeat]),t]));
    const rows = view.tasks.map((task,index) => {
      const num = run.case_ids.indexOf(task.case_id) + 1;
      const input = traces.get(task.trace_ids?.at(-1))?.payload?.case;
      const facts = task.recorded_facts || (input?.case_id === task.case_id ? input.facts : {}) || {};
      const names = Object.entries(facts).filter(([k,v]) => /(?:^|_)(?:name|title)$/i.test(k) && typeof v === 'string' && v.trim()).map(([,v]) => normalize(v));
      const previous = pairs?.get(JSON.stringify([task.case_id,task.repeat]));
      const now = recordStatus(task), old = recordStatus(previous);
      return {index, task, num, names, previous, now, old, changed:!!(now && old && (now !== old || task.decision.action_id !== previous.decision.action_id)),
        progressed:old === 'HOLD' && now === 'PROPOSE', outcome:options.outcomes?.[index]};
    });
    return options.repeat == null ? rows : rows.filter(row => row.task.repeat === options.repeat);
  }
  function matches(reference, rows) {
    const key = normalize(reference).replace(/さん$/u,'');
    const n = key.match(/^(?:case\s*#?\s*|案件\s*#?\s*|第)?(\d+)(?:件目)?$/i);
    if (n) return rows.filter(r => r.num === Number(n[1]));
    const exact = rows.filter(r => normalize(r.task.case_id) === key);
    return exact.length ? exact : rows.filter(r => r.names.includes(key));
  }
  function answer(question, context) {
    const {key,selector} = intent(question), {rows,before} = context;
    const ja = document.documentElement.lang === 'ja';
    const tr = (en,jp) => ja ? jp : en;
    const unique = a => new Set(a.map(r => r.task.case_id)).size;
    const examples = tr('Ask about holds, changes, or a specific case. For example: “What changed?” or “Why was Case 2 held?”',
      'この検証の保留、変更、個別案件の理由・次の対応を確認できます。例「どの案件が保留？」「2件目の理由は？」');
    if (key === 'help') return {ja,text:examples,items:[]};
    if (['why','whyHeld','next'].includes(key)) {
      const items = matches(selector, rows);
      if (unique(items) !== 1) return {ja,text:tr('Identify one case by its number or exact case ID.','案件を一つ特定できません。案件番号か正確な案件IDを指定してください。'),items:[]};
      return {ja,detail:key,text:tr('Recorded decisions for this case.','この案件で記録された判断です。'),items};
    }
    const paired = key !== 'held';
    if (paired && !before) return {ja,text:tr('No verified before-and-after pair is available for this test.','この検証には照合済みの変更前後の組がありません。'),items:[]};
    const items = rows.filter(r => key === 'held' ? r.now === 'HOLD' : r[key]);
    const unknown = rows.filter(r => !r.now || (paired && !r.old)).length;
    const unit = tr('cases','件');
    const term = key === 'held' ? tr('on hold','保留') : key === 'progressed' ? tr('moved off hold','保留を解除') : tr('with a different recorded action','記録上の対応が変化');
    let text = ja ? `${unique(rows)}案件のうち${unique(items)}${unit}で${term}。対象の実行記録は${items.length}件です。` :
      `${unique(items)} of ${unique(rows)} ${unit} ${term} (${items.length} matching attempts).`;
    if (unknown) text += tr(` ${unknown} attempts lack a verified ${paired ? 'pair of decisions' : 'decision'}.`,` 判定${paired?'の前後を':''}未確認の実行が${unknown}件あります。`);
    return {ja,text,items};
  }
  function node(tag,text) { const el=document.createElement(tag); if(text!=null)el.textContent=text;return el; }
  function mount(host, view, options) {
    if (!host || !view?.run || !Array.isArray(view.tasks)) return;
    const {run} = view, rows=records(view,options), context={rows,before:options.before};
    const panel=node('details');panel.className='result-questions card';
    panel.append(node('summary',questionCopy('Ask about this test / この検証結果に質問')));
    const form=node('form'), field=node('input'), label=node('label',questionCopy('Your question / 質問')), submit=node('button',questionCopy('Ask / 確認する'));
    field.type='text';field.maxLength=200;field.required=true;field.id='jt-result-question';field.autocomplete='off';label.htmlFor=field.id;submit.type='submit';
    form.append(label,field,submit);panel.append(form);
    const presets=node('div');presets.className='row';
    const prompts = document.documentElement.lang === 'ja'
      ? ['保留は何件？','何が変わった？','2件目の理由は？']
      : ['How many are on hold?','What changed?','Why was Case 2 held?'];
    for(const q of options.prompts || prompts){
      const b=node('button',q);b.type='button';b.className='secondary';b.onclick=()=>{field.value=q;render(q);};presets.append(b);
    }
    const output=node('div');output.setAttribute('aria-live','polite');panel.append(presets,output);host.prepend(panel);
    function render(q) {
      const result=answer(q,context),tr=(en,ja)=>result.ja?ja:en;
      const mode=options.archived ? tr('Archived evaluation','過去の公開評価') : options.imported ? tr('Imported result','取り込んだ結果') : tr('Workspace test','ワークスペースの検証');
      const arms = {A_SOURCE_ONLY:'当初の手順のみ',B_TEXT_ADDED:'担当者の説明を追加',C_JT_RULES:'承認条件での実行'};
      const protocol=run.execution_protocol==='APPROVED_RULE_ENGINE_V1'?tr('approved-rule execution','承認条件での実行') :
        result.ja ? arms[run.arm] || run.arm : run.arm;
      output.replaceChildren(node('p',result.text));
      const scope=node('p');scope.className='muted';
      scope.textContent=[mode,run.mode==='MOCK'?tr('Simulation','模擬実行'):run.mode==='LIVE'?tr('Live run','実稼働での検証'):run.mode,protocol,options.title || run.domain.title,
        `v${run.domain.version ?? '?'}`,run.created_at || tr('start time unavailable','開始時点の記録なし'),run.run_id,
        options.repeat==null?'':tr('Attempt ','試行 ')+options.repeat].filter(Boolean).join(' · ');
      output.append(scope);
      if(options.before && ['changed','progressed'].includes(intent(q).key))output.append(node('p',tr('Compared with ','比較元 ')+options.before.run.run_id+' · v'+options.before.run.domain.version));
      if(view.metrics?.stale)output.append(node('p',tr('Materials have changed since this test.','この検証後に資料が変わっています。')));
      const list=node('ul');if(result.items.length)output.append(list);
      for(const row of result.items){
        const {task}=row,li=node('li'),b=node('button');b.type='button';b.className='secondary';
        b.textContent=tr(questionCopy('Case '),'案件 ')+row.num+' · '+task.case_id+(run.repeats>1?' · '+tr('attempt ','試行 ')+task.repeat:'');
        b.onclick=()=>options.open(row);li.append(b);list.append(li);
        if(!result.detail)continue;
        if(!row.now){li.append(node('p',tr('This attempt has no verified decision.','この試行の判定は未確認です。')));continue;}
        if(result.detail==='whyHeld'&&row.now!=='HOLD')li.append(node('p',tr('This case was not held.','この案件の記録は保留ではありません。')));
        const description=run.domain.actions?.find(a=>a.action_id===task.decision.action_id);
        const display=options.recordedText?.(task,result.ja);
        li.append(node('p',tr(questionCopy('Recorded action: '),'記録された対応：')+(display?.label || description?.label || task.decision.action_id)));
        const next=display?.next || row.outcome?.next || description?.description;
        const reason=display?.reason || row.outcome?.reason || task.decision?.explanation;
        const item=result.detail==='next'?next:reason;
        li.append(node('p',item||tr('No detail was recorded.','この情報は記録されていません。')));
        const citedRules=run.arm==='C_JT_RULES' ? (run.domain.rules||[]).filter(rule=>
          rule.approved_by && task.decision.rule_ids?.includes(rule.rule_id)) : [];
        for(const rule of citedRules){
          const guidance=result.ja && options.translatePassage?.(rule.statement);
          li.append(node('p',tr('Approved rule · ','承認済み条件 · ')+rule.rule_id),
            JTEvidenceText.node(rule.statement,{language:result.ja?'ja':'en',tag:'p',translation:guidance}));
        }
        const passages=[...(task.decision.source_refs||[]),...citedRules.flatMap(rule=>rule.source_refs||[])];
        const uniqueRefs=new Map();
        for(const ref of passages){
          if(ref.quote && ref.version_hash && run.source_hashes?.[ref.source_id]===ref.version_hash){
            uniqueRefs.set(JSON.stringify([ref.source_id,ref.version_hash,ref.locator,ref.quote]),ref);
          }
        }
        const refs=[...uniqueRefs.values()];
        if(!refs.length)li.append(node('p',tr('No version-matched source passage was recorded.','版を照合できる出典は記録されていません。')));
        for(const ref of refs){
          const source=(view.source_metadata || run.evidence_sources_snapshot || []).find(s=>s.source_id===ref.source_id&&s.version_hash===ref.version_hash);
          const translated=result.ja && options.translatePassage?.(ref.quote);
          li.append(JTEvidenceText.node(ref.quote,{language:result.ja?'ja':'en',translation:translated}),
            node('small',(source?.name||ref.source_id)+' · '+ref.locator+' · '+ref.version_hash));
          const player=window.JTVideoCites?.button(ref,source,{workspaceId:run.workspace_id,approvalVersion:run.domain.version});
          if(player)li.append(player);
        }
        li.append(node('p',tr('Receipt: ','実行記録：')+task.receipt_ids.join(', ')));
      }
    }
    form.onsubmit=e=>{e.preventDefault();render(field.value);};
    return panel;
  }
  return Object.freeze({mount,intent,records,answer,archivedPair});
})();
