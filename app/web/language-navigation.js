'use strict';

// Page navigation carries the choice even in a new tab or when storage is unavailable.
window.JTLanguage = (() => {
  const preference = 'jt-workspace-language';
  const isLanguage = value => value === 'ja' || value === 'en';
  const url = new URL(location.href);
  const requested = url.searchParams.get('lang');
  let saved;
  try {
    saved = localStorage.getItem(preference);
    if (!isLanguage(saved)) saved = localStorage.getItem('jt-experience-language');
  } catch (_) { /* A language in the URL still works without storage. */ }
  let current = isLanguage(requested) ? requested : isLanguage(saved) ? saved : 'en';

  function syncPage() {
    document.documentElement.lang = current;
    try { localStorage.setItem(preference, current); } catch (_) {}
    const here = new URL(location.href);
    if (here.searchParams.get('lang') !== current && /^https?:$/.test(here.protocol)) {
      here.searchParams.set('lang', current);
      history.replaceState(history.state, '', here);
    }
  }

  function localizeLink(anchor) {
    const raw = anchor.getAttribute('href');
    if (!raw || raw.startsWith('#') || anchor.hasAttribute('download')) return;
    let target;
    try { target = new URL(raw, document.baseURI); } catch (_) { return; }
    if (target.origin !== location.origin || !/^https?:$/.test(target.protocol)) return;
    // PDFs, original files, and API/download links retain their source URLs.
    if (!['/', '/review', '/review/'].includes(target.pathname) &&
        !/^\/help\/(?:[a-z-]+(?:\/[a-z-]+)?)?$/.test(target.pathname) &&
        !/^\/assets\/(?:index\.html|(?:review|demo|experience|handoff|approval)\/index\.html)$/.test(target.pathname)) return;
    if (target.searchParams.get('lang') === current) return;
    target.searchParams.set('lang', current);
    anchor.setAttribute('href', target.pathname + target.search + target.hash);
  }

  function localizeTree(element) {
    if (element.nodeType !== Node.ELEMENT_NODE) return;
    if (element.matches('a[href]')) localizeLink(element);
    element.querySelectorAll('a[href]').forEach(localizeLink);
  }

  function select(language) {
    if (!isLanguage(language)) return current;
    current = language;
    syncPage();
    localizeTree(document.documentElement);
    return current;
  }

  syncPage();
  localizeTree(document.documentElement);
  const observer = new MutationObserver(changes => {
    for (const change of changes) {
      if (change.type === 'attributes') localizeLink(change.target);
      else change.addedNodes.forEach(localizeTree);
    }
  });
  observer.observe(document.documentElement, {subtree:true, childList:true, attributes:true, attributeFilter:['href']});
  return {get current(){return current;}, select};
})();
