// Keep the original baseline when a comparison, rather than its starting test, needs correction.
window.JTBaselineRecovery = (() => {
  const copy = (en,ja) => document.documentElement.lang === 'ja' ? ja : en;
  function selected() {
    const view = visibleRunSnapshot;
    const run = view?.run;
    if (!ws || ws.frozen || ws.status !== 'READY' || recorded || !run || run.workspace_id !== ws.workspace_id ||
        currentRun !== run.run_id || run.arm !== 'C_JT_RULES' || run.split !== 'dev' || run.repeats !== 1 ||
        !(run.baseline_run_id || run.domain.version === 0 || run.restart_of_run_id || run.practice_role === 'baseline') || view.metrics.stale ||
        !view.tasks.some(t => t.status === 'FAILED' && ['DECISION_CYCLE','STEP_LIMIT'].includes(t.error?.code))) return null;
    return run;
  }
  function state() {
    const run = selected();
    if (!run) return {};
    const currentDraft = ws.draft?.base_version === ws.version ? ws.draft : null;
    const repair = run.baseline_run_id ? ws.comparison_repair : ws.baseline_repair;
    if (repair?.run_id === run.run_id && repair.version === ws.version && !currentDraft)
      return {run, mode:'restart'};
    if (ws.version === run.domain.version && (!currentDraft || currentDraft.repair_baseline_run_id === run.run_id))
      return {run, mode:currentDraft ? 'open' : 'draft'};
    return {};
  }
  function sync() {
    const area = document.getElementById('baseline-recovery');
    if (!area) return;
    const {run,mode} = state();
    area.hidden = !run;
    if (!run) return;
    const restart = mode === 'restart';
    const edit = document.getElementById('repair-baseline'), start = document.getElementById('rerun-repaired-baseline');
    edit.hidden = restart;
    start.hidden = !restart;
    edit.disabled = start.disabled = busy || executingRun;
    edit.textContent = copy('Open a draft to correct the conditions','判断条件の修正案を開く');
    start.textContent = copy('Start the same cases from the corrected approval','修正版で同じ案件を最初から検証');
    const cycle = visibleRunSnapshot.tasks.some(t => t.status === 'FAILED' && t.error?.code === 'DECISION_CYCLE');
    const note = document.getElementById('baseline-recovery-note');
    if (restart) {
      note.textContent = run.baseline_run_id
        ? copy('The correction is approved. Test the same cases and compare their results to the original baseline.',
               '修正版を承認済みです。同じ案件を最初から試し、元の手順で完了した検証と比較できます。')
        : copy('Correction approved. Start a separate baseline from the original case inputs.',
               '修正版を承認済みです。元の案件と開始状態を使い、別の検証として記録します。');
    } else {
      note.textContent = cycle
        ? copy('The approved conditions led back to information already tested. Check where the case should end or which change should lead to the next decision.',
               '承認済みの条件で同じ判断材料に戻ったため、該当案件を停止しました。どの対応で案件を終えるか、何が変わると次の判断に進むかを原文で確認してください。')
        : copy('The saved test reached its step limit. Review which action ends the case or which condition should apply next.',
               '保存した検証で当時の処理上限に達しました。どの対応で終了するか、次の判断に使う条件は何かを確認してください。');
    }
  }
  async function openDraft() {
    const {run,mode} = state();
    if (!run || !['draft','open'].includes(mode)) return;
    const stopped = visibleRunSnapshot.tasks.find(t => t.status === 'FAILED' && t.error?.code === 'DECISION_CYCLE');
    if (mode === 'draft') {
      await api('/domains/draft',{workspace_id:ws.workspace_id,repair_baseline_run_id:run.run_id});
      await refresh(true);
    }
    tab('sources');
    const section = document.getElementById('workflow-card');
    section.open = true;
    const select = document.getElementById('action-completion-action');
    if (stopped?.error.action_id && select && [...select.options].some(o => o.value === stopped.error.action_id)) {
      document.getElementById('action-completion').open = true;
      select.value = stopped.error.action_id;
      select.dispatchEvent(new Event('change'));
    }
    section.scrollIntoView({block:'start'});
  }
  async function start() {
    const {run:previous,mode} = state();
    if (mode !== 'restart') return;
    if (previous.baseline_run_id) {
      await openSavedTest(previous.baseline_run_id);
      return run('C_JT_RULES',{workspace_id:ws.workspace_id,arm:'C_JT_RULES',split:'dev',repeats:1,
        approved_version:ws.version,baseline_run_id:previous.baseline_run_id,case_ids:[...previous.case_ids]});
    }
    return run('RECOVER_BASELINE',{workspace_id:ws.workspace_id,arm:'C_JT_RULES',split:'dev',repeats:1,
      approved_version:ws.version,restart_of_run_id:previous.run_id,case_ids:[...previous.case_ids]});
  }
  bind('repair-baseline',openDraft);
  bind('rerun-repaired-baseline',start);
  return {sync};
})();
