(() => {
  'use strict';

  const copy = (en, ja) => document.documentElement.lang === 'ja' ? ja : en;
  function element(tag, text, className) {
    const node = document.createElement(tag);
    if (text) node.textContent = text;
    if (className) node.className = className;
    return node;
  }

  async function ask(data, key, ownerHeaders) {
    const session = await fetch('/api/v1/session', {credentials: 'same-origin', headers: ownerHeaders});
    if (!session.ok) throw new Error('SESSION');
    const {csrf} = await session.json();
    const response = await fetch('/api/v1/comparison-questions', {
      method: 'POST', credentials: 'same-origin',
      headers: {'Content-Type': 'application/json', 'X-CSRF-Token': csrf, 'Idempotency-Key': key, ...ownerHeaders},
      body: JSON.stringify(data),
    });
    const body = await response.json();
    if (!response.ok || body.error) {
      const error = new Error(body.error?.code || 'MODEL_FAILED');
      error.received = true;
      throw error;
    }
    return {...body, replayed: response.headers.get('X-JT-Answer-Replayed') === '1'};
  }

  function mount(host, options) {
    const title = element('h3', copy('Ask Gemini about this comparison', 'この判断についてGeminiに聞く'));
    const form = element('form', null, 'jt-compare-question-form');
    const input = element('input');
    input.type = 'text';
    input.required = true;
    input.maxLength = 800;
    input.autocomplete = 'off';
    input.setAttribute('aria-label', copy('Question about the saved comparison', '比較結果についての質問'));
    input.placeholder = options.example
      ? copy('Which explanation let Sam’s claim move forward?', 'どの説明で、Samさんの保留が解除されましたか？')
      : copy('Which explanation changed the outcome, and for which cases?', 'どの説明で、どの案件の判断が変わりましたか？');
    const button = element('button', copy('Ask Gemini', 'Geminiに聞く'));
    button.type = 'submit';
    const status = element('p', null, 'jt-compare-status');
    status.setAttribute('role', 'status');
    const output = element('div', null, 'jt-compare-answer');
    host.classList.add('jt-compare-question');
    host.replaceChildren(title, form, status, output);
    form.append(input, button);
    if (options.example) {
      const example = element('button', copy('Ask about Sam and Jordan', 'SamさんとJordanさんの違いを聞く'), 'jt-compare-example');
      example.type = 'button';
      example.addEventListener('click', () => {
        if (button.disabled) return;
        input.value = copy('Why could Sam’s claim move forward while Jordan’s stayed on hold?', 'なぜSamさんは進められて、Jordanさんは保留のままだったのですか？');
        form.requestSubmit();
      });
      host.insertBefore(example, status);
    }

    function render(result) {
      output.replaceChildren(element('p', result.answer, 'jt-compare-summary'));

      function recordedLink(label, href) {
        const link = element('a', label);
        link.href = href;
        link.target = '_blank';
        link.rel = 'noopener';
        if (options.ownerHeaders && href.startsWith('/api/v1/history/')) {
          link.addEventListener('click', async event => {
            const headers = options.ownerHeaders();
            if (!Object.keys(headers).length) return;
            event.preventDefault();
            try {
              const response = await fetch(href, {headers, credentials:'same-origin'});
              if (!response.ok) throw new Error('SOURCE_UNAVAILABLE');
              const url = URL.createObjectURL(await response.blob());
              const download = element('a');
              download.href = url;
              download.download = href.split('/').pop();
              download.click();
              setTimeout(() => URL.revokeObjectURL(url), 60000);
            } catch {
              status.textContent = copy('The recorded source could not be opened.', '記録された原資料を開けませんでした。');
            }
          });
        }
        return link;
      }
      function sourceFigure(source) {
        const scope = source.role === 'context' ? copy('Referenced guidance', '参照した説明') : source.name;
        const figure = element('figure');
        figure.append(element('figcaption', scope + ' · ' + copy(source.locator, source.locator.replace(/^line:(\d+)$/, '$1行目'))), JTEvidenceText.node(source.quote, {originalLanguage:options.example ? 'en' : undefined}));
        if (source.href) {
          figure.append(recordedLink(copy('Open the recorded source', '記録された原資料を開く'), source.href));
        }
        return figure;
      }
      for (const passage of result.passages || []) output.append(sourceFigure(passage));
      if (result.approval?.href) {
        output.append(recordedLink(copy('Open the approval record', '承認記録を開く'), result.approval.href));
      }
      for (const item of result.cases) {
        const card = element('article', null, 'jt-compare-case');
        card.append(element('h4', item.name + (item.repeat > 1 ? ' · ' + item.repeat : '')),
          element('p', item.before + ' → ' + item.after, 'jt-compare-transition'));
        if (!result.answer.includes(item.reason)) card.append(element('p', item.reason));
        const actions = element('div', null, 'jt-compare-actions');
        const open = element('button', copy('Open case record', '案件の記録を見る'));
        open.type = 'button';
        open.addEventListener('click', () => options.open(item, 'record'));
        actions.append(open);
        if (item.sources.length) {
          const passages = element('details', null, 'jt-compare-passages');
          passages.append(element('summary', copy('Read the supporting passages', '根拠となった記載を読む')));
          for (const source of item.sources) {
            passages.append(sourceFigure(source));
          }
          card.append(passages);
        }
        const meta = element('details', null, 'jt-compare-meta');
        meta.append(element('summary', copy('Approval and run details', '承認版と実行記録')),
          element('p', copy('Approved version ', '承認版 ') + item.approval_version),
          element('p', copy('Before ', '補足前 ') + result.before_run_id),
          element('p', copy('After ', '補足後 ') + result.after_run_id),
          element('p', copy('Trace ', '判定記録 ') + item.trace_id));
        card.append(actions, meta);
        output.append(card);
      }
      const attribution = result.method === 'record_lookup'
        ? copy('Checked against these records', '対象の比較記録を照合しました')
        : result.method === 'verified_gemini_plan'
        ? copy('Rechecked against these records using a previously verified Gemini lookup', '以前Geminiが選んだ確認条件で、今回の記録を再照合しました')
        : result.replayed ? copy('Saved Gemini answer', '保存済みのGemini回答')
        : copy('Evidence selected by Gemini', 'Geminiが根拠を選択しました');
      if(result.method==='record_lookup_capacity') {
        status.textContent=copy('Saved comparison records · Gemini limit reached','保存済みの比較記録 · Gemini利用上限');
        return;
      }
      status.textContent = attribution + (result.model_version ? ' · ' + result.model_version : '');
    }

    let lastRequest;
    form.addEventListener('submit', async event => {
      event.preventDefault();
      const question = input.value.trim();
      if (!question || button.disabled) return;
      const language = copy('en', 'ja');
      const caseId = options.selectedCase?.();
      const data = {question, language, selection: options.selection, ...(caseId ? {case_id: caseId} : {})};
      const signature = JSON.stringify(data);
      const key = lastRequest?.signature === signature ? lastRequest.key : crypto.randomUUID();
      lastRequest = {signature, key};
      status.textContent = copy('Gemini is checking the saved comparison…', 'Geminiが保存済みの比較結果を確認しています…');
      output.replaceChildren();
      button.disabled = true;
      host.setAttribute('aria-busy', 'true');
      try {
        const response = await ask(data, key, options.ownerHeaders?.() || {});
        if (response.method === 'record_lookup_capacity') lastRequest = null;
        if (host.isConnected && language === copy('en', 'ja')) render(response);
      } catch (error) {
        if (error.received && error.message !== 'BUSY') lastRequest = null;
        const capacity = ['CALL_LIMIT', 'COST_LIMIT'].includes(error.message);
        const stale = ['INVALID_INPUT', 'COMPARISON_UNAVAILABLE', 'NOT_FOUND', 'HANDOVER_UNAVAILABLE'].includes(error.message);
        status.textContent = capacity
          ? copy('The Gemini usage limit was reached. You can still open each saved case.',
            'Geminiの利用上限に達しました。保存済みの案件は引き続き確認できます。')
          : stale
          ? copy('This saved comparison is unavailable. Reopen the results and select a comparable pair.',
            'この比較を確認できません。結果を開き直し、照合できる検証を選んでください。')
          : copy('Gemini could not answer this time. You can still open the saved case records.',
            '今回はGeminiから回答を取得できませんでした。各案件の保存記録は引き続き確認できます。');
      } finally {
        button.disabled = false;
        host.removeAttribute('aria-busy');
      }
    });
  }

  window.JTComparisonQuestions = {mount};
})();
