'use strict';

window.JTApproval = (() => {
  const issued = new Map();
  const text = (en, ja) => document.documentElement.lang === 'ja' ? ja : en;
  const node = (tag, content) => {
    const element = document.createElement(tag);
    if (content !== undefined) element.textContent = content;
    return element;
  };
  const texts = {
    workflow: ['Record review of these conditions', '条件案を確認して記録する'],
    teaching: ['Record review of this guidance', '補足条件を確認して記録する'],
    reuse: ['Review the earlier conditions for reuse', '再利用する条件を確認する']
  };
  function labels(workspace) {
    const modern = workspace.approval_process === 'review_then_approve';
    const buttons = [
      ['approve-workflow', 'workflow', 'Approve these conditions'],
      ['approve-teaching', 'teaching', 'Approve this guidance'],
      ['rollback', 'reuse', 'Approve reuse of earlier conditions']
    ];
    for (const [id, kind, legacy] of buttons) {
      const element = document.getElementById(id);
      if (element) element.textContent = modern ? text(...texts[kind]) : jtCopy(legacy);
    }
  }
  async function reviewedMaterial(workspace, kind, target) {
    if (kind === 'workflow') return {actions: workspace.draft.domain.actions, fallback:workspace.draft.domain.default_action_id,rules: workspace.draft.domain.rules, default_handoff:workspace.draft.domain.default_handoff, corrections: workspace.draft.guided_corrections, sources: workspace.sources};
    if (kind === 'teaching') return {teaching:true, corrections:workspace.teachings?.find(d=>d.teaching.teaching_id===target)?.guided_corrections, actions:workspace.domain?.actions,fallback:workspace.domain?.default_action_id,rules: teaching.proposed_rules, default_handoff:workspace.domain?.default_handoff, sources: workspace.sources};
    if (!Number.isInteger(target) || target < 0 || target > workspace.version) {
      throw Error(text('Enter an earlier approved version.', '再利用したい過去の承認版を入力してください。'));
    }
    const {records} = await api('/workspaces/' + encodeURIComponent(workspace.workspace_id) + '/history', null, 'GET');
    for (const record of records) {
      if (!['workflow_approval', 'teaching_approval', 'workflow_reuse'].includes(record.kind)) continue;
      const full = await api('/history/' + encodeURIComponent(record.record_id), null, 'GET');
      if (full.snapshot?.domain?.version === target) {
        return {actions:full.snapshot.domain.actions,fallback:full.snapshot.domain.default_action_id,rules: full.snapshot.domain.rules, default_handoff:full.snapshot.domain.default_handoff, sources: full.source_metadata, recordId:full.record_id};
      }
    }
    throw Error(text('The approval record for that version is unavailable.', '指定した版の承認記録を確認できません。'));
  }
  function input(label, required = true) {
    const container = node('label', label);
    const field = node(required ? 'input' : 'textarea');
    field.required = required;
    field.maxLength = required ? 120 : 2000;
    if (required) field.autocomplete = 'off';
    container.append(field);
    return {container, field};
  }
  function materialPanel(data) {
    const box = node('section');
    box.className = 'approval-review-material';
    window.JTGuidedEdit?.appendEvidence(box,data.corrections,r=>data.sources?.find(s=>s.source_id===r.source_id)?.name);
    box.append(node('h3', text('Conditions and cited passages', '条件とその根拠')));
    window.JTActionDispositions.review(box,data.actions,data.fallback);
    window.JTDefaultHandoff.show(box,data.default_handoff,r=>data.sources?.find(s=>s.source_id===r.source_id)?.name);
    if (!data.rules?.length) box.append(node('p', text('No individual rule is proposed. Review the workflow’s default action.', '個別の条件は提示されていません。業務の既定の対応を確認してください。')));
    for (const rule of data.rules || []) {
      const entry = node('details');
      entry.append(node('summary', rule.statement || rule.rule_id));
      if (data.teaching) {
        for (const line of window.JTTeachingHandoff.describe(rule)) entry.append(node('p',line));
      } else {
        if (rule.followup_step) entry.append(node('p', text('Next step · ', '次の対応　') + rule.followup_step));
        if (rule.followup_owner) entry.append(node('p', text('Responsible person or team · ', '次の担当　') + rule.followup_owner));
      }
      for (const ref of rule.source_refs || []) {
        const file = data.sources?.find(s => s.source_id === ref.source_id && s.version_hash === ref.version_hash);
        entry.append(node('blockquote', ref.quote), node('p', [file?.name || ref.source_id, ref.locator].filter(Boolean).join(' · ')));
        const player = window.JTVideoCites?.button(ref,file,{recordId:data.recordId});
        if (player) entry.append(player);
        if (ref.version_hash) {
          const fingerprint = node('details');
          fingerprint.append(node('summary', text('Cited file version', '引用した資料の版')), node('code', ref.version_hash));
          entry.append(fingerprint);
        }
      }
      box.append(entry);
    }
    return box;
  }
  async function review(kind, target, version) {
    const workspace = ws;
    if (workspace?.approval_process !== 'review_then_approve') throw Error('Approval review not available.');
    const key = JSON.stringify([workspace.workspace_id, kind, target, version]);
    const material = await reviewedMaterial(workspace, kind, target);
    if (ws?.workspace_id !== workspace.workspace_id || ws.version !== version) {
      throw Error(text('Reopen the current conditions and review them again.', '現在の条件を開き直して確認してください。'));
    }
    const dialog = node('dialog');
    dialog.className = 'approval-review';
    dialog.setAttribute('aria-labelledby', 'approval-review-title');
    const title = node('h2', text(...texts[kind]));
    title.id = 'approval-review-title';
    const content = node('div');
    const close = node('button', text('Close', '閉じる'));
    close.type = 'button';
    close.className = 'secondary';
    close.addEventListener('click', () => dialog.close());
    dialog.addEventListener('close', () => dialog.remove(), {once: true});
    dialog.append(title, content, close);

    const showIssued = result => {
      const url = new URL('/assets/approval/index.html', location.origin);
      url.searchParams.set('lang', document.documentElement.lang === 'ja' ? 'ja' : 'en');
      url.hash = encodeURIComponent(result.request_id) + '.' + encodeURIComponent(result.token);
      const link = node('a', text('Open approval page', '責任者の承認画面を開く'));
      link.href = url.href;
      link.target = '_blank';
      link.rel = 'noopener noreferrer';
      const address = node('input');
      address.readOnly = true;
      address.value = url.href;
      address.setAttribute('aria-label', text('Private approval link', '責任者に渡す承認リンク'));
      const status = node('p');
      status.setAttribute('role', 'status');
      const copy = node('button', text('Copy approval link', '承認リンクをコピー'));
      copy.type = 'button';
      copy.className = 'secondary';
      copy.onclick = async () => {
        try {
          await navigator.clipboard.writeText(url.href);
          status.textContent = text('Link copied.', 'リンクをコピーしました。');
        } catch {
          address.select();
          status.textContent = text('Copy the selected link.', '選択されたリンクをコピーしてください。');
        }
      };
      const update = node('button', text('Check approval status', '承認状況を確認する'));
      update.type = 'button';
      update.onclick = async () => {
        update.disabled = true;
        try {
          await refresh(true);
          if (ws?.workspace_id !== workspace.workspace_id) return dialog.close();
          if (ws.version > version) {
            issued.delete(key);
            dialog.close();
            notify(text('Current approved version: ', '現在の承認版：') + ws.version);
          } else {
            status.textContent = text('The approved version has not changed yet.', '承認版はまだ更新されていません。');
          }
        } catch (error) { status.textContent = error.message; }
        finally { update.disabled = false; }
      };
      const replace = node('button', text('Prepare a replacement request', '依頼を作り直す'));
      replace.type = 'button';
      replace.className = 'secondary';
      replace.onclick = () => {
        issued.delete(key);
        dialog.close();
        review(kind, target, version).catch(notifyError);
      };
      const actions = node('div');
      actions.className = 'row';
      actions.append(copy);
      if(workspace.mode!=='LOCAL_OV')actions.append(link);
      const expiry = result.expires_at;
      const date = new Date(typeof expiry === 'number' && expiry < 1e12 ? expiry * 1000 : expiry);
      const validity = Number.isFinite(date.getTime()) ? node('p', text('Expires ', '期限：') + date.toLocaleString(document.documentElement.lang)) : node('p');
      const sessionNote = workspace.mode==='LOCAL_OV' ? node('p', text('The designated approver opens the link in their own browser session.','指名された責任者が、ご自身のブラウザーセッションでリンクを開いて承認します。')) : document.createTextNode('');
      content.replaceChildren(sessionNote, node('p', text('Review recorded. Give this private link to the designated approver. The new conditions take effect after approval.', '担当者の確認を記録しました。指定した責任者にこのリンクを渡してください。新しい条件が有効になるのは承認後です。')), address, actions, validity, update, replace, status);
    };
    const cached = issued.get(key);
    if (cached && cached.validUntil > Date.now()) {
      showIssued(cached.result);
    } else {
      const form = node('form');
      const reviewer = input(text('Person who reviewed the conditions', '内容を確認した担当者'));
      const approver = input(text('Designated approver', '承認する業務責任者'));
      const memo = input(text('Review note (optional)', '確認メモ（任意）'), false);
      reviewer.field.value = document.getElementById('reviewer-name')?.value || '';
      memo.field.value = document.getElementById('record-memo')?.value || '';
      const attestation = node('label');
      attestation.className = 'approval-review-attest';
      const check = node('input');
      check.type = 'checkbox';
      check.required = true;
      attestation.append(check, document.createTextNode(text('I checked the proposed conditions and their supporting material.', '条件案と根拠になる資料を確認しました。')));
      const submit = node('button', text('Record review and create approval link', '確認を記録して承認リンクを作成'));
      submit.type = 'submit';
      const status = node('p');
      status.setAttribute('role', 'status');
      const keys = new Map();
      let submitted = false;
      form.append(materialPanel(material), reviewer.container, approver.container, memo.container, attestation, submit, status);
      form.onsubmit = async event => {
        event.preventDefault();
        if (submitted || !form.reportValidity()) return;
        if (!reviewer.field.value.trim() || !approver.field.value.trim()) {
          status.textContent = text('Enter both names.', '担当者と責任者の氏名を入力してください。');
          return;
        }
        submitted = true;
        submit.disabled = true;
        const payload = {kind, target, base_version:version, reviewer_name:reviewer.field.value.trim(), approver_name:approver.field.value.trim(), memo:memo.field.value.trim()};
        const signature = JSON.stringify(payload);
        if (!keys.has(signature)) keys.set(signature, crypto.randomUUID());
        try {
          const result = await api('/workspaces/' + encodeURIComponent(workspace.workspace_id) + '/approval-requests', payload, 'POST', keys.get(signature));
          if (!result.request_id || !result.token) throw Error(text('The approval link could not be created.', '承認リンクを作成できませんでした。'));
          const expiry = result.expires_at;
          const stamp = new Date(typeof expiry === 'number' && expiry < 1e12 ? expiry * 1000 : expiry).getTime();
          issued.set(key, {result, validUntil:Number.isFinite(stamp) ? stamp : Date.now() + 60000});
          window.JTWorkspaceProgress?.sync();
          if (dialog.isConnected) showIssued(result);
        } catch (error) {
          status.textContent = error.message;
          submit.disabled = false;
          submitted = false;
        }
      };
      content.append(node('p', text('Review the evidence, record who checked it, then request approval from the person responsible for these conditions.', '根拠を確認した担当者を記録し、この条件の業務責任者に承認を依頼します。')), form);
    }
    document.body.append(dialog);
    dialog.showModal();
    notify(text('Review the conditions in the open dialog.', '確認画面で条件と根拠をご覧ください。'));
  }
  function requestState(workspace, teaching) {
    if (!workspace) return null;
    const draft = workspace.draft?.base_version === workspace.version ? workspace.draft : null;
    const item = draft ? ['workflow',draft.draft_id] :
      teaching?.approval_state === 'DRAFT' && teaching.base_domain_version === workspace.version ? ['teaching',teaching.teaching_id] : null;
    if (!item) return null;
    const entry = issued.get(JSON.stringify([workspace.workspace_id,...item,workspace.version]));
    if (!entry || (workspace.pending_approval_id && workspace.pending_approval_id !== entry.result.request_id)) return null;
    return entry.validUntil > Date.now() ? 'valid' : 'expired';
  }
  return {review, labels, requestState};
})();
