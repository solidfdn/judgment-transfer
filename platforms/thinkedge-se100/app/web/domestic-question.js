'use strict';

(() => {
  const host = document.getElementById('local-question');
  if (!host) return;

  function node(tag, content, className) {
    const item = document.createElement(tag);
    if (content) item.textContent = content;
    if (className) item.className = className;
    return item;
  }

  const title = node('h3', '元の手順書は、二人について何と書いているか');
  const run = node('button', '機内AIで根拠の行を探す', 'secondary');
  run.type = 'button';
  run.id = 'question-run';
  const status = node('p', '', 'caption');
  status.id = 'question-status';
  status.setAttribute('role', 'status');
  const output = node('div');
  output.id = 'question-passages';
  host.classList.add('card');
  host.replaceChildren(title, run, status, output);

  let pending;
  let displayedRevision;
  function sync() {
    if (displayedRevision === host.dataset.revision) return;
    displayedRevision = host.dataset.revision;
    if (pending) pending.abort();
    pending = null;
    output.replaceChildren();
    status.textContent = '';
    run.disabled = host.dataset.approved === 'true';
    host.hidden = run.disabled;
  }
  window.addEventListener('jt:domestic-state', sync);
  sync();

  function passage(item) {
    const section = node('section');
    const ref = item.source;
    const label = node('h4', item.name + 'さん');
    const quote = node('blockquote', ref.quote);
    const open = node('button', '手順書の' + ref.line + '行目を開く', 'cite');
    open.type = 'button';
    open.addEventListener('click', () => {
      window.dispatchEvent(new CustomEvent('jt:domestic-source', {
        detail: {id: ref.document_id, line: ref.line}
      }));
    });
    section.append(label, quote, open);
    return section;
  }

  const failure = {
    MODEL_BUSY: 'ほかの処理が機内AIを使用中です。',
    MODEL_UNAVAILABLE: 'SE100の機内モデルを読み込めませんでした。',
    MODEL_FAILED: '機内AIの照合が完了しませんでした。',
    MODEL_TIMEOUT: '機内AIの照合が制限時間内に完了しませんでした。',
    PASSAGE_UNVERIFIED: '機内AIの読み取りと原本の記載を照合できませんでした。',
    STALE: '別の画面でデモが更新されています。ページを再読み込みしてください。',
    ALREADY_APPROVED: 'このデモではすでに補足条件が承認されています。'
  };

  run.addEventListener('click', async () => {
    if (pending || host.dataset.approved === 'true') return;
    const revision = Number(host.dataset.revision);
    if (!Number.isInteger(revision)) return;
    const controller = new AbortController();
    pending = controller;
    run.disabled = true;
    status.textContent = 'SE100の機内AIが、二人の原本を元の手順書と照合しています。最初の照合では機内モデルを読み込みます。';
    output.replaceChildren();
    const timeout = window.setTimeout(() => controller.abort(), 75000);
    try {
      const session = await fetch('/api/v1/session', {credentials: 'same-origin', signal: controller.signal});
      if (!session.ok) throw new Error('SESSION');
      const {csrf} = await session.json();
      const key = Array.from(crypto.getRandomValues(new Uint32Array(4)), x => x.toString(16).padStart(8, '0')).join('');
      const response = await fetch('/api/v1/demo/domestic-expense/source-question', {
        method: 'POST', credentials: 'same-origin', signal: controller.signal,
        headers: {'Content-Type':'application/json', 'X-JT-Language':'ja', 'X-CSRF-Token':csrf, 'Idempotency-Key':key},
        body: JSON.stringify({revision})
      });
      if (response.status === 504) throw new Error('MODEL_TIMEOUT');
      const result = await response.json();
      if (!response.ok) throw new Error(result.error?.code || 'MODEL_FAILED');
      if (pending !== controller || result.revision !== Number(host.dataset.revision)) return;
      if (result.method !== 'local_openvino' || !Array.isArray(result.passages) || result.passages.length !== 2) {
        throw new Error('PASSAGE_UNVERIFIED');
      }
      output.replaceChildren(...result.passages.map(passage));
      status.textContent = '機内AIが明細を読み取りました。原本と照合し、元の手順書の該当箇所を表示しています。';
    } catch (error) {
      if (pending !== controller) return;
      status.textContent = (failure[error.message] || '機内AIの照合結果を取得できませんでした。')
        + (['STALE','ALREADY_APPROVED'].includes(error.message) ? '' : ' 手順書と担当者の説明はこのまま確認できます。');
    } finally {
      window.clearTimeout(timeout);
      if (pending === controller) {
        pending = null;
        run.disabled = host.dataset.approved === 'true';
      }
    }
  });
})();
