'use strict';

window.JTTeachingHandoff = (() => {
  const text = (en, ja) => document.documentElement.lang === 'ja' ? ja : en;
  const element = (tag, value) => {
    const el = document.createElement(tag);
    if (value !== undefined) el.textContent = value;
    return el;
  };
  const next = () => text('Next step', '次の対応');
  const assignee = () => text('Responsible person or team', '次の担当');
  const fields = [['followup_step', next], ['followup_owner', assignee]];
  function describe(rule, omissions = []) {
    const lines = [];
    for (const [field, title] of fields) {
      if (rule[field]) {
        lines.push(title() + text(' · ','　') + rule[field]);
      } else if (omissions.some(item => item.rule_id === rule.rule_id && item.field === field)) {
        lines.push(title() + text(' · Not included. Check the proposed wording against the explanation.', '　未設定。提案された内容を採用できなかったため、説明の原文を確認してください。'));
      } else {
        lines.push(title() + text(' · Not specified (optional)', '　未設定（任意）'));
      }
    }
    return lines;
  }
  function setOptions(select, pairs) {
    select.replaceChildren();
    for (const [value, label] of pairs) {
      const option = element('option', label);
      option.value = String(value);
      select.append(option);
    }
    select.value = pairs.length ? String(pairs[0][0]) : '';
  }
  function sync() {
    const host = document.getElementById('teaching-handoff');
    if (!host) return;
    const doc = ws?.teachings?.find(d => d.teaching.teaching_id === teaching?.teaching_id);
    if (!doc || recorded || ws.frozen || ws.status !== 'READY' || doc.review_withdrawn_at ||
        teaching.approval_state !== 'DRAFT' || teaching.base_domain_version !== ws.version ||
        teaching.question_id !== question?.question_id || !questionIsCurrent() || !teaching.proposed_rules.length) {
      host.replaceChildren(); host.hidden = true; delete host.dataset.key; return;
    }
    host.hidden = false;
    const key = JSON.stringify([ws.workspace_id,teaching.teaching_id,document.documentElement.lang]);
    if (host.dataset.key !== key) {
      host.dataset.key = key;
      build(host, doc, ws);
    }
    const form = document.getElementById('teaching-handoff-form');
    form.updateAvailability();
  }
  function build(host, doc, workspace) {
    const draft = doc.teaching, rules = draft.proposed_rules;
    const panel = element('details'); panel.id = 'teaching-handoff-editor';
    panel.append(element('summary', text('Review or correct the handoff for each condition','条件ごとの引継ぎを確認・修正する')));
    const form = element('form'); form.id = 'teaching-handoff-form';
    function control(tag, id, label) {
      const input = element(tag), name = element('label', label);
      input.id = 'teaching-handoff-' + id; name.htmlFor = input.id;
      form.append(name, input); return input;
    }
    const pick = control('select', 'rule', text('Condition to review','確認する条件'));
    setOptions(pick, rules.map(r => [r.rule_id, r.statement]));
    const condition = element('p'); form.append(condition);
    const source = control('select','source', text('Passage cited by this condition','この条件が引用した担当者説明'));
    const quote = control('textarea','quote',text('Original passage supporting the handoff','引継ぎを示す原文'));
    quote.rows = 3; quote.maxLength = 4000;
    const lineLabel = element('label',text('Choose the line that describes this condition’s action','この条件で行う対応が書かれた行を選ぶ'));
    const lineSelect = element('select'); lineSelect.id = 'teaching-handoff-line';
    lineLabel.htmlFor = lineSelect.id; form.append(lineLabel,lineSelect);
    lineSelect.onchange = () => { if (lineSelect.value) quote.value = lineSelect.value; };
    const line = element('button',text('Use the whole line from the saved explanation','保存した説明の同じ行を表示する'));
    line.type = 'button'; line.className = 'secondary'; form.append(line);
    form.append(element('p',text('Copy the step and responsible party exactly from this passage. Leave a field empty if the explanation does not specify it.',
      '次の対応と担当は、この条件に対応する原文からそのまま抜き出してください。説明に記載がない欄は空欄で構いません。')));
    const step = control('input','step',next()), owner = control('input','owner',assignee());
    step.maxLength = 480; owner.maxLength = 160;
    const status = element('p'); status.id = 'teaching-handoff-status'; status.setAttribute('role','status');
    const save = element('button',text('Save the corrected handoff for review','引継ぎを修正した条件案を保存'));
    save.id = 'teaching-handoff-save'; save.type = 'submit';
    form.append(status,save); panel.append(form); host.replaceChildren(panel);
    const getRule = () => rules.find(r => r.rule_id === pick.value);
    const getRef = () => source.value !== '' ? getRule().source_refs[Number(source.value)] : null;
    let fullLine = null, submissionKey = null, lastPayload = null;
    function setPassage() {
      const ref = getRef(); quote.value = ref?.quote || '';
      const savedLines = draft.human_text.split(/\r?\n/);
      const matches = ref ? savedLines.filter(v => v.includes(ref.quote) && v.length <= quote.maxLength) : [];
      fullLine = matches.length === 1 ? matches[0] : null;
      const multiLine = Boolean(ref && /[\r\n]/.test(ref.quote));
      const originalLines = multiLine ? [...new Set(savedLines.filter(v => v.trim() && v.length <= quote.maxLength && ref.quote.includes(v)))] : [];
      lineLabel.hidden = lineSelect.hidden = !originalLines.length;
      setOptions(lineSelect,[['',text('Select a line','原文から行を選ぶ')],...originalLines.map(v=>[v,v])]);
      line.hidden = !fullLine || fullLine === quote.value;
      form.updateAvailability();
    }
    form.updateAvailability = () => {
      const issue = teachingDraftIssue();
      const citation = getRef();
      save.disabled = Boolean(busy || issue || !citation);
      status.textContent = issue || (!citation ? text('This condition has no citation from this saved explanation. Update the explanation and draft it again.',
        'この条件には、この質問に保存した担当者説明の引用がありません。説明を見直し、条件案を作り直してください。') :
        text('Saving replaces the selected proposal and withdraws its earlier approval link.',
          '保存すると、この条件案を差し替え、修正前の承認リンクを無効にします。'));
    };
    function setRule() {
      const r = getRule();
      condition.textContent = [conditions(r,workspace.domain), actionDescription(workspace.domain,r.action_id)].filter(Boolean).join(' → ');
      const name = text('Saved explanation for this question','この質問に保存した担当者の説明');
      const options = (r.source_refs || []).map((ref,index) => [ref,index])
        .filter(([ref]) => ref.source_id === doc.source_id && ref.locator === 'human:1' && ref.quote && draft.human_text.includes(ref.quote))
        .map(([ref,index]) => [index,name+' · '+ref.quote.slice(0,100)]);
      setOptions(source,options);
      step.value = r.followup_step || ''; owner.value = r.followup_owner || '';
      setPassage();
    }
    line.onclick = () => { if (fullLine) { quote.value = fullLine; line.hidden = true; } };
    pick.onchange = setRule; source.onchange = setPassage; setRule();
    form.onsubmit = event => {
      event.preventDefault();
      if (save.disabled) return;
      const r = getRule();
      const body = {question_id:draft.question_id,rule_id:r.rule_id,source_index:Number(source.value),
        quote:quote.value,followup_step:step.value.trim(),followup_owner:owner.value.trim(),language:document.documentElement.lang};
      action(async () => {
        const issue = teachingDraftIssue();
        if (issue || ws?.workspace_id !== workspace.workspace_id || teaching?.teaching_id !== draft.teaching_id) {
          throw Error(issue || text('Reopen the current proposal.', '現在の条件案を開き直してください。'));
        }
        const payload = JSON.stringify(body);
        if (payload !== lastPayload) { submissionKey = crypto.randomUUID(); lastPayload = payload; }
        let saved;
        try {
          saved = await api('/teachings/'+encodeURIComponent(draft.teaching_id)+'/handoff-draft',body,'POST',submissionKey);
        } catch (error) {
          if (error.details?.status === 409 && ws?.workspace_id === workspace.workspace_id) await refresh(true);
          throw error;
        }
        if (ws?.workspace_id !== workspace.workspace_id) return;
        doc.review_withdrawn_at = true;
        if (!ws.teachings.some(d => d.teaching.teaching_id === saved.teaching.teaching_id)) ws.teachings.push(saved);
        teaching = saved.teaching;
        renderTeaching();
        await refresh(true);
        if (ws?.workspace_id !== workspace.workspace_id) return;
        if (question?.question_id !== draft.question_id) {
          question = ws.questions.find(q => q.question.question_id === draft.question_id)?.question;
          teaching = teachingForQuestion(question);
          renderTeaching();
        }
        notify(text('Corrected handoff saved. You can request a new approval.','引継ぎを修正した条件案を保存しました。責任者に改めて承認を依頼できます。'));
      });
    };
  }
  return {describe,sync};
})();
