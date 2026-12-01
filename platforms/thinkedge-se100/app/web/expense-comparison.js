/* Read-only view shared by the workspace and the recorded walkthrough. */
window.JTExpenseComparison = (() => {
  const escape = value => String(value ?? '').replace(/[&<>"']/g, c =>
    ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'}[c]));
  const completed = action => ['ready_for_approval', 'ready_for_business_approval'].includes(action);
  const held = action => ['hold_case', 'hold'].includes(action);
  const japanese = () => window.JTLocale?.language === 'ja';
  const text = (en, ja) => japanese() ? ja : en;
  const evidenceText = (value, tag) => JTEvidenceText.html(value, {
    language: japanese() ? 'ja' : 'en', tag, originalLanguage: 'en'
  });
  const paymentStatus = value => japanese() && value === 'PAID' ? '支払済み' : value;
  const bookingDocument = c => c.replay?.kind === 'BOOKING_CONFIRMATION_ONLY' ? c.replay.document : null;
  const beforeLabel = () => text('Initial decision','当初の判定');
  const afterLabel = () => text('Decision after clarification','補足後の判定');
  const managerApproval = () => text('Awaiting manager approval','上長の承認待ち');
  const hasBookingReplay = evidence => evidence.cases.some(c => bookingDocument(c));
  const holdoutReason = c => {
    if (c.id === 'expense_review_usd139_holdout_02' && c.after === 'return_for_correction' &&
        c.facts.claimed_amount === 424 && c.facts.receipt_employee_paid_amount === 264) {
      return text('Jamie claimed USD 424. The receipt shows that Jamie paid USD 264 and the company paid the remaining USD 160 in advance.',
                  '申請額は424米ドルです。領収書には Jamie 本人が支払った264米ドルと、会社の前払い160米ドルが記載されています。');
    }
    return handoff(c).reason;
  };
  const label = action => completed(action) ? text('Document check complete', '書類確認完了') :
    held(action) ? text('On hold','保留') : action === 'return_for_correction' ?
      text('Return for correction','修正のため差し戻し') : text('See recorded decision','記録した判断を確認');
  const openViews = new WeakMap();
  globalThis.document?.addEventListener?.('jt-language-change', () => {
    for (const host of document.querySelectorAll('[data-jt-expense-view]')) openViews.get(host)?.relabel();
  });

  function handoff(c) {
    if (bookingDocument(c)) {
      return {line: 11,
        reason: text('The only attachment is a hotel booking confirmation. The receipt for the stay is missing.',
                     '添付されたのはホテルの予約確認メールです。宿泊費の領収書が添付されていません。'),
        next: text('Ask the claimant to submit the hotel receipt.','申請者にホテルの領収書の提出を依頼します。')};
    }
    const review = {line: null, next: text('Review the saved reason and supporting evidence with the expense task owner before requesting a change.','経費担当者と記録された理由・根拠を確認してから、必要な修正を依頼してください。')};
    const f = c.facts || {};
    // The walkthrough uses display names. Execution traces retain the original field IDs.
    const field = (raw, display) => Object.hasOwn(f, raw) ? f[raw] : f[display];
    const claimant = f.claimant_name, guest = field('receipt_guest_name', 'guest_name');
    const claim = field('claimed_amount_usd', 'claimed_amount');
    const paid = field('employee_payment_amount_usd', 'receipt_employee_paid_amount');
    const status = field('employee_payment_status', 'receipt_payment_status');
    const knownText = value => typeof value === 'string' && value.trim().length > 0;
    const addressee = field('receipt_addressee_name', 'receipt_addressed_to');
    const datesMatch = ['start','end'].every(key => {
      const actual = field('receipt_stay_' + key, 'actual_' + key + '_date');
      return knownText(actual) && actual === field('approved_stay_' + key, 'approved_' + key + '_date');
    });
    if (completed(c.after)) {
      const ready = {line: 9, next: text('Send the checked documents to the manager for expense approval.','確認済みの書類を上長に回し、経費の承認を待ちます。')};
      if (addressee === claimant && knownText(claimant) && guest === claimant && datesMatch &&
          Number.isFinite(claim) && claim === paid && status === 'PAID')
        ready.reason = text('The receipt is addressed to ' + claimant + ', who is also the hotel guest. Both dates match the approved stay. The claim matches the employee payment of USD ' + paid.toFixed(2) + ' marked PAID.',
          '領収書の宛名と宿泊者はどちらも申請者の' + claimant + 'です。宿泊の開始日・終了日は承認済みの日程と一致し、申請額も支払済みの本人負担額 ' + paid.toFixed(2) + ' 米ドルと一致しています。');
      return ready;
    }
    const ids = c.rule_ids || [];
    const supports = (...rules) => !ids.length || ids.every(id => rules.includes(id));
    if (c.after === 'return_for_correction') {
      const guestDiffers = knownText(guest) && knownText(claimant) && guest !== claimant;
      const amountDiffers = Number.isFinite(claim) && Number.isFinite(paid) && status === 'PAID' && claim !== paid;
      if (guestDiffers && supports('expense_guest_mismatch') && (ids.length || !amountDiffers))
        return {line: 6, reason: text('The receipt names ' + guest + ' as the guest. The claim names ' + claimant + '.', '領収書の宿泊者は' + guest + '、申請者は' + claimant + 'です。'), next: text('Ask the employee to resolve the guest-name mismatch and resubmit the supporting document.', '本人に宿泊者名の不一致を確認し、根拠書類を再提出してもらいます。')};
      if (amountDiffers && supports('expense_company_amount_mismatch', 'expense_personal_amount_mismatch') && (ids.length || !guestDiffers))
        return {line: 8, reason: text('The claim is USD ' + claim.toFixed(2) + '. The employee payment marked PAID is USD ' + paid.toFixed(2) + '.', '申請額は ' + claim.toFixed(2) + ' 米ドル、支払済みと記録された本人負担額は ' + paid.toFixed(2) + ' 米ドルです。'), next: text('Return the claim to the employee to correct the amount and resubmit it.', '本人に差し戻し、申請額を修正して再提出してもらいます。')};
      return review;
    }
    if (!held(c.after)) return review;
    const datesChanged = ['start','end'].some(key => {
      const actual = field('receipt_stay_' + key, 'actual_' + key + '_date');
      const approved = field('approved_stay_' + key, 'approved_' + key + '_date');
      return knownText(actual) && knownText(approved) && actual !== approved;
    });
    if (datesChanged && supports('expense_changed_stay') && c.decision_origin !== 'APPROVED_RULE_DEFAULT')
      return {line: 5, reason: text('The hotel stay dates differ from the dates approved on the claim.', '実際の宿泊日程が、申請時に承認された日程と一致していません。'), next: text('Ask the manager to decide whether to approve the changed stay.', '変更後の宿泊日程を承認するか、上長に判断を依頼します。')};
    if (ids.length) return review;
    // An explicit null is evidence of a gap. An absent trace is not.
    const missing = c.missing_fields || [];
    const noPaid = paid === null || (paid === undefined && missing.some(x => ['employee_payment_amount_usd','receipt_employee_paid_amount'].includes(x)));
    const noStatus = status === null || (status === undefined && missing.some(x => ['employee_payment_status','receipt_payment_status'].includes(x)));
    const paymentRequest = noPaid && noStatus ? 'evidence showing the amount they paid and its payment status'
      : noPaid ? 'evidence showing the amount they paid' : 'evidence showing whether their payment was completed';
    if (noPaid || noStatus || (knownText(status) && status !== 'PAID'))
      return {line: 11, reason: noPaid && noStatus ? text('The receipt does not state the employee’s own payment amount or its status.','領収書に、本人が支払った金額と支払状況が記載されていません。')
        : noPaid ? text('The receipt does not state the employee’s own payment amount.','領収書に、本人が支払った金額が記載されていません。')
        : noStatus ? text('The receipt does not state the status of the employee’s payment.','領収書に、本人の支払状況が記載されていません。')
        : text('The employee payment is recorded as ' + status + '.', '本人の支払状況は「' + status + '」と記録されています。'),
        next: text('Ask the employee for ' + paymentRequest + '.',
          '本人に、' + (noPaid && noStatus ? '支払額と支払状況' : noPaid ? '支払額' : '支払いが完了したか') + 'を確認できる資料を提出してもらいます。') +
          (datesChanged ? text(' The changed stay also needs a manager’s decision before the document check can finish.','書類確認を終えるには、宿泊日程の変更についても上長の判断が必要です。') : '')};
    if (c.version === 0 && knownText(claimant) && claimant === addressee && claimant === guest &&
        Number.isFinite(claim) && claim === paid && status === 'PAID' && datesMatch)
      return {line: 10, reason: text('The receipt is addressed to the employee. The original instructions leave its acceptance open.', '領収書は本人宛てです。当初の手順には、本人宛ての領収書を受け付ける条件がありません。'), next: text('Ask the expense task owner when a receipt addressed to the employee can be accepted.', '本人宛ての領収書を受け付ける条件を経費担当者に確認します。')};
    return review;
  }
  const nextAction = c => handoff(c).next;

  function render(host, evidence) {
    const rendered = openViews.get(host);
    if (rendered?.evidence === evidence) { rendered.relabel(); return; }
    const cases = evidence.cases.filter(c => c.split === 'dev' && c.before && c.after);
    const gains = cases.filter(c => !completed(c.before) && completed(c.after));
    const groups = {
      all: cases,
      before: cases.filter(c => completed(c.before)),
      after: cases.filter(c => completed(c.after)),
      gained: gains,
      held: cases.filter(c => held(c.before) && held(c.after))
    };
    const titles = {
      all: ['All claims','すべての申請'], before: ['Complete before','説明前に完了'],
      after: ['Complete after','説明後に完了'], gained: ['Newly complete','新たに完了'],
      held: ['Still on hold','引き続き保留']
    };
    let group = 'all', selected = gains[0] || cases[0], selectedByUser = false;
    const onDevice = evidence.archive_origin === 'GOOGLE_CLOUD';
    const query = window.JTComparisonQuestions && evidence.scenario_id === 'PERSONAL_RECEIPT_139'
      ? document.createElement('section') : null;
    function mountQuestion() {
      if (!query) return;
      window.JTComparisonQuestions.mount(query, {
        example: true, selection: {kind: 'expense_demo'},
        onDevice,
        selectedCase: () => selectedByUser ? selected.id : undefined,
        open: (item, part) => {
          const chosen = cases.find(candidate => candidate.id === item.case_id);
          if (!chosen) return;
          group = 'all';
          selected = chosen;
          selectedByUser = true;
          paint();
          const details = host.querySelector('details[data-evidence="' + part + '"]');
          if (details) {
            details.open = true;
            details.querySelector('summary')?.focus();
            details.scrollIntoView({block: 'center'});
          }
        }
      });
    }
    if (query) query.lang = document.documentElement.lang;
    mountQuestion();
    const money = amount => amount == null ? text('Not stated','記載なし') :
      new Intl.NumberFormat('en-US', {style:'currency', currency:evidence.currency}).format(amount);

    function paint() {
      if (!selected) { host.textContent = text('No paired claims are available in this record.','この記録には前後を比較できる申請がありません。'); return; }
      const c = selected, f = c.facts, transfer = handoff(c);
      const booking = bookingDocument(c);
      const personal = evidence.scenario_id === 'PERSONAL_RECEIPT_139';
      const gained = gains.includes(c);
      const gapResolved = personal && gained && transfer.line === 9 && f.claimant_name === f.receipt_addressed_to;
      const companyCovered = personal && completed(c.before) && completed(c.after) &&
        c.note === 'The original policy covers this company-addressed receipt.';
      const info = booking ? [
        [text('Claimed amount','申請額'), money(f.claimed_amount)],
        [text('Attachment','添付資料'),text('Hotel booking confirmation email','ホテルの予約確認メール')],
        [text('Booking price','予約金額'),money(booking.booking_price_usd)],
        [text('Hotel receipt','宿泊費の領収書'),text('Not attached','未添付')]
      ] : [
        [text('Receipt addressed to','領収書の宛名'), f.receipt_addressed_to],
        [text('Hotel guest','宿泊者'), f.guest_name],
        [text('Claimed amount','申請額'), money(f.claimed_amount)],
        [text('Employee-paid amount','本人が支払った金額'), money(f.receipt_employee_paid_amount)],
        [text('Employee payment status','本人の支払状況'), paymentStatus(f.receipt_payment_status)],
        [text('Approved stay','承認済みの宿泊日程'), [f.approved_start_date,f.approved_end_date].join(' → ')],
        [text('Actual stay','実際の宿泊日程'), [f.actual_start_date,f.actual_end_date].join(' → ')]
      ];
      const englishReason = gained && f.claimed_amount != null && f.claimed_amount === f.receipt_employee_paid_amount && f.receipt_payment_status === 'PAID'
        ? c.note + ' The ' + money(f.claimed_amount) + ' claim matches the employee’s recorded payment.' : c.note;
      let reason = booking ? transfer.reason : englishReason;
      if (japanese()) {
        reason = transfer.reason || '判断の詳しい記載は、下の「判定と実行の記録」で確認できます。';
        if (gapResolved) reason = '当初の手順では本人宛ての領収書を受け付けられるか判断できませんでした。担当者が条件を明確にし、その条件を満たすと確認できました。' + reason;
        else if (companyCovered)
          reason = '会社宛ての領収書は当初から確認対象でした。申請額と、支払済みと記録された本人負担額（' + money(f.receipt_employee_paid_amount) + '）が一致しています。';
      }
      const sourceLines = (evidence.source || '').split(/\r?\n/);
      const guidanceLines = (evidence.human_text || '').split(/\r?\n/);
      const cited = [];
      const addQuote = (title,lines,number) => {
        if (!lines[number-1]) return;
        const version = lines === sourceLines ? evidence.source_hash : evidence.human_hash;
        const query = new URLSearchParams({lang: japanese() ? 'ja' : 'en', line: number});
        const original = /^[a-f0-9]{64}$/.test(version) ?
          '<a href="/api/v1/demo/expense/sources/' + version + '?' + escape(query.toString()) + '#passage" target="_blank" rel="noopener">' +
          text('Open the recorded source','原資料の該当箇所を開く') + '</a>' : '';
        cited.push('<figure><figcaption>' + escape(title) + '</figcaption>' + evidenceText(lines[number-1]) + original + '</figure>');
      };
      if (personal) {
        if (booking) cited.push('<figure><figcaption>'+text('Attached booking confirmation','添付された予約確認メール')+
          '</figcaption>'+evidenceText(booking.message.en)+'</figure>');
        if (companyCovered) addQuote(text('Company-addressed receipt · line 7','会社宛て領収書の条件 · 7行目'),sourceLines,7);
        const originalLine = gapResolved ? 10 : transfer.line;
        if (originalLine) addQuote(text('Initial procedure · line ','当初の手順 · ')+originalLine+text('','行目'),sourceLines,originalLine);
        if (gapResolved) {
          addQuote(text('Approved explanation · line 1','承認された説明 · 1行目'),guidanceLines,1);
          addQuote(text('Document check · line 9','書類確認の完了条件 · 9行目'),sourceLines,9);
        } else if (transfer.line === 11 || transfer.line === 5) {
          const line = transfer.line === 11 ? 4 : 5;
          addQuote(text('Approved explanation · line ','承認された説明 · ')+line+text('','行目'),guidanceLines,line);
        }
      }
      const pdf = booking?.pdf || window.JT_RECEIPT_FILES?.[c.id];
      const pdfLink = pdf && /^USD-[0-9]+(?:-R2)?\.pdf$/.test(pdf) ?
        '<a href="/assets/samples/receipts/' + escape(pdf) + '" target="_blank" rel="noopener">' +
        (booking ? text('Open claim and booking confirmation (PDF) ↗','申請書と予約確認メールを開く（英語原本・PDF）↗') :
          text('Open claim and hotel receipt (PDF) ↗','申請書とホテルの領収書を開く（英語原本・PDF）↗')) + '</a>' : '';
      const references = booking ? [[text('Case','案件ID'),c.id],
        [text('Case data hash','案件データのハッシュ'),c.replay.case_hash],
        [text('Initial reference rules hash','当初の参照ルールのハッシュ'),c.replay.domain_hashes.before],
        [text('Clarified reference rules hash','補足後の参照ルールのハッシュ'),c.replay.domain_hashes.after]] :
        [[text('Case','案件ID'),c.id],[text('Before run','説明前の実行ID'),evidence.baseline_run_id],
          [text('After run','説明後の実行ID'),c.run_id],[text('Decision trace','判定の記録ID'),c.trace_id]];
      const names = gains.map(x => x.facts.claimant_name).join(text(', ','、'));

      const summary = text('Same ' + cases.length + ' claims, same starting facts.' + (names ? ' ' + names + ' moved from hold to manager review.' : ''),
        '同じ' + cases.length + '件を、担当者の説明を加える前後で比べています。' + (names ? names + 'の申請が保留から上長の承認待ちに進みました。' : ''));
      host.innerHTML = `<div class="jt-claims">
        <div class="jt-comparison-heading"><a class="jt-back" href="#examples">${text('All examples','事例一覧に戻る')}</a>
          <h2 aria-level="${location.hash === '#expense-comparison' ? '1' : '2'}">${text('Expense claim decisions','経費申請の判断記録')}</h2>
          ${onDevice ? '<p class="muted">'+text('Saved Google Cloud run','Google Cloud版で実行し保存した記録')+'</p>' : ''}</div>
        <section class="jt-outcome" aria-label="${text('Before and after','説明前後の比較')}">
          <div><h3>${text('Document checks completed','書類確認が完了した申請')}</h3>
          <div class="jt-measures"><span><small>${text('Before','説明前')}</small><b>${groups.before.length}</b></span><i aria-hidden="true">→</i><span><small>${text('After','説明後')}</small><b>${groups.after.length}</b></span></div></div>
          <p>${escape(summary)}</p></section>
        <div class="jt-record-nav"><h3>${text('Claims and evidence','案件と判断の根拠')}</h3>${query ? '<a href="#comparison-question" data-jump-query>'+(onDevice ? text('Ask the local AI about these records','この記録について機内AIに聞く') : text('Ask Gemini about these records','この記録についてGeminiに聞く'))+' ↓</a>' : ''}</div>
        <div class="jt-filter" role="group" aria-label="${text('Filter the compared claims','比較する申請を絞り込む')}">${Object.entries(groups).map(([key,members]) =>
          `<button type="button" data-filter="${key}" aria-pressed="${group===key}" ${members.length?'':'disabled'}>${escape(text(...titles[key]))} <b>${members.length}</b></button>`).join('')}</div>
        <div class="jt-records"><div class="jt-list" role="group" aria-label="${text('Matching claims','該当する申請')}">${groups[group].map(x =>
          `<button type="button" data-record="${escape(x.id)}" aria-pressed="${x.id===c.id}"><strong>${escape(x.facts.claimant_name)}</strong><span class="jt-case-status"><small>${beforeLabel()}<b>${escape(label(x.before))}</b></small><small>${afterLabel()}<b>${escape(label(x.after))}</b></small></span></button>`).join('')}</div>
        <article class="jt-record"><h3>${escape(f.claimant_name)}</h3><dl class="jt-decision">
        <dt>${beforeLabel()}</dt><dd>${escape(label(c.before))}</dd>
        <dt>${afterLabel()}</dt><dd><strong>${escape(label(c.after))}</strong>${completed(c.after) ? ' · '+managerApproval() : ''}</dd>
        <dt>${text('Reason','理由')}</dt><dd>${escape(reason)}</dd><dt>${text('Next action','次の対応')}</dt><dd>${escape(transfer.next)}</dd></dl>
        <details data-evidence="case"><summary>${text('Claim, attachment and supporting facts','申請書・添付資料の記載')}</summary>${pdfLink}<dl class="jt-facts">${info.map(([k,v])=>
          `<dt>${escape(k)}</dt><dd>${escape(v ?? text('Not stated','記載なし'))}</dd>`).join('')}</dl></details>
        ${cited.length ? '<details data-evidence="citations"><summary>'+text('Read the passages behind this decision','この判断の根拠となる記載を読む')+'</summary>'+cited.join('')+'</details>' : ''}
        <details data-evidence="policy"><summary>${text('Expense policy and the owner’s approved clarification','経費の手順と担当者が承認した説明の全文')}</summary><h4>${text('Expense policy used in the first test','当初の検証で使った経費の手順')}</h4>
        ${evidenceText(evidence.source,'pre')}<h4>${text('Approved guidance · version ','承認された説明 · 版 ')}${escape(evidence.approval_version)}</h4>
        ${evidenceText(evidence.human_text,'pre')}<p>${text('Approved by ','承認した担当者 · ')}${escape(evidence.reviewer_name)}</p></details>
        <details data-evidence="record"><summary>${booking ? text('Recheck with the reference rules','参照ルールによる再検証') : text('Saved decision and run references','判定と実行の記録')}</summary>${booking ?
          '<p>'+text('This version of the claim was checked against both reference rule versions.','差し替えた提出資料で、補足前・補足後の参照ルールを再実行しました。')+'</p>' : evidenceText(c.explanation,'p')}
        <dl class="jt-facts">${references.map(([k,v])=>
          `<dt>${escape(k)}</dt><dd>${escape(v)}</dd>`).join('')}</dl></details></article></div></div>`;
      if (query) {
        query.id = 'comparison-question';
        host.querySelector('.jt-claims').append(query);
        host.querySelector('[data-jump-query]').addEventListener('click', event => {
          event.preventDefault();
          query.scrollIntoView({block:'start'});
          query.querySelector('input,textarea')?.focus({preventScroll:true});
        });
      }
    }
    function relabel() {
      const expanded = Array.from(host.querySelectorAll?.('details[open][data-evidence]') || [], el => el.dataset.evidence);
      const replacement = document.documentElement.lang;
      if (query && query.lang !== replacement) {
        const restore = JTLanguageContext.rememberQuestion(query);
        query.lang = replacement;
        mountQuestion();
        restore(query);
      }
      paint();
      for (const el of host.querySelectorAll?.('details[data-evidence]') || []) {
        if (expanded.includes(el.dataset.evidence)) el.open = true;
      }
    }
    host.setAttribute?.('data-jt-expense-view','');
    function openEvidence(caseId, part) {
      if (!['case','citations','policy','record'].includes(part)) return false;
      const match = cases.find(candidate => candidate.id === caseId);
      if (!match) return false;
      if (!groups[group].includes(match)) group = 'all';
      selected = match;
      selectedByUser = true;
      paint();
      const detail = [...host.querySelectorAll('details[data-evidence]')].find(el => el.dataset.evidence === part);
      const summary = detail?.querySelector('summary');
      if (!summary) return false;
      // A direct case link can open the inspector from its initially collapsed overview.
      for (let parent = detail.parentElement; parent; parent = parent.parentElement) {
        if (parent.tagName === 'DETAILS') parent.open = true;
      }
      detail.open = true;
      summary.setAttribute('aria-label', match.facts.claimant_name + ' · ' + summary.textContent);
      summary.focus({preventScroll:true});
      detail.scrollIntoView({block:'center'});
      return true;
    }
    openViews.set(host,{evidence,relabel,openEvidence});
    host.onclick = e => {
      const b = e.target.closest('button[data-filter],button[data-record]');
      if (!b || !host.contains(b)) return;
      if (b.dataset.filter) {
        group = b.dataset.filter;
        if (!groups[group].includes(selected)) selected = groups[group][0];
      } else {
        selected = groups[group].find(c => c.id === b.dataset.record);
        selectedByUser = true;
      }
      const attr = b.hasAttribute('data-filter') ? 'data-filter' : 'data-record';
      const key = b.getAttribute(attr);
      paint();
      Array.from(host.querySelectorAll('['+attr+']')).find(el => el.getAttribute(attr) === key)?.focus({preventScroll:true});
    };
    paint();
  }
  function matches(domain) {
    const saved=window.JT_DEMO_EVIDENCE;
    return Boolean(saved?.source_hash && domain?.source_hashes?.[saved.source_id] === saved.source_hash);
  }
  const openEvidence = (host, caseId, part) => openViews.get(host)?.openEvidence(caseId, part) || false;
  return {render, matches, handoff, nextAction, completed, openEvidence, paymentStatus, hasBookingReplay, holdoutReason};
})();
