'use strict';
window.JTContrastTeaching = (() => {
  const host = document.getElementById('contrast-teach');
  const tr = (en, ja) => document.documentElement.lang === 'ja' ? ja : en;
  const node = (tag, text) => {
    const element = document.createElement(tag);
    if (text !== undefined) element.textContent = text;
    return element;
  };
  const stable = value => Array.isArray(value) ? value.map(stable)
    : value && typeof value === 'object'
      ? Object.fromEntries(Object.keys(value).sort().map(key => [key, stable(value[key])]))
      : value;
  const observedAction = action => ({
    PROCEED: tr('Proceed', '進める'),
    HOLD: tr('Hold for review', '確認のため保留する')
  })[action];
  const caseLabel = index => index === 0 ? tr('Case A', '案件A') : tr('Case B', '案件B');
  let rendered = null;

  function comparableCases() {
    const completed = window.JTExpertTeaching.choices(ws, visibleRunSnapshot, currentRun, recorded);
    if (!completed.length) return [];
    const cases = new Map(ws.dev_cases.map(item => [item.case_id, item]));
    // The server uses the first completed trial and its first saved action.
    const firstDecisions = new Map();
    for (const task of visibleRunSnapshot.tasks) {
      if (task.status === 'COMPLETED' && task.receipt_ids?.length && !firstDecisions.has(task.case_id)) {
        firstDecisions.set(task.case_id, task.first_decision);
      }
    }
    const rows = completed.filter(row => firstDecisions.get(row.id)?.action_id).map(row => {
      const item = cases.get(row.id);
      const actionId = firstDecisions.get(row.id).action_id;
      return {id: row.id, title: row.title, item, actionId, group: JSON.stringify([stable(item.initial_state), actionId])};
    });
    return rows.filter(row => rows.some(other => other.id !== row.id && other.group === row.group));
  }

  function selectField(id, labelText, placeholder, options) {
    const label = node('label', labelText);
    const select = node('select');
    label.htmlFor = select.id = id;
    select.required = true;
    const empty = node('option', placeholder);
    empty.value = '';
    select.append(empty);
    for (const [value, text] of options) {
      const option = node('option', text);
      option.value = value;
      select.append(option);
    }
    return {label, select};
  }

  function caseFields(index, rows) {
    const fieldset = node('fieldset');
    const legend = node('legend', caseLabel(index - 1));
    const pick = selectField('contrast-case-' + index, tr('Completed case', '検証済みの案件'),
      tr('Choose a case', '案件を選択'), rows.map(row => [row.id, row.title]));
    const observed = selectField('contrast-action-' + index, tr('Initial decision by the task owner', '担当者の最初の判断'),
      tr('Choose a decision', '判断を選択'), ['PROCEED', 'HOLD'].map(action => [action, observedAction(action)]));
    const recordedAction = node('p');
    recordedAction.className = 'muted';
    const preview = node('details');
    preview.append(node('summary', tr('Read the saved case facts', '保存済みの案件情報を読む')), node('div'));
    fieldset.append(legend, pick.label, pick.select, recordedAction, observed.label, observed.select, preview);
    return {fieldset, pick: pick.select, observed: observed.select, recordedAction, preview};
  }

  function clear() {
    rendered = null;
    host.hidden = true;
    host.replaceChildren();
  }

  function downloadButton(workspaceId, source) {
    const button = node('button', tr('Download original · ', '原本をダウンロード · ') + source.name);
    button.type = 'button';
    button.className = 'text-button contrast-source-download';
    button.onclick = () => void action(async () => {
      const failure = tr('The cited version of the original file could not be opened.', '引用した版の原本を開けませんでした。');
      const path = '/api/v1/workspaces/' + encodeURIComponent(workspaceId) + '/sources/' + encodeURIComponent(source.source_id);
      const response = await fetch(path, {credentials: 'same-origin', redirect: 'error',
        headers: admin ? {'X-JT-Admin': admin} : {}});
      if (!response.ok || !crypto.subtle) throw Error(failure);
      const blob = await response.blob();
      const hash = await crypto.subtle.digest('SHA-256', await blob.arrayBuffer());
      const actual = Array.from(new Uint8Array(hash), byte => byte.toString(16).padStart(2, '0')).join('');
      if (actual !== source.version_hash || ws?.workspace_id !== workspaceId) throw Error(failure);
      const link = node('a');
      link.href = URL.createObjectURL(blob);
      link.download = source.name;
      link.click();
      setTimeout(() => URL.revokeObjectURL(link.href), 1000);
      notify(tr('Original file downloaded.', '原本をダウンロードしました。'));
    });
    return button;
  }

  function render() {
    const run = visibleRunSnapshot?.run;
    if (!ws || !run || recorded || ws.frozen || ws.status !== 'READY' || ws.approved_count >= 3 ||
        run.run_id !== currentRun || run.workspace_id !== ws.workspace_id || run.split !== 'dev' ||
        run.arm !== 'C_JT_RULES' || run.active_version !== ws.version || run.cancelled || visibleRunSnapshot.metrics?.stale) {
      if (rendered) clear();
      return;
    }
    const rows = comparableCases();
    const runKey = JSON.stringify([run.workspace_id, run.run_id, run.domain.version]);
    const key = JSON.stringify([runKey, document.documentElement.lang, rows.map(row => [row.id, row.title, row.group])]);
    if (rendered?.key === key) return;
    host.hidden = false;
    if (!rows.length) {
      const hint = node('p', tr('To compare two cases here, test cases that start in the same state and get the same first decision from JT.',
        '同じ状態から試した案件で、JTの最初の判断も同じだったとき、その2件をここで選べます。'));
      hint.className = 'muted';
      host.replaceChildren(hint);
      rendered = {key};
      return;
    }
    const previous = rendered?.runKey === runKey ? rendered : null;
    const details = node('details');
    details.id = 'contrast-teach-panel';
    details.open = previous?.details.open || false;
    const summary = node('summary', tr('Explain why you handled two cases differently', '2件で対応を変えた理由を説明する'));
    const intro = node('p', tr(
      'Choose two completed cases that started in the same state and received the same first decision from JT. Record the task owner’s own first decisions, one to proceed and one to hold.',
      '同じ状態から試し、JTの最初の判断も同じだった2件を選びます。担当者自身の判断では、どちらを進め、どちらを保留したかを記録してください。'));
    const form = node('form');
    const grid = node('div');
    grid.className = 'case-form-grid contrast-case-grid';
    const controls = [caseFields(1, rows), caseFields(2, rows)];
    const byId = new Map(rows.map(row => [row.id, row]));
    const [first, second] = controls;
    grid.append(first.fieldset, second.fieldset);
    const sameExpert = node('input');
    sameExpert.type = 'checkbox';
    sameExpert.id = 'contrast-same-expert';
    sameExpert.required = true;
    sameExpert.checked = previous?.sameExpert.checked || false;
    const confirmation = node('label');
    confirmation.className = 'contrast-confirm';
    confirmation.append(sameExpert, node('span', tr('The same person made both initial decisions.', '2件とも、同じ担当者が最初の判断をしました。')));
    const submit = node('button', tr('Prepare a question from these cases', 'この2件から質問を作る'));
    submit.id = 'contrast-teach-submit';
    submit.type = 'submit';
    submit.className = 'secondary';
    form.append(grid, confirmation, submit);
    details.append(summary, intro, form);
    host.replaceChildren(details);
    host.hidden = false;
    rendered = {key, runKey, details, controls, sameExpert};

    function update() {
      const left = byId.get(first.pick.value);
      second.pick.disabled = !left;
      for (const option of second.pick.options) {
        if (!option.value) continue;
        option.disabled = Boolean(left && (option.value === left.id || byId.get(option.value).group !== left.group));
      }
      if (!left || second.pick.selectedOptions[0]?.disabled) {
        second.pick.value = '';
        second.observed.value = '';
      }
      for (const control of controls) {
        const row = byId.get(control.pick.value);
        control.observed.disabled = !row;
        control.recordedAction.hidden = !row;
        control.recordedAction.textContent = row
          ? tr('JT’s saved first decision', 'JTの最初の判定') + ' · ' + actionDescription(run.domain, row.actionId)
          : '';
        control.preview.hidden = !row;
        const previewBody = control.preview.lastElementChild;
        if (previewBody.dataset.caseId !== (row?.id || '')) {
          previewBody.dataset.caseId = row?.id || '';
          previewBody.innerHTML = row ? caseFacts(row.item, run.domain) : '';
        }
      }
      second.observed.setCustomValidity(first.observed.value && first.observed.value === second.observed.value
        ? tr('Choose a different initial decision for the second case.', '2件目は1件目と異なる判断を選んでください。') : '');
    }

    controls.forEach((control, index) => {
      const prior = previous?.controls[index];
      if (prior && byId.has(prior.pick.value)) {
        control.pick.value = prior.pick.value;
        control.observed.value = prior.observed.value;
        control.preview.open = prior.preview.open;
      }
      control.pick.onchange = () => {
        control.observed.value = '';
        sameExpert.checked = false;
        control.preview.open = false;
        update();
      };
      control.observed.onchange = update;
    });
    update();

    form.onsubmit = event => {
      event.preventDefault();
      if (rendered?.key !== key || !form.reportValidity()) return;
      const observations = controls.map(({pick, observed}) => ({case_id: pick.value, action: observed.value}));
      void action(async () => {
        const saved = await api('/questions', {
          run_id: run.run_id,
          initiation: 'contrast',
          same_expert_confirmed: sameExpert.checked,
          language: document.documentElement.lang,
          observations
        });
        if (ws?.workspace_id !== run.workspace_id || ws.version !== run.domain.version || currentRun !== run.run_id) return;
        ws.questions = ws.questions.filter(entry => entry.question?.question_id !== saved.question.question_id).concat(saved);
        question = saved.question;
        teaching = teachingForQuestion(question);
        clear();
        renderTeaching();
        notify(tr('The question is ready. Explain what led to the two different decisions.',
          '質問を作成しました。2件で判断が分かれた理由を入力してください。'));
        $('answer').focus();
      });
    };
  }

  function showOrigin(documentRecord) {
    if (documentRecord?.origin !== 'SAME_EXPERT_CONTRAST') return;
    const comparison = documentRecord.comparison;
    const questionView = $('question');
    const origin = node('p', comparison?.model_mode === 'MOCK'
      ? tr('Question based on cases selected by the task owner · Simulation', '担当者が選んだ2件から作った質問 · シミュレーション')
      : tr('Question based on cases selected by the task owner', '担当者が選んだ2件から作った質問'));
    origin.className = 'muted';
    origin.id = 'contrast-teach-origin';
    questionView.prepend(origin);
    if (['ja', 'en'].includes(comparison?.language)) {
      questionView.querySelectorAll('h3,h3 + p').forEach(element => { element.lang = comparison.language; });
    }
    if (!comparison?.cases?.length) return;

    const heading = node('h4', tr('The first decisions in each case', '案件ごとの最初の判断'));
    heading.id = 'contrast-decision-heading';
    const evidence = node('section');
    evidence.id = 'contrast-teach-evidence';
    evidence.setAttribute('aria-labelledby', heading.id);
    const grid = node('div');
    grid.className = 'case-form-grid contrast-case-grid';
    const domain = visibleRunSnapshot?.run.run_id === documentRecord.run_id ? visibleRunSnapshot.run.domain : ws.domain;
    for (const [index, row] of comparison.cases.entries()) {
      const item = ws.dev_cases.find(entry => entry.case_id === row.case_id);
      const card = node('article');
      const cardTitle = node('h5', caseLabel(index) + ' · ' + caseSummary(item, row.case_id));
      const reported = node('p');
      reported.append(node('span', tr('Reviewer’s decision as reported', '入力者が記録した担当者の判断') + ' · '),
        node('strong', observedAction(row.observed_action)));
      const recordedAction = node('p', tr('JT’s saved first decision', 'JTの最初の判定') + ' · ' +
        actionDescription(domain, row.recorded_trial_action_id));
      recordedAction.className = 'muted';
      card.append(cardTitle, reported, recordedAction);
      const focus = comparison.focus_fields || [];
      if (focus.length) {
        const list = node('dl');
        list.className = 'case-facts';
        card.append(node('h6', tr('What the question asks about', '質問で確かめる項目')), list);
        for (const field of focus) {
          const entry = node('div');
          entry.append(node('dt', fieldLabel(domain, field)), node('dd', displayValue(row.facts?.[field] ?? null)));
          list.append(entry);
        }
      }
      const details = node('details');
      details.id = 'contrast-evidence-' + (index + 1);
      const body = node('div');
      const sources = row.sources || [];
      body.innerHTML = caseFacts(row, domain) + sourceReferences(row.source_refs, sources);
      body.append(...sources.map(source => downloadButton(documentRecord.workspace_id, source)));
      details.append(node('summary', tr('Read saved facts and source passages', '保存済みの案件情報と資料の該当箇所を読む')), body);
      card.append(details);
      grid.append(card);
    }
    evidence.append(heading, grid);
    questionView.append(evidence);
  }

  return {render, showOrigin};
})();
