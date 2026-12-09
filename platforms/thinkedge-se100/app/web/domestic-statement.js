'use strict';

(() => {
  const host = document.getElementById('extra-statement');
  if (!host) return;
  const base = '/api/v1/demo/domestic-expense/statement';
  const el = (tag, text) => {
    const n = document.createElement(tag);
    if (text) n.textContent = text;
    return n;
  };
  const button = (id, label) => {
    const n = el('button', label);
    n.type = 'button';
    n.id = id;
    n.className = 'secondary';
    return n;
  };
  const title = el('h3', '永 愛さんから追加明細が届いたら？');
  const prompt = el('p', '本人宛ての領収書と申請額18,600円は同じです。対応する決済明細を1枚加え、承認済みの条件でもう一度確かめます。');
  const open = button('statement-open', '追加の決済明細を開く');
  const panel = el('div');
  panel.hidden = true;
  const source = el('div');
  const run = button('statement-evaluate', 'この明細を加えて再判定する');
  run.className = 'primary';
  const close = button('statement-close', '追加明細の試行を閉じる');
  const result = el('div');
  result.id = 'statement-result';
  result.setAttribute('aria-live', 'polite');
  const actions = el('div');
  actions.className = 'workbook-actions';
  actions.append(run, close);
  panel.append(source, actions, result);
  const notice = el('p');
  notice.setAttribute('role', 'status');
  open.setAttribute('aria-controls', 'statement-panel');
  open.setAttribute('aria-expanded', 'false');
  panel.id = 'statement-panel';
  host.append(title, prompt, open, notice, panel);
  let revision;
  let approved = false;
  let serial = 0;
  function reset() {
    serial++;
    open.disabled = false;
    run.disabled = false;
    open.setAttribute('aria-expanded', 'false');
    panel.hidden = true;
    open.hidden = false;
    notice.textContent = '';
    source.replaceChildren();
    result.replaceChildren();
  }
  document.addEventListener('domestic-demo-state', event => {
    const state = event.detail;
    if (state.revision !== revision || state.approved !== approved) reset();
    revision = state.revision;
    approved = state.approved;
  });
  async function json(url, options) {
    const response = await fetch(url, {credentials: 'same-origin', ...options});
    if (!response.ok) throw new Error(String(response.status));
    return response.json();
  }
  open.addEventListener('click', async () => {
    if (!approved || open.disabled) return;
    const seq = ++serial;
    open.disabled = true;
    try {
      const doc = await json(base);
      if (serial !== seq) return;
      const list = el('ol');
      list.className = 'lines';
      for (const text of doc.lines) list.append(el('li', text));
      const paper = el('article');
      paper.className = 'card document';
      paper.append(el('h4', doc.title), list);
      source.replaceChildren(paper);
      panel.hidden = false;
      open.hidden = true;
      open.setAttribute('aria-expanded', 'true');
      notice.textContent = '';
      run.focus({preventScroll: true});
    } catch {
      if (serial === seq) notice.textContent = '追加明細を読み込めませんでした。接続を確認してもう一度開いてください。';
    } finally {
      if (serial === seq) open.disabled = false;
    }
  });
  run.addEventListener('click', async () => {
    if (!approved || run.disabled) return;
    const seq = ++serial;
    const expectedRevision = revision;
    run.disabled = true;
    notice.textContent = '同じ承認条件で、追加提出の前後を照合しています。';
    try {
      const session = await json('/api/v1/session');
      if (serial !== seq) return;
      const key = Array.from(crypto.getRandomValues(new Uint32Array(4)), n => n.toString(16).padStart(8, '0')).join('');
      const test = await json(base, {method: 'POST', headers: {'Content-Type': 'application/json',
        'X-CSRF-Token': session.csrf, 'Idempotency-Key': key}, body: JSON.stringify({case_id: 'JP-003', revision: expectedRevision})});
      if (serial !== seq || revision !== test.revision) return;
      const amount = new Intl.NumberFormat('ja-JP').format(test.claim_yen);
      const proof = el('ul');
      for (const ref of test.after.case_refs.filter(x => x.document_id === test.document.id)) {
        proof.append(el('li', ref.line + '行目　' + ref.quote));
      }
      const outcome = el('article');
      outcome.className = 'card supplement';
      outcome.append(el('h4', test.name + 'さんの再判定'),
        el('p', '追加前　' + test.before.label + '　→　追加後　' + test.after.label),
        el('p', '申請額　' + amount + '円　／　次の担当　' + test.after.recipient),
        el('h4', '追加明細から照合した記載'), proof);
      result.replaceChildren(outcome);
      notice.textContent = '追加提出の試行が完了しました。元の4件の比較はそのままです。';
      outcome.tabIndex = -1;
      outcome.focus();
    } catch (error) {
      if (serial === seq) notice.textContent = error.message === '409'
        ? 'デモの承認状態が変わりました。画面を再読み込みしてください。'
        : '再判定を完了できませんでした。接続を確認してもう一度お試しください。';
    } finally {
      if (serial === seq) run.disabled = false;
    }
  });
  close.addEventListener('click', () => { reset(); open.focus(); });
})();
