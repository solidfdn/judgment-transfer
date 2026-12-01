/* A read-only index of paired development cases from the saved expense comparison. */
window.JTRecordedCases = (() => {
  const node = (tag, className, text) => {
    const el = document.createElement(tag);
    if (className) el.className = className;
    if (text != null) el.textContent = text;
    return el;
  };
  const copy = (en, ja) => document.documentElement.lang === 'ja' ? ja : en;
  const groups = {
    changed: ['Changed decision','判断が変化'],
    held: ['Still on hold','引き続き保留'],
    complete: ['Remained complete','完了を維持'],
    other: ['Other unchanged','その他の判断を維持']
  };
  const translatedTitles = new Map([
    ['Company-addressed receipt','会社宛ての領収書'],
    ['Employee-addressed receipt','本人宛ての領収書'],
    ['No receipt attached','領収書の添付なし'],
    ['Employee payment missing','本人の支払いを示す記載がない申請'],
    ['Stay extended','宿泊日程を延長した申請']
  ]);
  function decision(value) {
    if (['ready_for_approval','ready_for_business_approval'].includes(value)) return 'complete';
    if (['hold','hold_case'].includes(value)) return 'held';
    return value;
  }
  function label(value) {
    if (value === 'complete') return copy('Document check complete','書類確認完了');
    if (value === 'held') return copy('On hold','保留');
    if (value === 'return_for_correction') return copy('Return for correction','修正のため差し戻し');
    return value;
  }
  const textValue = v => typeof v === 'string' && Boolean(v.trim());
  function pairs(evidence) {
    if (evidence?.scenario_id !== 'PERSONAL_RECEIPT_139' || evidence.kind !== 'RECORDED_LIVE_EXECUTION' ||
        !textValue(evidence.source_hash) || !textValue(evidence.baseline_run_id) || !textValue(evidence.after_run_id) ||
        !Array.isArray(evidence.cases)) return [];
    const cases = evidence.cases.filter(c => c?.split === 'dev');
    if (!cases.every(c => textValue(c.id) && textValue(c.before) && textValue(c.after) &&
        textValue(c.facts?.claimant_name) && ((textValue(c.trace_id) && c.run_id === evidence.after_run_id) ||
          (c.replay?.kind === 'BOOKING_CONFIRMATION_ONLY' && textValue(c.replay.case_hash)))) ||
        new Set(cases.map(c => c.id)).size !== cases.length) return [];
    const paired = cases.map(c => {
      const before = decision(c.before), after = decision(c.after);
      const group = before !== after ? 'changed' : (after === 'held' || after === 'complete') ? after : 'other';
      return {id:c.id,name:c.facts.claimant_name,title:c.title||'',before,after,group,record:c};
    });
    return paired.filter(r=>r.group==='changed').concat(paired.filter(r=>r.group!=='changed'));
  }
  function mount(host, evidence, {open}) {
    const rows = pairs(evidence);
    host.setAttribute('data-jt-recorded-cases','');
    const counts = new Map(Object.keys(groups).map(k => [k,rows.filter(r => r.group===k).length]).filter(([,n])=>n));
    let selected = '';
    function filter(next) {
      selected = next === selected ? '' : next;
      relabel();
      const button = [...host.querySelectorAll('[data-jt-outcome]')].find(b=>b.dataset.jtOutcome===next);
      (button || host.querySelector('.jt-roster-show-all'))?.focus({preventScroll:true});
    }
    function relabel() {
      host.textContent = '';
      host.hidden = !rows.length;
      if (host.hidden) return;
      const summary=node('header','jt-roster-summary'), total=node('div','jt-roster-total');
      summary.dataset.bannerState = selected || (counts.has('held') ? 'held' :
        counts.has('changed') ? 'changed' : counts.has('complete') ? 'complete' : 'other');
      total.append(node('span','jt-roster-label',copy('Claims compared','比較した案件')),
        node('strong','jt-roster-number',rows.length),node('span','jt-roster-unit',copy(rows.length===1?'claim':'claims','件')));
      const breakdown=node('div','jt-roster-breakdown');
      breakdown.append(node('p','jt-roster-label',copy('Decision changes after the owner’s explanation','担当者の説明による判断の変化')));
      const bar=node('div','jt-roster-bar');
      bar.setAttribute('aria-hidden','true');
      const legend=node('div','jt-roster-legend'); legend.setAttribute('role','group');
      legend.setAttribute('aria-label',copy('Filter claims by decision change','判断の変化で案件を絞り込む'));
      for (const [key,n] of counts) {
        const slice=node('span');slice.dataset.group=key;slice.style.flexGrow=String(n);bar.append(slice);
        const button=node('button','jt-roster-filter');
        button.type='button';button.dataset.jtOutcome=key;
        button.setAttribute('aria-pressed',String(selected===key));
        const dot=node('i');dot.dataset.group=key;dot.setAttribute('aria-hidden','true');
        button.append(dot,node('span','',copy(...groups[key])),node('b','',n));
        button.addEventListener('click',()=>filter(key));legend.append(button);
      }
      breakdown.append(bar,legend);summary.append(total,breakdown);
      const heading=node('div','jt-roster-heading');
      heading.append(node('h2','',copy('Claim decisions','案件別の判断')));
      const filtered = selected ? rows.filter(r=>r.group===selected) : rows;
      const count=node('span','jt-roster-result-count',selected ?
        copy(filtered.length+' of '+rows.length+' shown',rows.length+'件中'+filtered.length+'件を表示') : '');
      count.setAttribute('role','status');heading.append(count);
      if (selected) {
        const all=node('button','jt-roster-show-all',copy('Show all','すべて表示'));
        all.type='button';all.onclick=()=>{
          const old=selected;selected='';relabel();
          [...host.querySelectorAll('[data-jt-outcome]')].find(b=>b.dataset.jtOutcome===old)?.focus({preventScroll:true});
        };heading.append(all);
      }
      const table=node('table','jt-roster-table');
      table.setAttribute('role','table');
      table.setAttribute('aria-label',copy('Each claim before and after the explanation','担当者の説明を加える前後の案件別の判断'));
      const head=node('thead'), header=node('tr');
      const beforeLabel=copy('Initial decision','当初の判定'), afterLabel=copy('Decision after clarification','補足後の判定');
      for (const title of [copy('Claim and evidence','案件・判断の根拠'),beforeLabel,afterLabel,copy('Next action','次の対応')]) {
        const th=node('th','',title);th.scope='col';header.append(th);
      }
      head.append(header);table.append(head);
      const body=node('tbody');
      for (const r of filtered) {
        const row=node('tr');row.dataset.group=r.group;
        const person=node('th','jt-roster-person');person.scope='row';
        const link=node('button','jt-roster-open',r.name);
        link.type='button';link.dataset.jtRecordId=r.id;
        link.setAttribute('aria-label',copy('Read the original evidence for '+r.name,r.name+'の判断根拠の原文を読む'));
        link.addEventListener('click',()=>{
          if (open(r.id)===false) count.textContent=copy('The original evidence for this claim is unavailable.', 'この案件の根拠原文を確認できません。');
        });
        person.append(link);
        if(r.title)person.append(node('small','',copy(r.title,translatedTitles.get(r.title)||r.title)));
        row.append(person);
        for(const [column,value,caption] of [['before',r.before,beforeLabel],['after',r.after,afterLabel]]){
          const cell=node('td','jt-roster-'+column);
          const mobile=node('span','jt-roster-mobile-label',caption);mobile.setAttribute('aria-hidden','true');
          cell.append(mobile,node('span','jt-roster-value',label(value)));row.append(cell);
        }
        const next = window.JTExpenseComparison.nextAction(r.record);
        const nextCell=node('td','jt-roster-next');
        const caption=node('span','jt-roster-mobile-label',copy('Next action','次の対応'));
        caption.setAttribute('aria-hidden','true');
        nextCell.append(caption,node('span','',next));row.append(nextCell);
        body.append(row);
      }
      table.append(body);
      const panel=node('div','jt-roster-panel');
      panel.append(heading,table);host.append(summary,panel);
    }
    relabel();
    return {relabel,reset(){selected='';relabel();}};
  }
  return {mount};
})();

