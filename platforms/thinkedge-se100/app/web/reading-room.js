(() => {
  const comparison = document.getElementById('expense-comparison');
  if (!comparison) return;
  const shortcuts = document.querySelector('.intake-shortcuts');
  const example = document.createElement('a');
  example.className = 'jt-home-record';
  example.href = '#expense-comparison';
  if (shortcuts) shortcuts.append(example);
  const back = document.createElement('a');
  back.className = 'jt-back';
  back.href = '#examples';
  back.hidden = true;
  comparison.querySelector('summary').after(back);
  const label = () => {
    back.textContent = document.documentElement.lang.startsWith('ja') ? '事例一覧に戻る' : 'All examples';
    example.textContent = document.documentElement.lang.startsWith('ja') ? '経費申請の判断記録を見る →' : 'View the expense claim decisions →';
  };
  function sync(event) {
    const dedicated = location.hash === '#expense-comparison';
    const entered = dedicated && document.body.dataset.jtView !== 'comparison';
    document.body.dataset.jtView = dedicated ? 'comparison' : 'workspace';
    back.hidden = !dedicated;
    if (dedicated) {
      comparison.open = true;
      const examples = document.getElementById('examples');
      if (examples) examples.hidden = false;
      if (entered && !event?.target?.closest?.('a[data-jt-case-proof]')) {
        if (event?.type === 'click') {
          const title = document.getElementById('expense-record-title');
          title.tabIndex = -1;
          title.focus({preventScroll:true});
        }
        requestAnimationFrame(() => window.scrollTo(0,0));
      }
    }
    const heading = comparison.querySelector('.jt-comparison-heading h2');
    if (heading) heading.setAttribute('aria-level', dedicated ? '1' : '2');
    label();
  }
  // The workspace opens the recording with pushState, which does not emit hashchange.
  window.addEventListener('click', event => {
    if (event.defaultPrevented && location.hash === '#expense-comparison' &&
        event.target.closest?.('a[href="#expense-comparison"]')) sync(event);
  });
  window.addEventListener('hashchange', sync);
  window.addEventListener('pageshow', sync);
  new MutationObserver(label).observe(document.documentElement,{attributes:true,attributeFilter:['lang']});
  sync();
})();