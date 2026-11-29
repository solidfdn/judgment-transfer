(() => {
  const comparison = document.getElementById('expense-comparison');
  if (!comparison) return;
  const shortcuts = document.querySelector('.intake-shortcuts');
  const example = document.createElement('a');
  example.className = 'jt-home-record';
  example.href = '#expense-comparison';
  if (shortcuts) shortcuts.append(example);
  const label = () => {
    example.textContent = document.documentElement.lang.startsWith('ja') ? '経費申請の判断記録を見る →' : 'View the expense claim decisions →';
  };
  function sync() {
    const dedicated = location.hash === '#expense-comparison';
    const entered = dedicated && document.body.dataset.jtView !== 'comparison';
    document.body.dataset.jtView = dedicated ? 'comparison' : 'workspace';
    if (dedicated) {
      comparison.open = true;
      const examples = document.getElementById('examples');
      if (examples) examples.hidden = false;
      if (entered) requestAnimationFrame(() => window.scrollTo(0,0));
    }
    const heading = comparison.querySelector('.jt-comparison-heading h2');
    if (heading) heading.setAttribute('aria-level', dedicated ? '1' : '2');
    label();
  }
  window.addEventListener('hashchange', sync);
  window.addEventListener('pageshow', sync);
  new MutationObserver(label).observe(document.documentElement,{attributes:true,attributeFilter:['lang']});
  sync();
})();