// The product exposes this index only within the native recorded-example disclosure.
document.addEventListener('DOMContentLoaded', () => {
  const host = document.getElementById('expense-claim-overview');
  if (!host) return;
  const panel = document.getElementById('expense-comparison');
  const detail = document.getElementById('recorded-expense-cases');
  const evidence = window.JT_DEMO_EVIDENCE, viewer = window.JTExpenseComparison;
  const roster = window.JTRecordedCases.mount(host, evidence, {
    open(caseId) {
      if (!viewer || !detail || !panel.open) return false;
      if (!detail.hasAttribute('data-jt-expense-view')) viewer.render(detail, evidence);
      return viewer.openEvidence(detail, caseId, 'citations');
    }
  });
  const tools = document.getElementById('expense-record-tools');
  const title = document.getElementById('expense-record-title');
  function localizeProduct() {
    const ja = document.documentElement.lang === 'ja';
    title.textContent = ja ? '出張経費の書類確認' : 'Travel expense document check';
    tools.querySelector('summary').textContent = evidence?.archive_origin === 'GOOGLE_CLOUD'
      ? (ja ? '案件の詳細と判断についての質問' : 'Claim details and questions')
      : (ja ? '案件の詳細・Geminiに質問' : 'Claim details and questions for Gemini');
  }
  localizeProduct();
  document.addEventListener('jt-language-change', () => {localizeProduct();roster.relabel();});
  panel.addEventListener('jt-show-recorded-claims', () => {tools.open=false;roster.reset();});
  panel.addEventListener('toggle', () => {if (!panel.open) tools.open=false;});
  window.addEventListener('hashchange', () => {
    if (location.hash==='#expense-comparison') tools.open=false;
  });
});
