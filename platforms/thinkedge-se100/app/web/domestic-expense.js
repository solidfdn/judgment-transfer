'use strict';

(() => {
  const $ = id => document.getElementById(id);
  const api = '/api/v1/demo/domestic-expense';
  const yen = new Intl.NumberFormat('ja-JP');
  const viewKey = 'jt.domestic-expense.view.v2';
  const stepHeadings = ['original-heading', 'teaching-heading', 'compare-heading'];
  let state;
  let docs = new Map();
  let caseId = null;
  let step = 1;
  let token = '';
  let busy = false;
  let alternateDoc = null;
  let comparisonFilter = 'all';

  function element(tag, text, className) {
    const node = document.createElement(tag);
    if (text != null) node.textContent = text;
    if (className) node.className = className;
    return node;
  }

  function button(text, className, handler) {
    const node = element('button', text, className);
    node.type = 'button';
    node.addEventListener('click', handler);
    return node;
  }

  function notice(message, error = false) {
    $('notice').textContent = message;
    $('notice').classList.toggle('error', error);
  }

  function selected() {
    return state.cases.find(item => item.id === caseId);
  }

  function retainedView() {
    try { return JSON.parse(sessionStorage.getItem(viewKey)) || {}; }
    catch (_) { return {}; }
  }

  function saveView() {
    try { sessionStorage.setItem(viewKey, JSON.stringify({caseId, step})); }
    catch (_) { /* Presentation still works without session storage. */ }
  }

  async function request(url, options = {}) {
    const response = await fetch(url, {
      credentials: 'same-origin',
      ...options,
      headers: {'X-JT-Language': 'ja', ...options.headers}
    });
    const data = await response.json();
    if (!response.ok) {
      const error = new Error(data.error?.message || '通信に失敗しました。');
      error.code = data.error?.code;
      error.status = response.status;
      throw error;
    }
    return data;
  }

  async function update(path, body) {
    const makeHeaders = () => ({
      'Content-Type': 'application/json',
      'Idempotency-Key': Array.from(crypto.getRandomValues(new Uint32Array(4)), n => n.toString(16).padStart(8, '0')).join(''),
      'X-CSRF-Token': token
    });
    const opts = {method: 'POST', headers: makeHeaders(), body: JSON.stringify(body)};
    try { return await request(api + path, opts); }
    catch (error) {
      if (!['SESSION_EXPIRED', 'CSRF_REQUIRED'].includes(error.code)) throw error;
      token = (await request('/api/v1/session')).csrf;
      opts.headers['X-CSRF-Token'] = token;
      return request(api + path, opts);
    }
  }

  async function act(task) {
    if (busy) return;
    busy = true;
    const demo = $('demo');
    demo.inert = true;
    demo.setAttribute('aria-busy', 'true');
    notice('');
    try { await task(); }
    catch (error) {
      if (error.status === 409) {
        try { await load(); } catch (_) { /* Keep retry available if the device is offline. */ }
        notice('デモの状態が変わりました。最新の内容を確認し、もう一度操作してください。', true);
      } else {
        notice('操作を完了できませんでした。SE100との接続を確認し、もう一度お試しください。', true);
      }
      $('notice').scrollIntoView({block: 'nearest'});
    } finally {
      busy = false;
      demo.inert = false;
      demo.removeAttribute('aria-busy');
    }
  }

  function openDoc(doc, line) {
    if (!doc) return;
    const modal = $('source-view');
    $('source-heading').textContent = doc.title;
    const lines = doc.lines.map((text, index) => {
      const li = element('li');
      li.append(element('span', text));
      if (line === index + 1) {
        li.classList.add('active-line');
        li.setAttribute('aria-current', 'true');
      }
      return li;
    });
    $('source-lines').replaceChildren(...lines);
    if (!modal.open) modal.showModal();
    if (line && lines[line - 1]) lines[line - 1].scrollIntoView({block: 'nearest'});
  }

  function docButton(doc, line, label, className) {
    const node = button(label || (line ? doc.title + ' ' + line + '行目' : doc.title), className || 'cite', () => openDoc(doc, line));
    node.dataset.docId = doc.id;
    if (line) node.dataset.line = String(line);
    return node;
  }

  function sources(refs) {
    const list = element('div', null, 'cite-list');
    for (const ref of refs) {
      const doc = (alternateDoc && ref.document_id === alternateDoc.id) ? alternateDoc : docs.get(ref.document_id);
      if (doc) list.append(docButton(doc, ref.line));
    }
    return list;
  }

  function decisionDetails(target, result) {
    const nodes = [element('h4', result.label, 'result-title'), element('p', result.reason), element('p', '次の担当　' + result.recipient, 'recipient')];
    if (result.refs?.length || result.case_refs?.length) {
      const links = element('details', null, 'citations');
      links.append(element('summary', '判断に使用した原文を開く'));
      if (result.refs?.length) links.append(sources(result.refs));
      if (result.case_refs?.length) links.append(sources(result.case_refs));
      nodes.push(links);
    }
    target.replaceChildren(...nodes);
  }

  function yenText(value) {
    return value == null ? '明細に記載なし' : yen.format(value) + '円';
  }

  function namedPair() {
    return ['JP-002', 'JP-003'].map(id => state.cases.find(item => item.id === id));
  }

  function showEvidence(id, focus = true) {
    choose(id);
    setStep(1);
    if (focus) requestAnimationFrame(() => {
      $('evidence-heading').focus({preventScroll: true});
      $('case-evidence').scrollIntoView({block: 'start'});
    });
  }

  function renderBoard() {
    const tiles = state.cases.map(item => {
      const decision = state.before[item.id];
      const tile = button(null, 'claim-tile', () => showEvidence(item.id));
      tile.dataset.caseId = item.id;
      tile.setAttribute('aria-pressed', String(item.id === caseId));
      tile.setAttribute('aria-label', item.name + 'さんの申請と原本を開く');
      tile.append(element('strong', item.name, 'board-name'), element('span', item.title, 'board-description'),
        element('span', yenText(item.facts.claimed_amount_jpy), 'board-amount'),
        element('span', decision.label, 'board-decision'), element('span', '次の担当　' + decision.recipient, 'board-recipient'));
      return tile;
    });
    $('case-board').replaceChildren(...tiles);
  }

  function renderPair() {
    const [first, second] = namedPair();
    const names = first.name + 'さんと' + second.name + 'さん';
    $('pair-open').textContent = names + 'の明細を並べる';
    const panels = [first, second].map(item => {
      const panel = element('section', null, 'pair-sheet');
      const folio = docs.get(item.fact_refs.employee_payment_name[0]);
      const totalLine = folio.lines.findIndex(line => line.includes('宿泊料合計')) + 1;
      panel.append(element('h3', item.name + 'さん'));
      const lines = element('div', null, 'pair-lines');
      const rowNumbers = [totalLine, ...['employee_payment_name', 'employee_payment_amount_jpy', 'employee_payment_status']
        .map(field => item.fact_refs[field][1])].filter(n => n > 0);
      for (const n of rowNumbers) {
        const sourceLine = docButton(folio, n, folio.lines[n - 1], 'pair-line');
        sourceLine.setAttribute('aria-label', item.name + '・明細' + n + '行目　' + folio.lines[n - 1]);
        lines.append(sourceLine);
      }
      panel.append(lines, docButton(folio, null, '宿泊精算明細の全文', 'cite'));
      return panel;
    });
    $('pair-sources').replaceChildren(...panels);
  }

  function renderStageTitle() {
    const [first, second] = namedPair();
    const common = first.facts.claimed_amount_jpy === second.facts.claimed_amount_jpy;
    const titles = [
      '本人宛ての領収書、どちらを上長に回せますか？',
      '経費担当者は、何を確かめて上長に回すのか。',
      '同じ申請の次の対応はどう変わったか。'
    ];
    const prompts = [
      first.name + 'さんと' + second.name + 'さんの大阪出張。' +
        (common ? 'どちらも申請額は' + yenText(first.facts.claimed_amount_jpy) + '。' : '') +
        'ホテルの明細には、ともに「全額精算済」とあります。',
      '手順書では本人宛てのときに経費担当者に確認します。担当者に尋ねる内容と、実際の説明を照らし合わせます。',
      '申請書と宿泊明細はそのままに、補足条件を承認する前後で、4人の書類を照合しました。'
    ];
    $('stage-title').textContent = titles[step - 1];
    $('stage-prompt').textContent = prompts[step - 1];
  }

  function renderFacts(item) {
    const facts = item.facts;
    const fields = [
      ['申請者', 'claimant_name', facts.claimant_name],
      ['宿泊期間', 'receipt_stay_start', facts.receipt_stay_start + ' ～ ' + facts.receipt_stay_end],
      ['領収書の宛名', 'receipt_addressee_name', facts.receipt_addressee_name],
      ['本人決済名義', 'employee_payment_name', facts.employee_payment_name ?? '明細に記載なし'],
      ['本人支払額', 'employee_payment_amount_jpy', yenText(facts.employee_payment_amount_jpy)]
    ];
    $('fact-list').replaceChildren(...fields.map(([title, key, value]) => {
      const row = element('div');
      const dd = element('dd');
      const ref = item.fact_refs[key];
      const doc = ref && docs.get(ref[0]);
      dd.append(doc ? docButton(doc, ref[1], value) : element('span', value));
      row.append(element('dt', title), dd);
      return row;
    }));
  }

  function displayDocument(target, doc, highlighted) {
    const heading = element('h3', doc.title);
    // These extracts are verbatim lines from the same source available in full below.
    const parts = highlighted.filter(n => n <= doc.lines.length).map(n => {
      const p = element('p', doc.lines[n - 1]);
      return p;
    });
    target.replaceChildren(heading, ...parts, docButton(doc, null, '原文をすべて開く', 'cite'));
  }

  function setStep(next, moveFocus = false) {
    step = next === 3 && !state.approval ? 2 : next;
    for (const node of document.querySelectorAll('[data-step]')) {
      const n = Number(node.dataset.step);
      if (n === step) node.setAttribute('aria-current', 'step');
      else node.removeAttribute('aria-current');
      node.disabled = n === 3 && !state.approval;
      $('step-' + n).hidden = n !== step;
    }
    $('reset-open').hidden = !state.approval && step === 1 && caseId === state.default_case_id;
    document.querySelector('main').dataset.stage = String(step);
    renderStageTitle();
    saveView();
    if (moveFocus) {
      const head = $(stepHeadings[step - 1]);
      // A short turn also permits focus after an in-flight mutation releases the panel.
      requestAnimationFrame(() => {
        head.focus({preventScroll: true});
        if (step === 3) {
          $('compare-case').scrollIntoView({block: 'start'});
        } else {
          $('stage-title').scrollIntoView({block: 'nearest'});
        }
      });
    }
  }

  function compareGroups() {
    const changed = [], unchanged = [];
    for (const item of state.cases) {
      const before = state.before[item.id], after = state.after[item.id];
      const group = before.action_id !== after.action_id || before.recipient !== after.recipient ? changed : unchanged;
      group.push(item);
    }
    return {all: state.cases, changed, unchanged};
  }

  function applyFilter(value) {
    if (!state.after) return;
    const subset = compareGroups()[value];
    if (!subset?.length) return;
    comparisonFilter = value;
    choose(subset.some(item => item.id === caseId) ? caseId : subset[0].id);
  }

  function renderSummary(groups) {
    const complete = decisions => state.cases.filter(item => decisions[item.id].action_id === 'ready_for_approval').length;
    const before = complete(state.before), after = complete(state.after);
    const counts = element('p', null, 'replay-counts');
    counts.append(element('span', '補足前 ' + before + '件'), element('span', '→', 'count-arrow'), element('strong', '承認後 ' + after + '件'));
    const people = groups.changed.map(item => item.name + 'さん').join('、');
    const statement = people ? '判断が変わったのは' + people + '。' : '4人とも同じ判断でした。';
    const summary = element('div');
    summary.append(element('h3', '書類確認を終えて上長に回せる申請'), counts);
    const body = element('div', null, 'replay-message');
    body.append(element('strong', statement), element('p', '経費の可否は、引き続き上長が判断します。'));
    $('replay-summary').replaceChildren(summary, body);
    const labels = {all: '全員', changed: '判断が変わった人', unchanged: '同じ判断の人'};
    for (const filter of document.querySelectorAll('[data-filter]')) {
      const key = filter.dataset.filter;
      filter.textContent = labels[key] + ' ' + groups[key].length + '人';
      filter.setAttribute('aria-pressed', String(key === comparisonFilter));
      filter.disabled = groups[key].length === 0;
    }
  }

  function renderTable() {
    const body = $('replay-table').tBodies[0];
    if (!state.after) { body.replaceChildren(); $('replay-summary').replaceChildren(); return; }
    const groups = compareGroups();
    renderSummary(groups);
    body.replaceChildren(...groups[comparisonFilter].map(item => {
      const tr = element('tr', null, item.id === caseId ? 'selected' : '');
      const caseButton = button(item.name, 'case-button', () => {
        choose(item.id);
        requestAnimationFrame(() => {
          $('compare-case').focus({preventScroll: true});
          $('compare-case').scrollIntoView({block: 'nearest'});
        });
      });
      caseButton.dataset.caseId = item.id;
      caseButton.setAttribute('aria-pressed', String(item.id === caseId));
      caseButton.setAttribute('aria-label', item.name + '・' + item.title + 'の判定根拠');
      caseButton.append(element('small', item.title));
      const first = element('td');
      first.append(caseButton);
      const before = state.before[item.id], after = state.after[item.id];
      const last = element('td', after.label);
      if (before.action_id !== after.action_id) {
        last.className = 'changed-cell';
        last.prepend(element('small', '変更あり', 'change-label'));
      }
      tr.append(first, element('td', before.label), last, element('td', after.recipient));
      return tr;
    }));
  }

  function renderSameAmountComparison(item) {
    const comparison = $('same-amount-comparison');
    const candidates = namedPair();
    const other = candidates.includes(item) && candidates.find(row =>
      row.id !== item.id && row.facts.claimed_amount_jpy === item.facts.claimed_amount_jpy);
    comparison.replaceChildren();
    comparison.hidden = !other;
    if (!other) return;
    const verdict = state.after[other.id];
    const situation = element('div');
    situation.append(element('strong', other.name + 'さんも' + yenText(other.facts.claimed_amount_jpy)),
      element('p', verdict.label));
    const control = button('この案件の判定根拠を見る', 'text-btn', () => {
      choose(other.id);
      const title = $('compare-case');
      title.focus({preventScroll: true});
      title.scrollIntoView({block: 'start'});
    });
    control.setAttribute('aria-label', other.name + 'さんの判定根拠を見る');
    comparison.append(situation, control);
  }

  function choose(id) {
    caseId = state.cases.some(item => item.id === id) ? id : state.default_case_id;
    $('case-select').value = caseId;
    const item = selected();
    renderBoard();
    $('evidence-heading').textContent = item.name + 'さんの申請と原本';
    $('claim-title').textContent = item.title;
    $('claim-amount').replaceChildren(document.createTextNode(yenText(item.facts.claimed_amount_jpy)), element('span', '申請額'));
    renderFacts(item);
    $('doc-list').replaceChildren(...item.documents.map(doc => docButton(doc, null, null, 'document-link')));
    decisionDetails($('baseline-result'), state.before[caseId]);
    $('compare-case').textContent = item.name + 'さん　' + item.title;
    $('compare-case').tabIndex = -1;
    $('compare-amount').textContent = '同じ申請・原本で比較　申請額 ' + yenText(item.facts.claimed_amount_jpy);
    $('claim-yen').value = item.facts.claimed_amount_jpy;
    $('variation-result').replaceChildren();
    alternateDoc = null;
    if (state.after) {
      if (!compareGroups()[comparisonFilter].some(row => row.id === caseId)) comparisonFilter = 'all';
      decisionDetails($('before-detail'), state.before[caseId]);
      decisionDetails($('after-detail'), state.after[caseId]);
      renderSameAmountComparison(item);
    } else {
      $('same-amount-comparison').replaceChildren();
      $('same-amount-comparison').hidden = true;
    }
    renderTable();
    $('reset-open').hidden = !state.approval && step === 1 && caseId === state.default_case_id;
    saveView();
  }

  function render(nextState, preferredId, preferredStep) {
    state = nextState;
    const documents = [state.policy, state.supplement, ...state.cases.flatMap(c => c.documents)];
    docs = new Map(documents.map(doc => [doc.id, doc]));
    comparisonFilter = 'all';
    renderPair();
    $('jump-statement').textContent = namedPair()[1].name + 'さんに追加明細が届いたら？';
    $('case-select').replaceChildren(...state.cases.map(item => new Option(item.id + '　' + item.name + '｜' + item.title, item.id)));
    $('teaching-question').textContent = state.question;
    displayDocument($('policy-text'), state.policy, [2, 6]);
    displayDocument($('supplement-text'), state.supplement, [2, 3]);
    $('approve').hidden = Boolean(state.approval);
    $('open-comparison').hidden = !state.approval;
    $('approval-state').textContent = state.approval
      ? '承認済み　' + state.approval.role + '　' + new Intl.DateTimeFormat('ja-JP', {timeZone: 'Asia/Tokyo', dateStyle: 'short', timeStyle: 'short'}).format(new Date(state.approval.at)) + '（日本時間）'
      : '用意した補足条件をデモ内で承認すると、同じ4件の判定を比較できます。実際の精算は行いません。';
    choose(preferredId || state.default_case_id);
    setStep([1, 2, 3].includes(preferredStep) ? preferredStep : 1);
    $('demo').hidden = false;
    $('local-question').dataset.revision = String(state.revision);
    $('local-question').dataset.approved = String(Boolean(state.approval));
    window.dispatchEvent(new Event('jt:domestic-state'));
    document.dispatchEvent(new CustomEvent('domestic-demo-state', {detail: {revision: state.revision, approved: Boolean(state.approval)}}));
  }

  async function load() {
    $('retry').hidden = true;
    try {
      const auth = await request('/api/v1/session');
      token = auth.csrf;
      const next = await request(api);
      const url = new URL(location.href);
      const requested = url.searchParams.get('case');
      const direct = next.cases.some(item => item.id === requested);
      const resume = !url.searchParams.has('case') && performance.getEntriesByType('navigation')[0]?.type === 'reload';
      const view = resume ? retainedView() : {};
      render(next, direct ? requested : view.caseId, direct ? 1 : view.step);
      notice('');
      if (direct) showEvidence(requested);
    } catch (_) {
      notice('デモを読み込めませんでした。SE100との接続を確認して再度お試しください。', true);
      $('retry').hidden = false;
    }
  }

  document.querySelectorAll('[data-step]').forEach(node => node.addEventListener('click', () => setStep(Number(node.dataset.step), true)));
  $('retry').addEventListener('click', load);
  $('case-select').addEventListener('change', event => choose(event.target.value));
  $('pair-open').addEventListener('click', () => $('pair-view').showModal());
  $('pair-close').addEventListener('click', () => $('pair-view').close());
  $('pair-teaching').addEventListener('click', () => {
    $('pair-view').close();
    setStep(2, true);
  });
  $('board-teaching').addEventListener('click', () => setStep(2, true));
  $('compare-original').addEventListener('click', () => showEvidence(caseId));
  for (const filter of document.querySelectorAll('[data-filter]')) {
    filter.addEventListener('click', () => applyFilter(filter.dataset.filter));
  }
  $('open-teaching').addEventListener('click', () => setStep(2, true));
  $('open-comparison').addEventListener('click', () => setStep(3, true));
  $('approve').addEventListener('click', () => act(async () => {
    const next = await update('/approve', {revision: state.revision, confirmed: true});
    render(next, caseId, 3);
    setStep(3, true);
    notice('補足条件をデモ内で承認し、同じ4件を再判定しました。');
  }));
  $('amount-form').addEventListener('submit', event => {
    event.preventDefault();
    const value = $('claim-yen').valueAsNumber;
    if (!Number.isSafeInteger(value) || value < 0) {
      notice('0円以上の整数を入力してください。', true);
      return;
    }
    act(async () => {
      const result = await update('/evaluate', {case_id: caseId, claim_yen: value, revision: state.revision});
      alternateDoc = result.edited_document || null;
      const grid = element('div', null, 'desk');
      for (const [title, decision] of [['元の手順', result.before], ['補足の承認後', result.after]]) {
        if (!decision) continue;
        const card = element('div', null, 'card');
        const content = element('div');
        decisionDetails(content, decision);
        card.append(element('div', title, 'eyebrow'), content);
        grid.append(card);
      }
      $('variation-result').replaceChildren(element('h4', '試算の申請額　' + yenText(result.claim_yen), 'detail-title'), grid);
    });
  });
  $('workspace-open').addEventListener('click', () => act(async () => {
    const {url} = await update('/workspace', {});
    const destination = new URL(url, location.href);
    if (destination.origin !== location.origin || destination.pathname !== '/') throw new Error('Invalid workspace URL');
    location.assign(destination.href);
  }));
  $('reset-open').addEventListener('click', () => $('reset-view').showModal());
  $('reset-cancel').addEventListener('click', () => $('reset-view').close());
  $('reset-confirm').addEventListener('click', () => {
    $('reset-view').close();
    if (!state.approval) {
      choose(state.default_case_id);
      setStep(1, true);
      notice('原本の確認画面に戻りました。');
      return;
    }
    act(async () => {
      const next = await update('/reset', {revision: state.revision, confirmed: true});
      render(next, next.default_case_id, 1);
      setStep(1, true);
      notice('デモを初期状態に戻しました。');
    });
  });
  window.addEventListener('jt:domestic-source', event => {
    const {id, line} = event.detail || {};
    const doc = docs.get(id);
    if (id === 'policy' && doc && Number.isInteger(line) && line >= 1 && line <= doc.lines.length) openDoc(doc, line);
  });
  $('close-source').addEventListener('click', () => $('source-view').close());
  load();
})();
