/* Read-only view of the selected workspace and its saved run. Navigation never approves or starts a run. */
window.JTWorkspaceProgress = (() => {
  'use strict';
  const steps = [
    ['Organize materials', '資料を整理'],
    ['Approve conditions', '判断条件を承認'],
    ['Test original conditions', '元の手順で検証'],
    ['Compare after guidance', '補足後の判断を比較']
  ];
  const toneLabels = {
    idle: ['Not started', '未着手'], active: ['In progress', '進行中'],
    waiting: ['Awaiting approval', '承認待ち'], attention: ['Needs review', '要確認'],
    error: ['Test failed', '検証失敗'], stopped: ['Stopped', '中止'],
    done: ['Comparison complete', '比較完了'], read: ['Saved records', '保存記録']
  };
  const label = (en, ja) => document.documentElement.lang === 'ja' ? ja : en;
  const phase = (stage, status, link, target, panel = 'sources', tone = 'active') =>
    ({stage, status, link, target, panel, tone});
  function complete(value) {
    const m = value?.metrics;
    return Boolean(m?.complete && m.total > 0 && m.counts?.COMPLETED === m.total &&
      !m.counts.FAILED && !m.counts.CANCELLED && !value.run.cancelled);
  }
  function runStatus(value) {
    const m = value.metrics, counts = m.counts;
    const unit = value.run.repeats > 1 ? label('attempts', '試行') : label('cases', '件');
    let text = label('Saved decisions: ', '判断を保存済み　') + counts.COMPLETED + ' / ' + m.total + ' ' + unit;
    if (counts.FAILED) text += label(' · Failed ', ' ・ 失敗 ') + counts.FAILED;
    if (counts.CANCELLED) text += label(' · Stopped ', ' ・ 中止 ') + counts.CANCELLED;
    return text;
  }

  function status(s) {
    const w = s.workspace;
    if (s.imported) return phase(null, label('Viewing an imported result', '読み込んだ検証記録を閲覧中'), label('View the saved decisions', '案件の判断を見る'), 'results-table', 'results', 'read');
    if (!w && s.savedWork) return phase(null, label('A saved workspace is available', '再開できる作業があります'),label('Go to saved work', '保存した作業の再開へ'),'continue-saved','sources','read');
    if (!w || !w.sources?.length) return phase(0,label('Ready to add your materials', '業務資料の登録前'),label('Go to the intake form','業務の入力欄へ'),'goal','sources','idle');
    if (w.frozen) {
      if (s.open && s.paired && complete(s.run)) return phase(4,label('Locked comparison · All paired decisions are saved','検証条件を固定済みです。案件ごとの補足前後の判断を比較できます。'),label('View the comparison','判断の変化を見る'),'comparison','results','done');
      const baseline = s.open && complete(s.run) && !s.run.metrics.stale && s.run.run.split === 'dev' && (s.run.run.domain.version === 0 || Boolean(s.run.run.restart_of_run_id) || s.run.run.practice_role === 'baseline');
      return phase(baseline ? 3 : null,label('Locked workspace · Saved records are available','検証条件を固定済みです。保存した記録を確認できます。'),
        label('View saved records','保存した記録へ'),s.open ? 'results-table' : w.run_ids?.length ? 'saved-test' : 'workflow',s.open || w.run_ids?.length ? 'results':'sources','read');
    }
    if (['queued','running','retrying'].includes(s.reviewJob?.status) && s.reviewJob.workspace_id === w.workspace_id) {
      const detail = s.reviewJob.status === 'queued' ? label('Material review queued','資料整理の受付済み') : s.reviewJob.status === 'retrying' ? label('Review will resume automatically','資料整理を自動で再試行します') : label('Reviewing the saved materials','保存した資料を整理中');
      return phase(0,detail,label('View review status','受付状況を見る'),'review-job-panel');
    }
    const draft = w.draft?.base_version === w.version ? w.draft : null;
    const review = w.requirements_review;
    const reviewed = Boolean(review && review.goal === w.goal && w.sources.length === Object.keys(review.source_hashes || {}).length &&
      w.sources.every(source => review.source_hashes?.[source.source_id] === source.version_hash));
    const hasDraft = draft && w.sources.every(source => draft.domain?.source_hashes?.[source.source_id] === source.version_hash);
    if (draft?.condition_review_issues?.length)
      return phase(1,label('Some proposed conditions need correction', '原文を確認して修正する判断条件があります'),
        label('Review the flagged conditions','該当する判断条件を確認する'),'edit-flagged-conditions','sources','attention');
    if ((w.status === 'STALE' || !w.domain) && !hasDraft && !reviewed)
      return phase(0, w.status === 'STALE' ? label('The materials have changed. Review the current version.', '資料が更新されました。現在の版を確認してください。') :
        label('Saved materials: ', '登録済みの業務資料　') + w.sources.length + label(' · Ready for review', '点 ・ 整理待ち'),
        label('Go to material review', '資料の整理へ'),'analyse','sources',w.status === 'STALE' ? 'attention' : 'active');
    const localDraft = s.teaching?.approval_state === 'DRAFT' && s.teaching.base_domain_version === w.version;
    if (s.request || (w.pending_approval_id && w.status !== 'STALE')) {
      const stage = !w.domain || hasDraft ? 1 : localDraft ? 3 : null;
      if (s.request === 'expired') return phase(stage,label('Approval link expired. Reopen the proposal to request approval again.', '承認リンクの期限が切れました。条件案から再度依頼できます。'),
        label('Review the proposal','条件案を確認する'),localDraft ? 'approve-teaching' : 'approve-workflow',localDraft ? 'teach' : 'sources','attention');
      return phase(stage,s.request === 'valid' ? label('Approval requested · Check for the approver’s decision', '責任者に承認を依頼済みです。承認状況を更新できます。') :
        label('Approval request on record · Refresh to check its status', '承認依頼の記録があります。現在の承認状況を確認してください。'),label('Refresh approval status','承認状況を更新'),'refresh-approval','sources','waiting');
    }
    if (hasDraft && draft.input_review_issues?.length) return phase(1,label('Draft inputs need correction', '判断条件案に修正が必要です'),label('Review flagged inputs','要修正の項目へ'),'revise-workflow','sources','attention');
    if (hasDraft && draft.action_completion_issues?.length) return phase(1,label('A proceeding action would repeat the same decision', '続行すると同じ判定が繰り返される対応があります'),label('Review where the trial ends','案件の試行を終える箇所を確認する'),'action-completion-kind','sources','attention');
    if (hasDraft) return phase(1,label('Conditions drafted · Awaiting review and approval', '判断条件案ができました。確認・承認待ちです。'),label('Review the conditions','判断条件案へ'),'approve-workflow','sources','waiting');
    if ((!w.domain || w.status === 'STALE') && review?.review_status === 'partial')
      return phase(1,label('Review saved · Some points need source confirmation', '資料の整理結果を保存済みです。一部の項目は原文の確認が必要です。'),
        label('Review the saved materials','整理結果を確認する'),'requirements-review','sources','attention');
    if (!w.domain || w.status === 'STALE') return phase(1,label('Materials reviewed · Conditions can now be drafted', '資料の整理が終わりました。検証用の条件案を作成できます。'),label('Go to test preparation','検証の準備へ'),'prepare-test');
    if (!w.dev_cases?.length) return phase(2,label('Conditions approved · No practice cases registered', '判断条件を承認済みです。検証案件は未登録です。'),label('Add a practice case','案件の登録欄へ'),'case-editor');
    if (!s.run && s.hasRun) return phase(null,label('Reading the saved test status', '保存した検証の状態を確認中です'),null,null);
    if (!s.run) return phase(2,label('Practice cases registered: ', '登録済みの検証案件　') + w.dev_cases.length + label('', '件'),label('Select cases for the test','検証する案件の選択へ'),'case-selection');
    const run = s.run;
    if (run.run.split !== 'dev' || run.metrics.stale)
      return phase(null,run.metrics.stale ? label('Viewing a test of earlier materials','過去の資料で実施した検証を閲覧中です') : label('Viewing a saved evaluation','保存した評価記録を閲覧中です'),label('View the case results','案件の結果を見る'),s.open ? 'results-table' : 'saved-test','results','read');
    const baseline = Boolean(run.run.restart_of_run_id) || run.run.practice_role === 'baseline' || run.run.domain.version === 0 || run.run.arm === 'A_SOURCE_ONLY';
    const saved = runStatus(run);
    if (!complete(run)) {
      const stopped = run.run.cancelled || run.metrics.counts.CANCELLED > 0;
      const failed = run.metrics.counts.FAILED > 0;
      const cycle = run.tasks?.some(t => t.status === 'FAILED' && t.error?.code === 'DECISION_CYCLE');
      const note = cycle ? label('Stopped a repeated decision', '判断が繰り返される案件を停止') : failed ? label('A test failed', '検証でエラーが発生') : stopped ? label('Stopped', '検証を中止') :
        s.running ? label('Testing', '検証中') : label('Incomplete', '検証は未完了');
      return phase(baseline ? 2 : (complete(s.before) ? 3 : null), note + ' · ' + saved,
        label('View test status','検証状況を見る'),s.open ? 'run-status':'saved-test','results',failed ? 'error' : stopped ? 'stopped' : 'active');
    }
    if (!s.open) return phase(baseline ? 3 : null, label('A completed test is saved', '完了した検証が保存されています')+' · '+saved,label('Open the saved test','保存した検証を開く'),'open-last','results','read');
    if (!baseline) {
      if (s.paired) return phase(4,label('Before-and-after comparison ready','同じ案件の判断を補足前後で比較できます')+' · '+saved,label('View the comparison','判断の変化を見る'),'comparison','results','done');
      return phase(null,label('Test complete · No verified before-and-after pair is open', '検証完了 ・ 比較可能な前後の組み合わせは未確認です'),label('View the case results','案件の結果を見る'),'results-table','results','read');
    }
    if (localDraft) return phase(3,label('Additional guidance drafted · Approval required','担当者の補足から作成した条件案は承認待ちです'),label('Review additional guidance','補足条件案へ'),'approve-teaching','teach','waiting');
    if (w.version > run.run.domain.version) return phase(3,label('New conditions approved · The same cases can be retested','新しい条件を承認済みです。同じ案件で再検証できます。'),label('Go to the repeat test','同じ案件の再検証へ'),'replay','teach');
    if (s.questionCurrent && s.question) return phase(3,label('A question is ready for the task owner','判断の仕方を担当者に確認する質問があります'),label('Go to the explanation','担当者の回答欄へ'),'answer','teach');
    const gap = (run.tasks || []).some(t => t.status === 'COMPLETED' && (t.score?.correct === false || (t.decision?.outcome === 'HOLD' && t.score?.correct !== true)));
    return phase(3,saved+(gap ? label(' · An explanation is needed',' ・ 補足できる案件あり') : label(' · No case identified for additional guidance', ' ・ 補足が必要な案件は検出されていません')),
      gap ? label('Go to the task owner’s question','担当者への質問へ') : label('View the decisions','案件の判断を見る'),gap ? 'ask' : 'results-table',gap ? 'teach':'results');
  }

  let previous = '', current = null;
  function sync() {
    if (!document.getElementById('workspace-progress')) return;
    const visible = visibleRunSnapshot?.run?.workspace_id === ws?.workspace_id && currentRun && visibleRunSnapshot?.run?.run_id === currentRun ? visibleRunSnapshot : null;
    const ownPracticeRuns = savedRuns.filter(item => item.run?.workspace_id === ws?.workspace_id && item.run.split === 'dev');
    const latest = ownPracticeRuns[ownPracticeRuns.length - 1];
    const linked = visible && beforeRun && afterRun && afterRun.run.run_id === visible.run.run_id &&
      (afterRun?.run.baseline_run_id === beforeRun.run.run_id || verifiedComparison?.comparable && verifiedComparison.before_run_id === beforeRun.run.run_id && verifiedComparison.after_run_id === afterRun.run.run_id);
    const paired = Boolean(linked && complete(beforeRun) && complete(visible) && comparableRuns(beforeRun,visible) &&
      beforeRun.run.domain.version < visible.run.domain.version && visible.run.execution_protocol === 'APPROVED_RULE_ENGINE_V1' && visible.run.arm === 'C_JT_RULES' &&
      new Set(beforeRun.tasks.map(task => JSON.stringify([task.case_id, task.repeat]))).size === visible.metrics.total &&
      new Set(visible.tasks.map(task => JSON.stringify([task.case_id, task.repeat]))).size === visible.metrics.total &&
      beforeRun.tasks.every(task => savedPracticeAction(task,beforeRun.run.domain)) &&
      visible.tasks.every(task => savedPracticeAction(task,visible.run.domain) && beforeRun.tasks.some(previousTask => previousTask.case_id === task.case_id && previousTask.repeat === task.repeat)));
    render({workspace:ws,imported:recorded,savedWork,run:visible || (!currentRun && latest),open:Boolean(visible),hasRun:Boolean(currentRun || ws?.run_ids?.length),
      before:beforeRun,paired,reviewJob:typeof reviewJobs==='undefined'?null:reviewJobs.job,question,questionCurrent:questionIsCurrent(),teaching,running:executingRun && !stopRequested,request:window.JTApproval?.requestState?.(ws,teaching),savedRunId:latest?.run.run_id, busy});
  }
  function render(state) {
    const host = document.getElementById('workspace-progress');
    if (!host) return;
    current = status(state);
    current.savedRunId = state.savedRunId;
    const oldHint = document.getElementById('next-step');
    if (oldHint && current.link) oldHint.hidden = true;
    const key = JSON.stringify([current,document.documentElement.lang,Boolean(state.busy)]);
    if (previous === key) return;
    previous = key;
    host.hidden = false;
    host.dataset.tone = current.tone;
    host.querySelector('.progress-tone-label').textContent = label(...toneLabels[current.tone]);
    const liveStatus = host.querySelector('.progress-status');
    if (liveStatus.textContent !== current.status) liveStatus.textContent = current.status;
    const count = host.querySelector('.progress-count');
    const list = host.querySelector('.progress-steps');
    count.hidden = list.hidden = list.parentElement.hidden = current.stage == null;
    if (current.stage != null) {
      count.querySelector('.progress-number').textContent = current.stage;
      count.querySelector('.progress-caption').textContent = label('stages complete','工程完了');
      list.setAttribute('aria-label',label('Verification stages','検証の工程'));
      [...list.children].forEach((item,i) => {
        const state = i < current.stage ? 'done' : i === current.stage ? 'current' : 'upcoming';
        item.dataset.state = state;
        if (state === 'current') item.setAttribute('aria-current','step'); else item.removeAttribute('aria-current');
        item.querySelector('.progress-index').textContent = state === 'done' ? '✓' : String(i+1);
        item.querySelector('.progress-name').textContent = label(...steps[i]);
        item.querySelector('.screen-reader').textContent = state === 'done' ? label(' — complete','・完了') : state === 'current' ? label(' — current','・現在の工程') : label(' — upcoming','・未着手');
      });
    }
    const button = host.querySelector('.progress-next');
    button.hidden = !current.link;
    button.textContent = current.link || '';
    button.disabled = Boolean(state.busy);
    button.onclick = state.onNavigate ? () => state.onNavigate(current) : navigate;
  }
  function navigate() {
    const {target,panel,savedRunId} = current;
    if (target === 'refresh-approval') return action(() => refresh(true));
    if (target === 'open-last') return action(() => openSavedTest(savedRunId));
    tab(panel);
    const node = document.getElementById(target);
    if (!node) return;
    for (let parent = node.parentElement; parent; parent = parent.parentElement) if (parent.tagName === 'DETAILS') parent.open = true;
    if (!node.matches('button,input,select,textarea,a[href]') || node.disabled) node.setAttribute('tabindex','-1');
    node.focus({preventScroll:true});
    node.scrollIntoView({block:'center'});
  }
  return {sync, render, status};
})();
