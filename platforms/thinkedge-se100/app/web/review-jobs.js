/* A material review is owned by the server. Polling only reads its receipt. */
window.JTReviewJobs = (() => {
  'use strict';
  const pending = new Set(['queued', 'running', 'retrying']);
  const widPattern = /^ws_[a-f0-9]{32}$/;
  const storageKey = 'jt-last-material-review-workspace';
  const receiptKey = 'jt-last-material-review-id';
  const jobPattern = /^rj_[a-f0-9]{40}$/;
  function remembered() {
    try {
      const id = localStorage.getItem(storageKey);
      return widPattern.test(id) ? id : null;
    } catch { return null; }
  }
  function returnURL(id, jobId) {
    const url = new URL('/', location.origin);
    const language = document.documentElement.lang;
    if (['ja','en'].includes(language)) url.searchParams.set('lang', language);
    url.searchParams.set('review_workspace', id);
    if (jobPattern.test(jobId)) url.searchParams.set('review_job', jobId);
    url.hash = 'workbench';
    return url;
  }
  function bookmark(id, adminMode, jobId=null) {
    if (!widPattern.test(id) || adminMode) return;
    try {
      localStorage.setItem(storageKey, id);
      if (jobId) localStorage.setItem(receiptKey, JSON.stringify([id,jobId]));
      else localStorage.removeItem(receiptKey);
    } catch { /* The in-tab link still works. */ }
    history.replaceState(null, '', returnURL(id,jobId));
  }
  function unlinkOther(id) {
    const url = new URL(location.href);
    if (url.searchParams.has('review_workspace') && url.searchParams.get('review_workspace') !== id) {
      url.searchParams.delete('review_workspace'); url.searchParams.delete('review_job');
      history.replaceState(null, '', url);
    }
  }
  function sameSources(work, hashes) {
    return Boolean(work && hashes && work.sources.length === Object.keys(hashes).length &&
      work.sources.every(s => hashes[s.source_id] === s.version_hash));
  }
  function controller(ports) {
    let workspaceId = null, job = null, timer = null, generation = 0, warning = false, verified = false;
    let resolving = false, submitting = 0, submitKey = null, pinned = null, archived = null;
    function current(token) { return token === generation && ports.workspace()?.workspace_id === workspaceId; }
    function stopTimer() { if (timer !== null) clearTimeout(timer); timer = null; }
    function reset() {
      ++generation; stopTimer(); workspaceId = null; job = null; warning = false; resolving = false; submitting = 0; verified = false; submitKey = null; pinned = null; archived = null;
      ports.paint(null, false, false);
    }
    function matchesInput(goal) {
      return job && (goal || ports.workspace()?.goal) === job.goal && sameSources(ports.workspace(), job.source_hashes);
    }
    function locked(goal) {
      return matchesInput(goal) && (pending.has(job.status) || job.status === 'failed' && job.error?.retryable !== true);
    }
    function retryFor(goal) { return matchesInput(goal) && job.status === 'failed' && job.error?.retryable === true; }
    function paint() { ports.paint(job, warning, verified, archived); }
    function schedule(token) {
      stopTimer();
      const delay = warning || document.hidden ? 7000 : 2600;
      timer = setTimeout(() => { timer = null; check(token); }, delay + Math.floor(Math.random() * 1000));
    }
    function savedResult(work, record) {
      return Boolean(record.result_trace_id && work?.requirements_review?.trace_id === record.result_trace_id &&
        work.requirements_review.goal === record.goal && sameSources(work, record.source_hashes) &&
        sameSources(work, work.requirements_review.source_hashes));
    }
    async function reconcile(record, token) {
      if (!current(token) || record && record.workspace_id !== workspaceId) return;
      job = record; warning = false; verified = false; resolving = false; archived = null;
      if (!record) { paint(); return; }
      if (record.status === 'completed') {
        if (savedResult(ports.workspace(), record)) verified = true;
        else {
          paint();
          if (ports.busy()) { schedule(token); return; }
          const fresh = await ports.api('/workspaces/' + workspaceId, null, 'GET');
          if (!current(token)) return;
          if (ports.busy()) { schedule(token); return; }
          if (!pinned && fresh.review_job_id && fresh.review_job_id !== record.job_id) { resolving = true; schedule(token); return; }
          if (savedResult(fresh, record) && sameSources(ports.workspace(), record.source_hashes) &&
              fresh.version === ports.workspace().version) {
            ports.apply(fresh); verified = true;
          } else {
            const original = await ports.api('/requirements/review-jobs/' + encodeURIComponent(record.job_id) + '/result', null, 'GET');
            if (!current(token)) return;
            if (original.trace_id !== record.result_trace_id || original.goal !== record.goal ||
                Object.keys(original.source_hashes || {}).length !== Object.keys(record.source_hashes || {}).length ||
                !Object.entries(record.source_hashes || {}).every(([id,value]) => original.source_hashes?.[id] === value)) {
              throw Error('Saved review does not match its receipt');
            }
            archived=original; verified=true;
          }
        }
      }
      paint();
      if (pending.has(record.status)) schedule(token);
    }
    function disconnected(token, err) {
      if (!current(token)) return;
      warning = true; paint();
      if (![401, 403, 404].includes(err?.details?.status)) schedule(token);
    }
    async function discover(token) {
      const result = await ports.api('/workspaces/' + workspaceId + '/review-job', null, 'GET');
      if (!current(token)) return;
      await reconcile(result.job, token);
    }
    async function check(token) {
      if (!current(token)) return;
      try {
        if (pinned || job && !resolving) await reconcile(await ports.api('/requirements/review-jobs/' + encodeURIComponent(pinned || job.job_id), null, 'GET'), token);
        else await discover(token);
      } catch (err) { disconnected(token, err); }
    }
    function select(work) {
      if (work.workspace_id === workspaceId) { paint(); return; }
      reset(); workspaceId = work.workspace_id; unlinkOther(workspaceId);
      const token = generation;
      const query = new URL(location.href).searchParams;
      if (query.get('review_workspace') === workspaceId && jobPattern.test(query.get('review_job'))) pinned=query.get('review_job');
      else if (remembered() === workspaceId) {
        try {
          const receipt=JSON.parse(localStorage.getItem(receiptKey));
          if(receipt?.[0]===workspaceId && jobPattern.test(receipt[1]) && (!work.review_job_id || work.review_job_id===receipt[1])) pinned=receipt[1];
        } catch { /* Fetch the latest receipt when none is stored. */ }
      }
      if (work.review_job_id || remembered() === workspaceId || query.get('review_workspace') === workspaceId) {
        resolving = true;
        check(token);
      }
    }
    async function submit(work, goal, retry) {
      select(work);
      if (locked(goal)) { paint(); return job; }
      const body = {workspace_id:workspaceId, goal, ...(retry || retryFor(goal) ? {retry_review:true} : {})};
      const fingerprint = JSON.stringify([body, document.documentElement.lang, work.sources.map(s => [s.source_id, s.version_hash])]);
      if (submitKey?.fingerprint !== fingerprint) submitKey = {fingerprint, id:crypto.randomUUID()};
      pinned=null; bookmark(workspaceId, ports.admin());
      const token = ++generation; submitting = token; stopTimer();
      try {
        const record = await ports.api('/requirements/review-jobs', body, 'POST', submitKey.id);
        if (!current(token)) return null;
        submitKey = null;
        if (record.workspace_id === workspaceId && jobPattern.test(record.job_id)) {
          pinned=record.job_id; bookmark(workspaceId, ports.admin(),record.job_id);
        }
        await reconcile(record, token);
        return record;
      } catch (err) {
        if (current(token)) {
          resolving = true; disconnected(token, err);
          if (err?.details?.status >= 400 && err.details.status < 500) submitKey = null;
        }
        throw err;
      } finally { if (submitting === token) submitting = 0; }
    }
    function wake() {
      if (!workspaceId || submitting || document.hidden) return;
      const token = ++generation; stopTimer(); resolving = true; check(token);
    }
    return {select, reset, submit, locked, wake, paint, get job(){return job;}};
  }
  return {controller, remembered, returnURL, validWorkspace:id => widPattern.test(id), pending:status => pending.has(status)};
})();
