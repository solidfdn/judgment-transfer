/* A case-specific invitation resolves to the cited record even after browsing other cases. */
window.JTEntryProof = (() => {
  function bind(container, {host, reveal}) {
    container.addEventListener('click', event => {
      const link = event.target.closest?.('a[data-jt-case-proof]');
      if (!link || !container.contains(link) || event.defaultPrevented ||
          event.button > 0 || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
      event.preventDefault();
      reveal(link);
      const evidence = window.JT_DEMO_EVIDENCE;
      const view = window.JTExpenseComparison;
      if (evidence && Array.isArray(evidence.cases) && view) {
        if (!host.hasAttribute('data-jt-expense-view')) view.render(host, evidence);
        if (view.openEvidence(host, link.dataset.jtCaseProof, 'citations')) return;
      }
      // Keep the user's current selection intact when the cited record cannot be opened.
      let notice = host.querySelector('.entry-proof-notice');
      if (!notice) {
        notice = document.createElement('p');
        notice.className = 'entry-proof-notice';
        notice.tabIndex = -1;
        notice.setAttribute('role','status');
        host.prepend(notice);
      }
      notice.textContent = document.documentElement.lang === 'ja'
        ? 'この比較記録では、案内した案件の根拠を確認できません。'
        : 'The cited case evidence is unavailable in this comparison.';
      notice.focus();
    });
  }
  return {bind};
})();
