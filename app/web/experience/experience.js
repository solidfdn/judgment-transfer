(() => {
  'use strict';

  const exhibit = window.JT_EXHIBIT;
  const stage = document.getElementById('stage');
  const progress = document.getElementById('progress');
  const liveSite = 'https://judgment-transfer-unql76xapq-an.a.run.app';
  const standalone = window.JT_STANDALONE || location.protocol === 'file:';
  const routes = ['proceed', 'request', 'escalate'];
  const copy = {
    en: {
      steps: ['The claim', 'The explanation', 'Your decisions', 'Review'],
      progress: 'Handover progress', skip: 'Skip to the case', related: 'Related pages',
      workspace: 'Open workspace', walkthrough: 'Original walkthrough', stage: 'Handover',
      initial: 'Expense handover', title: 'Can you take over this claim?',
      intro: 'Sam submitted a hotel receipt in his own name. The dates and payment match his claim. The written procedure covers receipts addressed to the company.',
      held: 'On hold', ready: 'Ready for business approval', firstDecision: 'Recorded decision',
      heldWhy: 'The procedure leaves one question open. When can a receipt in the employee’s name be accepted?',
      reveal: 'Read the owner’s explanation', originalHeading: 'What the procedure says',
      original: 'Original expense procedure', approved: 'Approved owner explanation', translation: '',
      sheet: 'Claim & receipt', applicant: 'Claimant', addressee: 'Receipt addressed to', guest: 'Hotel guest',
      claim: 'Amount claimed', paid: 'Paid by employee', status: 'Employee payment status', total: 'Hotel total',
      company: 'Company prepayment', approvedStay: 'Approved stay', actualStay: 'Hotel stay', empty: 'Not stated',
      settled: 'PAID', exhibitCaption: 'Transcribed from Sam’s claim and receipt · USD', practiceCaption: 'Fictional practice file · USD',
      pdf: 'Receipt PDF', afterKicker: 'Owner-approved guidance', afterTitle: 'The same receipt can move forward.',
      afterIntro: 'Sam’s documents stayed the same. The owner added the missing acceptance condition.',
      transition: 'Sam’s recorded precheck', changeWhy: 'His name appears as both addressee and guest. The dates match, and his stated, settled payment covers the claim.',
      practice: 'Decide three new claims', returnOriginal: 'Back to original claim', historical: 'Recorded comparison',
      historicalDetail: 'Across the same four claims, one completed the document check before the explanation and two completed it after. A manager still gives final business approval.',
      details: 'View the recorded evidence', beforeRun: 'Before run', afterRun: 'After run', trace: 'Sam’s decision trace',
      sourceHash: 'Procedure SHA-256', guidanceHash: 'Approved explanation SHA-256', guidanceTrace: 'Guidance trace', versions: 'Approved version', reviewer: 'Reviewed by',
      caseKicker: 'Independent practice', caseOf: 'Claim {n} of {total}', practiceTitle: 'Make the next decision.',
      practiceIntro: 'Read the claim and receipt. Choose who should act next. Compare all three decisions after you finish.',
      pick: 'Where should this claim go?', proceed: 'Send for business approval', request: 'Ask the employee for evidence', escalate: 'Refer an exception to the manager',
      proceedHint: 'The document check is complete.', requestHint: 'A document or payment detail is missing.', escalateHint: 'The approved trip and actual stay differ.',
      guidance: 'Consult the approved guidance', next: 'Next claim', previous: 'Previous claim', compare: 'Compare all decisions', backToGuidance: 'Back to explanation',
      resultsKicker: 'Practice review', resultsTitle: 'How did you decide?', matches: 'of the three choices matched the route supported by the approved guidance. Each case below shows the next person to act and the evidence for that route.',
      match: 'Matched', differ: 'Different route', yours: 'Your choice', expected: 'Guidance supports', reason: 'Evidence', who: 'Next step',
      showSource: 'Read the supporting passage', recordScope: 'Source and scope', retry: 'Try the three claims again', restart: 'Return to Sam’s claim',
      unavailable: 'The example data could not be opened. Reload this page or open the original walkthrough.'
    },
    ja: {
      steps: ['申請', '責任者の説明', '自分で判断', '答え合わせ'],
      progress: '引継ぎ体験の進行状況', skip: '案件へ移動', related: '関連ページ',
      workspace: 'ワークスペースを開く', walkthrough: '元の実行記録を見る', stage: '引継ぎ体験',
      initial: '宿泊費の引継ぎ', title: 'この経費申請、引き継げますか。',
      intro: 'Samさんのホテルの領収書は本人宛てです。日程と支払額は申請どおり。でも、手順書に受理条件が書いてあるのは会社宛ての領収書だけです。',
      held: '保留', ready: '書類確認完了・上長の承認へ', firstDecision: '実行記録の判定',
      heldWhy: '従業員宛ての領収書は、どんな条件なら受理できるのか。手順書にはこの判断が残っていました。',
      reveal: '業務責任者の説明を読む', originalHeading: '当初の手順書にはどう書いてあったか',
      original: '当初の経費手順書', approved: '業務責任者が承認した説明', translation: '・日本語訳',
      sheet: '申請書・領収書', applicant: '申請者', addressee: '領収書の宛名', guest: '宿泊者',
      claim: '申請額', paid: '本人の支払額', status: '本人の支払状況', total: 'ホテルの総額',
      company: '会社の前払額', approvedStay: '承認済みの日程', actualStay: '宿泊実績', empty: '記載なし',
      settled: '支払済み', exhibitCaption: 'Samさんの申請書・領収書から転記（金額は米ドル）', practiceCaption: '練習用の架空資料（金額は米ドル）',
      pdf: '領収書（英語原本・PDF）', afterKicker: '責任者が承認した判断条件', afterTitle: '同じ領収書を、次に回せる。',
      afterIntro: 'Samさんの提出書類は同じです。足りなかったのは、従業員宛ての領収書を受理する条件でした。',
      transition: 'Samさんの書類確認結果', changeWhy: '宛名と宿泊者がどちらも本人で、日程も一致します。本人負担分には支払済みの記載があり、申請額と同額でした。',
      practice: '初見の3件を判断する', returnOriginal: '元の申請に戻る', historical: '過去の実行記録',
      historicalDetail: '同じ4件を確認すると、書類確認が完了したのは説明の追加前が1件、追加後が2件でした。経費の最終承認は上長が行います。',
      details: '実行記録の出典を見る', beforeRun: '追加前の実行ID', afterRun: '追加後の実行ID', trace: 'Samさんの判定記録',
      sourceHash: '手順書のSHA-256', guidanceHash: '承認済み説明のSHA-256', guidanceTrace: '説明の作成記録', versions: '承認された版', reviewer: '承認者',
      caseKicker: '自分で判断する', caseOf: '全{total}件中 {n}件目', practiceTitle: '次に誰に渡しますか。',
      practiceIntro: '申請書と領収書の記載を照合し、次の対応を選んでください。3件すべて選び終えたら、根拠と照らし合わせます。',
      pick: 'この申請の次の対応', proceed: '書類確認を終え、上長の承認へ', request: '本人に証拠の追加を依頼', escalate: '例外を認めるか上長に確認',
      proceedHint: '提出書類が条件を満たす場合', requestHint: '書類や支払いの記載が不足している場合', escalateHint: '承認済みの日程と実績がずれている場合',
      guidance: '承認済みの説明を参照する', next: '次の申請へ', previous: '前の申請へ', compare: '3件の根拠を確認する', backToGuidance: '説明に戻る',
      resultsKicker: '答え合わせ', resultsTitle: 'あなたはどう判断しましたか。',
      matches: '件が、承認された条件に沿った対応と一致しました。各申請について、判断を分けた記載と、次に動く人を確認できます。',
      match: '判断が一致', differ: '判断が異なる', yours: 'あなたが選んだ対応', expected: '条件に沿った対応', reason: '判断の根拠', who: '次に行うこと',
      showSource: '根拠となる記載を読む', recordScope: '記録の出典と範囲', retry: '3件をもう一度試す', restart: 'Samさんの申請に戻る',
      unavailable: '事例データを読み込めませんでした。ページを再読み込みするか、元の実行記録を開いてください。'
    }
  };

  let lang = window.JTLanguage.current;
  let phase = 0;
  let caseIndex = 0;
  let answers = [];
  const t = key => copy[lang][key];
  const esc = value => String(value).replace(/[&<>"']/g, ch => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));
  const sitePath = path => {
    const target = new URL(path, standalone ? liveSite : location.href);
    target.searchParams.set('lang',lang);
    return target.href;
  };
  const link = (path, label) => '<a href="' + esc(sitePath(path)) + '" target="_blank" rel="noopener">' + esc(label) + ' <span aria-hidden="true">↗</span></a>';
  const button = (action, label, style = 'primary', arrow = false, disabled = false) =>
    '<button type="button" class="' + style + '" data-action="' + action + '"' + (disabled ? ' disabled' : '') + '>' + esc(label) + (arrow ? '<span aria-hidden="true">→</span>' : '') + '</button>';
  const primary = (action, key, disabled = false) => button(action, t(key), 'primary', true, disabled);
  const money = value => value == null ? t('empty') : new Intl.NumberFormat('en-US', {style:'currency',currency:'USD'}).format(value);
  const range = (start, end) => {
    if (!start || !end) return t('empty');
    const format = new Intl.DateTimeFormat(lang === 'ja' ? 'ja-JP' : 'en-US', {year:'numeric',month:'short',day:'numeric',timeZone:'UTC'});
    const a = new Date(start + 'T00:00:00Z'), b = new Date(end + 'T00:00:00Z');
    return format.formatRange ? format.formatRange(a, b) : format.format(a) + ' – ' + format.format(b);
  };

  function row(label, value, className = '') {
    return '<div class="fact ' + className + '"><dt>' + esc(t(label)) + '</dt><dd>' + esc(value) + '</dd></div>';
  }

  function folio(person, practice) {
    const facts = person.facts;
    let rows = row('addressee', facts.addressee) + row('guest', facts.guest) +
      row('approvedStay', range(facts.approvedStart, facts.approvedEnd)) + row('actualStay', range(facts.actualStart, facts.actualEnd));
    if (practice) rows += row('total', money(facts.total)) + row('company', money(facts.company));
    rows += row('paid', money(facts.paid)) + row('status', facts.status === 'PAID' ? t('settled') : (facts.status || t('empty'))) + row('claim', money(facts.claim), 'amount');
    return '<figure class="folio"><div class="folder"><article class="sheet"><header><span class="sheet-kicker">' + esc(t('sheet')) +
      '</span><span class="receipt-icon" aria-hidden="true"></span></header><p class="micro">' + esc(t('applicant')) + '</p><h2>' +
      esc(person.name) + '</h2><dl class="facts">' + rows + '</dl></article></div><figcaption><span>' +
      esc(t(practice ? 'practiceCaption' : 'exhibitCaption')) + '</span>' + (practice ? '' : link(person.pdf, t('pdf'))) + '</figcaption></figure>';
  }

  function passage(id) {
    const item = exhibit.passages[id];
    const source = t(id === 'original' ? 'original' : 'approved');
    const loc = lang === 'ja' ? item.locator.replace(/^line:(\d+)$/, '第$1行') : item.locator.replace(/^line:(\d+)$/, 'line $1');
    return '<div class="source"><blockquote>' + esc(item[lang]) + '</blockquote><cite>' + esc(source + ' · ' + loc + t('translation')) + '</cite></div>';
  }

  function details(label, content) {
    return '<details><summary>' + esc(label) + '</summary>' + content + '</details>';
  }

  function ctas(html) { return '<div class="ctas">' + html + '</div>'; }
  function heading(kicker, title, intro = '') {
    return '<p class="eyebrow">' + esc(kicker) + '</p><h1>' + esc(title) + '</h1>' + (intro ? '<p class="intro">' + esc(intro) + '</p>' : '');
  }

  function claim() {
    return '<section class="spread"><div>' + heading(t('initial'), t('title'), t('intro')) +
      '<div class="route-note"><strong>' + esc(t('firstDecision') + ' · ' + t('held')) + '</strong><p>' + esc(t('heldWhy')) + '</p></div>' +
      ctas(primary('explain', 'reveal')) + '</div>' + folio(exhibit.sam, false) + '</section>' +
      '<section class="section source-grid"><h2>' + esc(t('originalHeading')) + '</h2>' + passage('original') + '</section>';
  }

  function audit() {
    const a = exhibit.approval, sam = exhibit.sam;
    const fields = [['versions', a.version], ['reviewer', a.reviewer], ['beforeRun', sam.baselineRunId], ['afterRun', sam.afterRunId],
      ['trace', sam.traceId], ['guidanceTrace', a.guidanceTraceId], ['sourceHash', a.sourceHash], ['guidanceHash', a.guidanceHash]];
    return '<dl class="audit">' + fields.map(([key, value]) => '<div><dt>' + esc(t(key)) + '</dt><dd>' + esc(value) + '</dd></div>').join('') + '</dl>';
  }

  function explanation() {
    return '<section class="spread"><div>' + heading(t('afterKicker'), t('afterTitle'), t('afterIntro')) +
      '<div class="owner-words">' + passage('approved') + '<p class="legend-text">' + esc(t('reviewer') + ' · ' + exhibit.approval.reviewer + ' · v' + exhibit.approval.version) + '</p></div>' +
      ctas(primary('practice', 'practice') + button('original', t('returnOriginal'), 'plain')) + '</div><div>' +
      folio(exhibit.sam, false) + '</div></section><section class="section source-grid"><div><h2>' + esc(t('transition')) + '</h2><div class="after-tag"><span class="old-route">' +
      esc(t('held')) + '</span><span aria-hidden="true">→</span><span class="new-route">' + esc(t('ready')) + '</span></div></div><p>' +
      esc(t('changeWhy')) + '</p></section><aside class="record"><p><strong>' + esc(t('historical')) + '.</strong> ' + esc(t('historicalDetail')) + '</p>' + details(t('details'), audit()) + '</aside>';
  }

  function practice() {
    const person = exhibit.cases[caseIndex];
    const number = t('caseOf').replace('{n}', String(caseIndex + 1)).replace('{total}', String(exhibit.cases.length));
    const options = routes.map(route => {
      const chosen = answers[caseIndex] === route;
      return '<label class="option' + (chosen ? ' chosen' : '') + '"><input type="radio" name="route" value="' + route + '"' +
        (chosen ? ' checked' : '') + '><span><strong>' + esc(t(route)) + '</strong><small>' + esc(t(route + 'Hint')) + '</small></span></label>';
    }).join('');
    return '<header class="practice-head">' + heading(t('caseKicker') + ' · ' + number, t('practiceTitle')) + '<p class="legend-text">' + esc(t('practiceIntro')) +
      '</p></header><div class="practice-layout">' + folio(person, true) + '<div><fieldset class="choices"><legend>' + esc(t('pick')) + '</legend>' + options + '</fieldset>' +
      ctas(primary('next', caseIndex + 1 === exhibit.cases.length ? 'compare' : 'next', !answers[caseIndex]) +
        button('back', t(caseIndex ? 'previous' : 'backToGuidance'), 'plain')) +
      details(t('guidance'), '<div class="sources">' + ['approved','payment','dates'].map(passage).join('') + '</div>') + '</div></div>';
  }

  function result(person, index) {
    const chosen = answers[index], matches = chosen === person.route;
    const routesShown = '<dl class="outcomes"><div><dt>' + esc(t('yours')) + '</dt><dd>' + esc(t(chosen)) + '</dd></div><div><dt>' +
      esc(t('expected')) + '</dt><dd>' + esc(t(person.route)) + '</dd></div></dl>';
    const sources = '<div class="sources">' + person.passageIds.map(passage).join('') + '</div>';
    return '<article class="result"><header><h2>' + esc(person.name) + '</h2><span class="match' + (matches ? '' : ' different') + '">' +
      esc(t(matches ? 'match' : 'differ')) + '</span></header>' + routesShown + '<p><strong>' + esc(t('reason')) + '</strong> · ' + esc(person.reason[lang]) +
      '</p><p><strong>' + esc(t('who')) + '</strong> · ' + esc(person.next[lang]) + '</p>' + details(t('showSource'), sources) + '</article>';
  }

  function results() {
    const n = exhibit.cases.filter((person, i) => person.route === answers[i]).length;
    return '<header class="results-head">' + heading(t('resultsKicker'), t('resultsTitle')) + '</header><div class="score"><b>' + n + ' / ' + exhibit.cases.length +
      '</b><p>' + esc(t('matches')) + '</p></div><div class="results">' + exhibit.cases.map(result).join('') + '</div><section class="end">' +
      ctas(button('retry', t('retry'), 'secondary') + button('restart', t('restart'), 'plain')) +
      details(t('recordScope'), '<p class="help">' + esc(exhibit.provenance[lang]) + '</p>' + audit()) + '</section>';
  }

  function render(moveFocus = false) {
    document.documentElement.lang = lang;
    document.title = 'Judgment Transfer · ' + t('stage');
    document.getElementById('skip').textContent = t('skip');
    document.querySelectorAll('[data-lang]').forEach(node => node.setAttribute('aria-pressed', String(node.dataset.lang === lang)));
    if (standalone) document.querySelector('.jt-lockup').href = sitePath('/');
    const links = document.getElementById('links');
    links.setAttribute('aria-label', t('related'));
    links.innerHTML = link('/assets/demo/index.html', t('walkthrough')) + link('/', t('workspace'));
    progress.setAttribute('aria-label', t('progress'));
    progress.innerHTML = t('steps').map((step, i) => '<li' + (phase === i ? ' class="current" aria-current="step"' : (i < phase ? ' class="done"' : '')) +
      '>' + esc(step) + '</li>').join('');
    if (!exhibit) {
      stage.innerHTML = '<p class="error">' + esc(t('unavailable')) + '</p>';
      return;
    }
    stage.innerHTML = [claim, explanation, practice, results][phase]();
    if (moveFocus) {
      stage.focus({preventScroll:true});
      window.scrollTo(0, 0);
    }
  }

  document.querySelector('.language').addEventListener('click', event => {
    const target = event.target.closest('[data-lang]');
    if (!target || target.dataset.lang === lang) return;
    const restore = JTLanguageContext.details(stage);
    lang = window.JTLanguage.select(target.dataset.lang);
    render();
    restore();
  });

  stage.addEventListener('change', event => {
    const input = event.target;
    if (phase !== 2 || input.name !== 'route' || !routes.includes(input.value)) return;
    answers[caseIndex] = input.value;
    stage.querySelectorAll('.option').forEach(node => node.classList.toggle('chosen', node.contains(input)));
    stage.querySelector('[data-action="next"]').disabled = false;
  });

  stage.addEventListener('click', event => {
    const target = event.target.closest('[data-action]');
    if (!target || target.disabled) return;
    switch (target.dataset.action) {
      case 'explain': phase = 1; break;
      case 'original': phase = 0; break;
      case 'practice': phase = 2; break;
      case 'back':
        if (caseIndex) caseIndex--; else phase = 1;
        break;
      case 'next':
        if (phase !== 2 || !answers[caseIndex]) return;
        if (caseIndex + 1 < exhibit.cases.length) caseIndex++;
        else if (exhibit.cases.every((_, i) => routes.includes(answers[i]))) phase = 3;
        break;
      case 'retry': caseIndex = 0; answers = []; phase = 2; break;
      case 'restart': caseIndex = 0; answers = []; phase = 0; break;
      default: return;
    }
    render(true);
  });

  render();
})();
