'use strict';
function freshCopy(literal) { return globalThis.JTLocale?.copy(literal) ?? literal; }
function freshCopyTemplate(parts,...values) { return parts.reduce((result,part,i)=>result+freshCopy(part)+(i<values.length?String(values[i]):''),''); }


window.JTFreshChecks = (() => {
  const $ = id => document.getElementById(id);
  let workspaceKey = '';
  let checks = [], limit = 20, selected = null;
  let filter = '', sequence = 0, loading = false, posting = false;
  let retry = null;

  const comparisonLabels = () => ({
    matched: freshCopy('Matches your judgment'),
    unexpected_proceed: freshCopy('Proceeded when you expected a hold'),
    unnecessary_hold: freshCopy('Held when you expected it to proceed'),
    different_action: freshCopy('Selected a different action')
  });
  const language = (en, ja) => document.documentElement.lang === 'ja' ? ja : en;
  const path = () => '/workspaces/' + encodeURIComponent(ws.workspace_id) + '/fresh-checks';
  const available = () => Boolean(ws?.domain && !recorded);
  const writable = () => available() && !ws.frozen && ws.status === 'READY';
  const esc = value => escapeText(value);
  const changed = (oldKey) => oldKey !== workspaceKey;

  function status(message, error = false) {
    $('fresh-status').textContent = message;
    $('fresh-status').classList.toggle('error', error);
  }

  function controls(fields, group) {
    return fields.map((field, index) => {
      const id = 'fresh-' + group + '-' + index;
      const label = JTUiCopy.field(ws.domain, field.field_id);
      const snippet = label.description ? '<small id="' + id + '-help">' + esc(label.description) + '</small>' : '';
      const attributes = 'id="' + id + '" data-field-id="' + esc(field.field_id) + '"' +
        (snippet ? ' aria-describedby="' + id + '-help"' : '');
      const control = field.type === 'boolean'
        ? '<select ' + attributes + freshCopy('><option value="">Not supplied</option><option value="true">Yes</option><option value="false">No</option></select>')
        : '<input ' + attributes + (field.type === 'number' ? ' type="number" step="any"' : ' type="text"') + freshCopy(' placeholder="Not supplied">');
      return '<div class="fresh-field"><label for="' + id + '">' + esc(label.label) + '</label>' + control + snippet + '</div>';
    }).join('');
  }

  function readFields(fields, group) {
    return Object.fromEntries(fields.map((field, index) => {
      const raw = $('fresh-' + group + '-' + index).value.trim();
      let value = raw || null;
      if (raw && field.type === 'boolean') value = raw === 'true';
      if (raw && field.type === 'number') value = Number(raw);
      return [field.field_id, value];
    }));
  }

  function handoffInput() {
    const controls = document.querySelectorAll('#fresh-title,#fresh-facts input,#fresh-state input');
    if (![...controls].every(el => el.reportValidity())) return null;
    const title = $('fresh-title').value.trim();
    return title ? {version: ws.domain.version, title, facts: readFields(ws.domain.input_fields,'fact'),
      initial_state: readFields(ws.domain.state_fields,'state')} : null;
  }

  function acceptReturned(record) {
    ++sequence;
    loading = false;
    checks = [record,...checks.filter(c => c.check_id !== record.check_id)];
    filter = String(record.version);
    renderHistory();showResult(record);
  }

  function verdict(record) {
    if (record.comparison === 'incomplete') return language('Stopped before completion', '完了前に停止');
    return record.handoff ? window.JTHandoffOwner.copy(record.comparison) : comparisonLabels()[record.comparison] || record.comparison;
  }

  function prepareForm() {
    const domain = ws.domain;
    $('fresh-form').reset();
    $('fresh-form').querySelector('label[for="fresh-expected"]').textContent = language(
      'Which action should happen first?', 'この案件で最初に取る対応はどれですか。');
    $('fresh-facts').innerHTML = controls(domain.input_fields, 'fact');
    $('fresh-state').innerHTML = controls(domain.state_fields, 'state');
    $('fresh-starting').hidden = !domain.state_fields.length;
    $('fresh-expected').innerHTML = freshCopy('<option value="">Choose an action</option>') +
      domain.actions.map(a => '<option value="' + esc(a.action_id) + '">' +
          esc(actionDescription(domain, a.action_id)) + '</option>').join('');
  }

  function showPanels() {
    const editable = writable() && checks.length < limit;
    window.JTHandoffOwner?.sync(workspaceKey,editable && !selected && !loading && !posting,available() && !loading && !posting);
    $('fresh-form').hidden = !editable || Boolean(selected);
    $('fresh-new').hidden = !editable || !selected;
    $('fresh-result').hidden = !selected;
    $('submit-fresh').disabled = posting || loading;
    $('fresh-entry').hidden = !writable();
  }

  function sync() {
    $('fresh-tab').hidden = !available();
    $('fresh-entry').hidden = !writable();
    const key = available() ? ws.workspace_id + '/' + ws.domain.version : '';
    if (key !== workspaceKey) {
      sequence++;
      loading = posting = false;
      workspaceKey = key;
      checks = [];
      selected = retry = null;
      filter = key ? String(ws.domain.version) : '';
      $('fresh-result').replaceChildren();
      $('fresh-history').hidden = true;
      $('fresh-list').replaceChildren();
      $('fresh-form').reset();
      $('fresh-form').inert = false;
      status('');
      if (key) prepareForm();
    }
    if (!available()) {
      window.JTHandoffOwner?.sync('',false,false);
      $('fresh-form').hidden = $('fresh-new').hidden = $('fresh-result').hidden = true;
      $('fresh-caption').textContent = 'Open a workspace with approved conditions to check a case.';
      return;
    }
    $('fresh-caption').textContent = JTUiCopy.title(ws.domain) + freshCopy(' · Approval v') + ws.domain.version +
      freshCopy('. Record your expected next action before testing an unfamiliar case. This practice check leaves the actual case unchanged.');
    showPanels();
  }

  function renderHistory() {
    $('fresh-history').hidden = false;
    const versions = [...new Set([ws.domain.version, ...checks.map(c => c.version)])].sort((a,b) => b-a);
    $('fresh-version').innerHTML = versions.map(v => '<option value="' + v + '">v' + v +
      (v === ws.domain.version ? ' · current' : '') + '</option>').join('') + freshCopy('<option value="all">All versions</option>');
    $('fresh-version').value = filter;
    const visible = checks.filter(c => filter === 'all' || String(c.version) === filter);
    const matched = visible.filter(c => c.comparison === 'matched').length;
    $('fresh-count').textContent = visible.length
      ? visible.length + (visible.length === 1 ? freshCopy(' saved check') : freshCopy(' saved checks')) +
        ' · ' + matched + (visible.some(c => c.handoff) ? window.JTHandoffOwner.copy('matchedCount') : freshCopy(' matched your expected action.'))
      : freshCopy('No checks saved for this version.');
    $('fresh-list').innerHTML = visible.map(c => '<button type="button" data-fresh-id="' + esc(c.check_id) + '">' +
      '<strong>' + esc(c.title) + '</strong><span>v' + esc(c.version) + ' · ' + esc(verdict(c)) +
      '</span></button>').join('');
    showPanels();
  }

  function scopeMessage() {
    if (ws.frozen) return freshCopy('This workspace is locked. You can read the checks already saved here.');
    if (ws.status !== 'READY') return freshCopy('Review and approve the current conditions before checking another case.');
    if (checks.length >= limit) return 'All ' + limit + freshCopy(' practice checks in this workspace have been used. You can reopen each record below.');
    return '';
  }

  async function open() {
    if (!available() || loading || posting) return;
    const request = ++sequence;
    loading = true;
    showPanels();
    status(freshCopy('Loading saved checks…'));
    try {
      const data = await api(path(), null, 'GET');
      if (request !== sequence) return;
      checks = data.checks;
      limit = data.limit;
      renderHistory();
      status(scopeMessage());
    } catch (error) {
      if (request === sequence) status(error.message, true);
    } finally {
      if (request === sequence) {loading = false;showPanels();}
    }
  }

  function sourceEvidence(decision, showHandoff = true) {
    const defaultFollowup=Object.values(decision.followup||{}).some(item=>item.sources?.some(r=>r.role==='approved_default_followup'));
    const refs=(decision.source_refs||[]).filter(ref=>!defaultFollowup ||
      Object.values(decision.followup).some(item=>item.sources?.some(s=>s.source_id===ref.source_id && s.quote===ref.quote && s.locator===ref.locator)));
    const rules = decision.rule_statements || [];
    const statements = rules.map(rule => '<p><strong>' + esc(rule.rule_id) + '</strong> · ' +
      esc(rule.statement) + '</p>').join('');
    const identifiers = (decision.rule_ids || []).map(esc).join(', ');
    const contextOnly = decision.source_scope === 'approval_context' || !identifiers;
    const title = defaultFollowup?(document.documentElement.lang==='ja'?'既定の保留で行う引継ぎの出典':'Source for the approved default-hold handoff'):contextOnly ? freshCopy('Approved source context') : freshCopy('Applied rule and source');
    const passages = refs.map(ref => JTEvidenceText.html(ref.quote) + '<p class="muted">' +
      esc(ref.name || ref.source_id) + ' · ' + esc(ref.locator) + '</p>' +
      (window.JTVideoCites?.control(ref,ref,{recordId:decision.approval?.record_id}) || '')).join('');
    const approval = decision.approval || {};
    const provenance = refs.map(ref => '<p>' + esc(ref.name || ref.source_id) + ' · <code>' + esc(ref.version_hash) + '</code></p>').join('');
    const ja=document.documentElement.lang==='ja';
    const followup=(decision.followup || {});
    const handoff=['followup_step','followup_owner'].map((key,i)=>{
      const item=followup[key], source=item?.sources?.[0];
      const label=ja?['次の対応','次の担当'][i]:['Next step','Responsible person or team'][i];
      const value=item?.conflict?(ja?'適用された条件の記載が一致しません。要確認。':'The applicable instructions conflict. Confirmation required.'):
        source?item.value+' ('+source.name+', '+source.locator+')':(ja?'承認した条件の引継ぎ項目に記録なし':'Not recorded in the approved follow-up fields');
      return '<p><strong>'+esc(label)+'</strong> · '+esc(value)+'</p>';
    }).join('');
    return '<div class="fresh-evidence">'+(showHandoff ? handoff : '')+'<h4>' + title + '</h4>' +
      (contextOnly ? freshCopy('<p>The workflow used its fallback action.</p>') : statements || '<p>' + identifiers + '</p>') +
      passages + freshCopy('<p class="muted">Approved by ') + esc(approval.reviewer_name) +
      (approval.approved_at ? ' · ' + esc(approval.approved_at) : '') + '</p>' +
      freshCopy('<details><summary>Approval and source identifiers</summary><p>Approval <code>') +
      esc(approval.record_id) + '</code></p>' + provenance + '</details></div>';
  }

  function savedValues(record, values) {
    return '<dl class="case-facts">' + Object.entries(values || {}).map(([id,value]) =>
      '<div><dt>' + esc(record.field_labels?.[id] || id) + '</dt><dd>' + esc(displayValue(value)) + '</dd></div>'
    ).join('') + '</dl>';
  }

  function showResult(record, moveFocus = true) {
    selected = record;
    const current = record.current, base = record.baseline;
    const same = record.comparison === 'matched';
    function actionLabel(id, label, version) {
      const domain = ws.domain;
      return domain.version === version && domain.actions.some(a => a.action_id === id && a.label === label)
        ? actionDescription(domain,id) : label;
    }
    const missing = (current.missing_fields || []).map(id => esc(record.field_labels?.[id] || id));
    function endLabel(first) {
      const end = first.completion;
      if (end?.status === 'stopped') return language('Stopped before completion', '完了前に停止');
      const final = end?.decision || first;
      return actionLabel(final.action_id, final.action_label, final.version);
    }
    function completionEvidence(first) {
      const end = first.completion;
      if (!end) return sourceEvidence(first);
      const final = end.decision || first;
      if (end.status === 'stopped') {
        const explanation = language(
          'At step ' + end.attempted_step + ', the action would return this case to the decision information from step ' +
            end.returns_to_step + '. The case stopped before that action. Review its ending or the next condition.',
          end.attempted_step + '回目の対応で、判断に使う情報が' + end.returns_to_step +
            '回目の開始時と同じ状態に戻るため、その対応の前で止めました。この対応で終了するか、次の判断条件を確認してください。');
        return '<section><h4>' + esc(endLabel(first)) + '</h4><p>' + esc(explanation) + '</p><p>' +
          esc(language('Action that would repeat the path · ', '同じ状態に戻る対応　') + actionLabel(final.action_id, final.action_label, final.version)) +
          '</p>' + sourceEvidence(final, false) + '</section>';
      }
      if (end.steps === 1) return sourceEvidence(first);
      return '<section><h4>' + esc(language('Outcome at the end of the trial', '案件の試行を終えた判断')) +
        '</h4><p><strong>' + esc(endLabel(first)) + '</strong></p><p>' +
        esc(language('Reached in ' + end.steps + ' decisions.', end.steps + '回の判断で、この案件の試行を終えました。')) +
        '</p>' + sourceEvidence(final) + '</section><details><summary>' +
        esc(language('Evidence for the first action', '最初の対応の根拠')) + '</summary>' +
        sourceEvidence(first, false) + '</details>';
    }
    const original = base
      ? freshCopy('<details class="fresh-baseline"><summary>Original approval v') + esc(base.version) + ' · ' + esc(endLabel(base)) +
        '</summary><p>' + esc(formatDefaultHold(base.explanation, base.source_scope === 'approval_context')) + '</p>' + completionEvidence(base) + '</details>'
      : '<p class="muted">' + esc(record.baseline_note) + '</p>';
    $('fresh-result').innerHTML = freshCopy('<header class="fresh-record-head"><div><p class="muted">Saved practice check · Approval v') +
      esc(record.version) + '</p><h3>' + esc(record.title) + '</h3></div><span class="fresh-verdict' + (same?'':' different') +
      '">' + esc(verdict(record)) + '</span></header>' +
      '<div class="fresh-decisions"><section><h4>' + esc(record.handoff ? window.JTHandoffOwner.copy('respondent') : freshCopy('Your expected action')) + '</h4><p><strong>' + esc(actionLabel(record.expected_action_id,record.expected_action_label,record.version)) +
      '</strong></p><p>' + esc(record.basis) + '</p></section><section><h4>' +
      esc(record.comparison_scope === 'first_action' && (current.completion?.steps !== 1 || current.completion?.status === 'stopped')
        ? language('First action selected by the approved conditions', '承認条件が最初に選んだ対応')
        : freshCopy('Next action under the approved conditions')) + '</h4><p><strong>' +
      esc(actionLabel(current.action_id,current.action_label,current.version)) + '</strong></p><p>' + esc(current.action_description) + '</p><p>' +
      esc(formatDefaultHold(current.explanation, current.source_scope === 'approval_context')) + '</p>' +
      (current.completion?.status === 'stopped' ? '' : '<p>' + esc((document.documentElement.lang==='ja'?'対応後の進行　':'Disposition · ') +
        (current.outcome==='HOLD'?(document.documentElement.lang==='ja'?'人の確認を待つ':'Wait for a person'):(document.documentElement.lang==='ja'?'次へ進める':'Proceed to the next step'))+
        ((!current.disposition_source || current.disposition_source==='legacy')?(document.documentElement.lang==='ja'?'（個別の分類は未記録）':' (no separate classification recorded)'):''))+'</p>') +
      (missing.length ? freshCopy('<p><strong>Missing information</strong> · ') + missing.join(', ') + '</p>' : '') + '</section></div>' +
      (record.handoff ? '<p class="muted">' + esc(window.JTHandoffOwner.copy('scope')) + '</p>' : '') +
      completionEvidence(current) + original +
      freshCopy('<details><summary>Case facts and starting state</summary><h4>Facts of this case</h4>') + savedValues(record,record.facts) +
      (Object.keys(record.initial_state || {}).length ? freshCopy('<h4>Starting state</h4>') + savedValues(record,record.initial_state) : '') + '</details>';
    showPanels();
    if (moveFocus) $('fresh-result').focus();
  }

  $('fresh-form').addEventListener('submit', async event => {
    event.preventDefault();
    if (!writable() || posting || loading) return;
    const form = $('fresh-form');
    if (!form.reportValidity()) return;
    const title = $('fresh-title').value.trim(), basis = $('fresh-basis').value.trim();
    if (!title || !basis) {status(freshCopy('Enter a case title and the reason for your expected action.'), true);return;}
    const body = {
      ...handoffInput(), basis,
      expected_action_id: $('fresh-expected').value
    };
    const signature = JSON.stringify(body);
    if (retry?.signature !== signature) retry = {signature, key: crypto.randomUUID()};
    const key = workspaceKey;
    sequence++; loading = false; posting = true;
    form.inert = true;
    $('submit-fresh').disabled = true;
    status(freshCopy('Checking the approved conditions…'));
    try {
      const record = await api(path(),body,'POST',retry.key);
      if (changed(key)) return;
      retry = null;
      acceptReturned(record);
      status(freshCopy('Case check saved.'));
    } catch (error) {
      if (!changed(key)) status(error.message, true);
    } finally {
      if (!changed(key)) {
        posting = false;form.inert = false;showPanels();
      }
    }
  });

  $('fresh-version').addEventListener('change',event => {filter = event.target.value;renderHistory();});
  $('fresh-list').addEventListener('click',event => {
    const button = event.target.closest('[data-fresh-id]');
    if (!button || posting) return;
    const record = checks.find(c => c.check_id === button.dataset.freshId);
    if (record) showResult(record);
  });
  $('fresh-new').addEventListener('click',() => {
    selected = retry = null;
    $('fresh-result').replaceChildren();
    prepareForm();showPanels();status('');$('fresh-title').focus();
  });
  $('open-fresh-case').addEventListener('click',() => {
    tab('fresh-checks');
    $('fresh-heading').focus();
  });
  function relabel(){
    if (!available()) return;
    prepareForm();sync();renderHistory();
    if(selected)showResult(selected,false);
  }
  return {sync, open, relabel, handoffInput, acceptReturned};
})();
