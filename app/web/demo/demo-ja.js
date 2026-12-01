'use strict';
window.JTDemoJa = (() => {
  const chrome = [
    ['.demo-ask','JTに質問する <span aria-hidden="true">↗</span><span class="screen-reader">（新しいタブで開きます）</span>'],
    ['.demo-try','引き継ぎを体験する'],
    ['.workspace','業務画面を開く'],
    ['.intro .eyebrow','AIに業務を任せる前に'],
    ['.intro h1','判断に必要な条件を見つける。<br>AIに任せられる範囲を確かめる。'],
    ['.intro .lead','担当者の説明を加え、同じ案件をもう一度確認します。どの申請が先に進み、どこで人の判断が必要かをたどれます。'],
    ['#previous','戻る'],
    ['footer summary','この記録の根拠と検証範囲'],
    ['#record-note + p','Geminiが資料と担当者の説明から条件案を作ります。人が承認した後、Cloud Runが条件を適用し、Firestoreが判定と根拠を版ごとに保存します。'],
    ['footer a','過去の評価記録を開く']
  ].map(([selector, ja]) => {
    const node = document.querySelector(selector);
    return {node, ja, en:node.innerHTML};
  });
  const originalTitle = document.title;
  const text = (e, j) => document.documentElement.lang === 'ja' ? j : e;
  function language(lang) {
    document.documentElement.lang=lang;
    document.title=lang==='ja'?'Judgment Transfer｜担当者の説明で変わる判断':originalTitle;
    chrome.forEach(({node,ja,en})=>{node.innerHTML=lang==='ja'?ja:en;});
    document.querySelector('#steps').setAttribute('aria-label',text('Demo steps','デモの手順'));
    document.querySelectorAll('[data-demo-lang]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.demoLang===lang)));
  }
  const stepNames=['判断に足りない条件を探す','同じ4件の変化を確かめる','補足条件を他2件に適用'];
  const recorded = (value,tag='blockquote') => JTEvidenceText.html(value,{language:'ja',tag,originalLanguage:'en'});
  const documentText = (label,value,key) => detail(label,recorded(value,'pre'),key);
  function cite(e,line) {
    const value=e.source?.split(/\r?\n/)[line-1];
    return value?'<figure class="jt-citation"><figcaption>最初の経費手順・'+line+'行目</figcaption>'+recorded(value)+'</figure>':'';
  }
  function approved(e) {
    return '<p>本人宛ての領収書は、宛名と宿泊者名がどちらも申請者と一致し、宿泊の開始日・終了日が承認済みの日程と一致し、本人負担額とその支払済みの記載を確認できたときに受け付けます。</p>'+
      '<p class="approval-author">条件の第'+esc(e.approval_version)+'版を承認した担当者：'+esc(e.reviewer_name)+'</p>'+
      documentText('担当者の説明全文を読む',e.human_text,'guidance');
  }
  function factsJa(c) {
    const f=c.facts;
    const rows=[['申請者',f.claimant_name],['領収書の宛名',f.receipt_addressed_to],['宿泊者',f.guest_name],
      ['申請額',money(f.claimed_amount)],['本人の支払額',f.receipt_employee_paid_amount==null?null:money(f.receipt_employee_paid_amount)],
      ['支払状況',JTExpenseComparison.paymentStatus(f.receipt_payment_status)],['承認済みの宿泊日程',f.approved_start_date+' → '+f.approved_end_date],
      ['実際の宿泊日程',f.actual_start_date+' → '+f.actual_end_date]];
    return '<dl class="facts">'+rows.map(([k,v])=>'<div><dt>'+k+'</dt><dd>'+esc(v??'記載なし')+'</dd></div>').join('')+'</dl>';
  }
  function caseCard(e,c) {
    const f=c.facts, guidance=JTExpenseComparison.handoff(c);
    const completed=['ready_for_approval','ready_for_business_approval'].includes(c.after);
    const result=completed?'書類確認完了・上長の承認待ち':c.after==='return_for_correction'?'申請者に修正を依頼':'保留・確認待ち';
    const numbers=Number.isFinite(f.claimed_amount)&&Number.isFinite(f.receipt_employee_paid_amount);
    const comparison=numbers?'<dl class="holdout-amounts"><div><dt>申請額</dt><dd>'+esc(money(f.claimed_amount))+'</dd></div><div><dt>本人の支払額</dt><dd>'+esc(money(f.receipt_employee_paid_amount))+'</dd></div>'+
      (guidance.line===8?'<div><dt>差額</dt><dd>'+esc(money(Math.abs(f.claimed_amount-f.receipt_employee_paid_amount)))+'</dd></div>':'')+'</dl>':'';
    return '<article class="card holdout-record"><h3>'+esc(f.claimant_name)+'</h3><dl class="holdout-decision"><dt>結果</dt><dd><strong>'+result+'</strong></dd>'+
      '<dt>理由</dt><dd>'+esc(JTExpenseComparison.holdoutReason(c))+'</dd><dt>次の対応</dt><dd>'+esc(guidance.next)+'</dd></dl>'+comparison+receiptLink(c,'申請書とホテルの領収書を開く（英語原本）')+
      detail('判断に使った事実を確認する',factsJa(c))+detail('該当する経費手順と承認済みの条件を確認する',cite(e,guidance.line)+approved(e))+
      detail('判定理由と記録番号', recorded(c.explanation,'p')+'<dl class="facts"><div><dt>案件ID</dt><dd>'+esc(c.id)+'</dd></div><div><dt>実行ID</dt><dd>'+esc(c.run_id)+'</dd></div><div><dt>判定の記録ID</dt><dd>'+esc(c.trace_id)+'</dd></div></dl>')+'</article>';
  }
  function holdouts(e) {
    return '<div class="stage-heading"><h2>補足された条件を、他2件に適用</h2><p>Sam の事例で条件を決めたあと、Casey と Jamie の申請に同じ条件を適用しました。</p></div>'+
      '<div class="columns teaching-proof">'+e.cases.filter(c=>c.split==='holdout').map(c=>caseCard(e,c)).join('')+'</div>'+
      '<div class="handover-box"><h3>後任に渡す確認事項</h3><p>領収書で本人の支払額と支払済みの記載を照合します。支払いの資料が足りなければ申請者に依頼し、宿泊日程が変わっていれば上長に判断を依頼します。</p>'+
      '<div class="action-row"><button id="checklist" class="secondary">引き継ぎ用チェックリストを保存</button><a class="action-link" href="/">自分の業務で試す ↗</a></div><p id="download-status" class="note" role="status"></p></div>'+
      '<p class="note">この記録で確認したのは、架空の経費申請6件に対する判断です。</p>';
  }
  function study(e) {
    const rechecked=JTExpenseComparison.hasBookingReplay(e);
    document.querySelector('.recording').textContent=rechecked?'実行記録・参照ルールでの再検証':'承認済みの条件で実行した記録';
    const date=e.recorded_at?new Date(e.recorded_at).toLocaleDateString('ja-JP',{year:'numeric',month:'long',day:'numeric'}):'';
    $('demo-context').textContent='架空の経費申請の書類確認'+(date?' · '+date:'');
    $('scope').textContent='米ドル建ての経費申請を使った例です。条件の補足前後で同じ4件を比較し、補足された条件を他2件に適用しました。経費の最終承認は上長が行います。';
    $('protocol').textContent=rechecked?'承認済みの条件を適用した実行記録を参照しています。この画面の Jordan の申請は、差し替えた提出資料で補足前・補足後の参照ルールを再実行しました。':'同じコード・案件・初期状態で、承認済みの条件を適用しました。Geminiが質問と条件案を作り、担当者が承認しました。';
    $('record-note').textContent='記録担当：'+e.reviewer_name+' ／ 案件実行時のモデル呼び出し：'+e.model_calls+'回 ／ 記録された追加費用：'+e.incremental_cost_usd.toFixed(3)+'米ドル';
  }
  const checklist=['経費申請の書類確認｜引き継ぎ用チェックリスト','','申請者と宿泊者の氏名を照合する。','宿泊の開始日と終了日を、それぞれ承認済みの日程と照合する。','本人宛ての領収書では、宛名、宿泊者、日程が一致し、本人負担額と支払済みの記載がそろっていることを確認する。','申請額を、記載された本人の支払額と直接比較する。会社負担分を差し引いて本人負担額を推定しない。','額が一致しなければ申請者に修正を依頼する。','資料が足りなければ保留とし、宿泊日程の変更は上長に判断を依頼する。','','担当者の説明を承認した条件に基づく。経費の最終承認と支払いは書類確認の範囲外。'].join('\n');
  return {language,stepNames,holdouts,study,checklist};
})();
