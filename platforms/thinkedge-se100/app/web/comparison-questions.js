(() => {
  'use strict';

  const copy = (en, ja) => document.documentElement.lang === 'ja' ? ja : en;
  function element(tag, text, className) {
    const node = document.createElement(tag);
    if (text) node.textContent = text;
    if (className) node.className = className;
    return node;
  }

  async function ask(data, key, ownerHeaders, signal) {
    const session = await fetch('/api/v1/session', {credentials: 'same-origin', headers: ownerHeaders, signal});
    if (!session.ok) throw new Error('SESSION');
    const {csrf} = await session.json();
    const response = await fetch('/api/v1/comparison-questions', {
      method: 'POST', credentials: 'same-origin', signal,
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
    const title = element('h3', options.onDevice
      ? copy('Ask the local AI about this comparison', 'この判断について機内AIに聞く')
      : copy('Ask Gemini about this comparison', 'この判断についてGeminiに聞く'));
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
    const button = element('button', options.onDevice ? copy('Ask the local AI', '機内AIに聞く') : copy('Ask Gemini', 'Geminiに聞く'));
    button.type = 'submit';
    const status = element('p', null, 'jt-compare-status');
    status.setAttribute('role', 'status');
    const output = element('div', null, 'jt-compare-answer');
    host.classList.add('jt-compare-question');
    host.replaceChildren(title, form, status, output);
    form.append(input, button);
    let example;
    if (options.example) {
      example = element('button', copy('Ask about Sam and Jordan', 'SamさんとJordanさんの違いを聞く'), 'jt-compare-example');
      example.type = 'button';
      example.addEventListener('click', () => {
        if (button.disabled) return;
        input.value = copy('Why could Sam’s claim move forward while Jordan’s stayed on hold?', 'なぜSamさんは進められて、Jordanさんは保留のままだったのですか？');
        submitQuestion(true);
      });
      host.insertBefore(example, status);
    }

    const stop = element('button', copy('Stop waiting', '待機を終了'), 'jt-compare-example');
    stop.type = 'button';
    stop.hidden = true;
    host.insertBefore(stop, output);
    let pending;
    stop.addEventListener('click', () => pending?.abort('stopped'));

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
          element('p', copy('After ', '補足後 ') + result.after_run_id));
        if (item.trace_id) meta.append(element('p', copy('Trace ', '判定記録 ') + item.trace_id));
        card.append(actions, meta);
        output.append(card);
      }
      if (result.passages?.length) {
        const citations = element('details', null, 'jt-compare-passages');
        citations.append(element('summary', copy('Read the cited passages', '回答の根拠となった原文を読む')));
        for (const passage of result.passages) citations.append(sourceFigure(passage));
        output.append(citations);
      }
      if (result.approval?.href) {
        output.append(recordedLink(copy('Open the approval record', '承認記録を開く'), result.approval.href));
      }
      const attribution = result.method === 'local_openvino'
        ? copy('Evidence selected by the local AI', '機内AIが根拠を選択しました')
        : ['record_lookup','record_lookup_local'].includes(result.method)
        ? copy('Checked against these records', '対象の比較記録を照合しました')
        : options.onDevice
        ? copy('Answer from the on-device service', 'SE100から回答を取得しました')
        : result.method === 'verified_gemini_plan'
        ? copy('Rechecked against these records using a previously verified Gemini lookup', '以前Geminiが選んだ確認条件で、今回の記録を再照合しました')
        : result.replayed ? copy('Saved Gemini answer', '保存済みのGemini回答')
        : copy('Evidence selected by Gemini', 'Geminiが根拠を選択しました');
      if (!options.onDevice && result.method === 'record_lookup_capacity') {
        status.textContent=copy('Saved comparison records · Gemini limit reached','保存済みの比較記録 · Gemini利用上限');
        return;
      }
      status.textContent = attribution + (result.model_version ? ' · ' + result.model_version : '');
    }

    let lastRequest;
    form.addEventListener('submit', event => {
      event.preventDefault();
      submitQuestion(false);
    });

    async function submitQuestion(compareAll) {
      const question = input.value.trim();
      if (!question || pending) return;
      const language = copy('en', 'ja');
      const caseId = compareAll ? undefined : options.selectedCase?.();
      const data = {question, language, selection: options.selection, ...(caseId ? {case_id: caseId} : {})};
      const signature = JSON.stringify(data);
      const key = lastRequest?.signature === signature ? lastRequest.key : crypto.randomUUID();
      lastRequest = {signature, key};
      const controller = new AbortController();
      pending = controller;
      const current = () => host.isConnected && form.parentElement === host && language === copy('en', 'ja');
      const sameScope = () => compareAll || caseId === options.selectedCase?.();
      const scopeChanged = copy('The selected case changed. Ask again about the new selection.',
        '対象案件が変わりました。現在の案件についてもう一度質問してください。');
      status.textContent = options.onDevice
        ? copy('Requesting the saved decision…', 'SE100に判断記録を問い合わせています…')
        : copy('Gemini is checking the saved comparison…', 'Geminiが保存済みの比較結果を確認しています…');
      output.replaceChildren();
      output.setAttribute('aria-busy', 'true');
      button.disabled = true;
      if (example) example.disabled = true;
      input.readOnly = true;
      const waiting = setTimeout(() => {
        if (!current()) return;
        stop.hidden = false;
        status.textContent = copy('Waiting for the answer. You can open the saved decisions now.',
          '回答を待っています。各案件の判断記録は今すぐ確認できます。');
        const list = document.getElementById(options.example ? 'expense-claim-overview' : 'results-table');
        if (list && !list.hidden) {
          const link = element('a', copy('View cases', '案件一覧を見る'));
          link.href = '#' + list.id;
          link.addEventListener('click', event => {
            event.preventDefault();
            (list.querySelector('button, summary, a') || list).focus();
            list.scrollIntoView({block: 'start'});
          });
          status.append(' ', link);
        }
      }, 8000);
      // The local worker allows 175 seconds for inference; also bound the session and response transfer.
      const deadline = setTimeout(() => controller.abort('timeout'), 195000);
      try {
        const response = await ask(data, key, options.ownerHeaders?.() || {}, controller.signal);
        if (['record_lookup_capacity','record_lookup_local'].includes(response.method)) lastRequest = null;
        if (current()) {
          if (sameScope()) render(response);
          else status.textContent = scopeChanged;
        }
      } catch (error) {
        if (!current()) return;
        if (error.received && error.message !== 'BUSY') lastRequest = null;
        if (!sameScope()) {
          status.textContent = scopeChanged;
        } else if (controller.signal.aborted) {
          status.textContent = controller.signal.reason === 'timeout'
            ? copy('The response timed out. You can submit the same question again.', '回答の受信がタイムアウトしました。同じ質問を再送できます。')
            : copy('Stopped waiting. You can send a question again.', '待機を終了しました。質問を再送できます。');
        } else if (error instanceof TypeError || error.message === 'SESSION') {
          status.textContent = copy('Could not reach the service. Check the connection and send the question again.',
            'サービスと通信できませんでした。接続を確認して、質問を再送してください。');
        } else if (['BUSY','MODEL_BUSY'].includes(error.message)) {
          status.textContent = copy('A request is already running. Please try again shortly.', '処理中の質問があります。少し待って再送してください。');
        } else if (error.message === 'REQUEST_INTERRUPTED') {
          status.textContent = copy('The previous answer was interrupted. Send the question again to start a new request.',
            '前回の回答処理が中断されました。質問を再送すると、新しく回答を取得します。');
        } else if (!options.onDevice && ['CALL_LIMIT', 'COST_LIMIT'].includes(error.message)) {
          status.textContent = copy('The Gemini usage limit was reached. You can still open each saved case.',
            'Geminiの利用上限に達しました。保存済みの案件は引き続き確認できます。');
        } else if (['INVALID_INPUT', 'COMPARISON_UNAVAILABLE', 'NOT_FOUND', 'HANDOVER_UNAVAILABLE'].includes(error.message)) {
          status.textContent = copy('This saved comparison is unavailable. Reopen the results and select a comparable pair.',
            'この比較を確認できません。結果を開き直し、照合できる検証を選んでください。');
        } else {
          status.textContent = options.onDevice
            ? copy('The on-device service could not verify an answer. You can still open each case record.',
              '回答の根拠を確認できませんでした。各案件の判断記録を確認できます。')
            : copy('Gemini could not answer this time. You can still open the saved case records.',
              '今回はGeminiから回答を取得できませんでした。各案件の保存記録は引き続き確認できます。');
        }
      } finally {
        clearTimeout(waiting);
        clearTimeout(deadline);
        pending = null;
        input.readOnly = false;
        button.disabled = false;
        if (example) example.disabled = false;
        stop.hidden = true;
        output.removeAttribute('aria-busy');
      }
    }
  }

  window.JTComparisonQuestions = {mount};
})();
