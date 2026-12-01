'use strict';
// Only interface literals are passed to copy()/template(). Data from the workspace is interpolated afterwards.
window.JTLocale = (() => {
  const translations = {...window.JTJaWorkflow, ...window.JTJaResults, ...window.JTJaStatic};
  const byTranslation = new Map(Object.entries(translations).map(([source,translated]) => [translated,source]));
  let language = window.JTLanguage.current;
  const authoredText = [], authoredAttributes = [];
  const tree = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (tree.nextNode()) {
    const node = tree.currentNode;
    if (Object.hasOwn(translations,node.nodeValue.trim())) authoredText.push([node,node.nodeValue]);
  }
  for (const element of document.querySelectorAll('[aria-label],[placeholder],[title],[alt]')) {
    for (const name of ['aria-label','placeholder','title','alt']) {
      const value = element.getAttribute(name);
      if (value && Object.hasOwn(translations,value)) authoredAttributes.push([element,name,value]);
    }
  }
  function phrase(text) {
    const trimmed = text.trim();
    if (Object.hasOwn(translations,trimmed)) return text.replace(trimmed,() => translations[trimmed]);
    return text;
  }
  function copy(literal) {
    if (language !== 'ja' || !literal) return literal;
    if (Object.hasOwn(translations,literal.trim())) return phrase(literal);
    // Templates may end halfway through an element. Keep markup and machine-readable attributes intact.
    return literal.replace(/(^|>)([^<>]*)(?=<|$)/g,(_,boundary,words) => boundary + phrase(words))
      .replace(/\b(aria-label|placeholder|title)="([^"]*)"/g,(_,attr,words) => attr + '="' + phrase(words) + '"');
  }
  function render() {
    document.documentElement.lang = language;
    for (const [node,source] of authoredText) if (node.isConnected) node.nodeValue = language === 'ja' ? copy(source).replace(/([、。]) +$/,'$1') : source;
    for (const [element,name,source] of authoredAttributes) if (element.isConnected) element.setAttribute(name,copy(source));
    document.querySelectorAll('[data-workspace-lang]').forEach(b => b.setAttribute('aria-pressed',String(b.dataset.workspaceLang===language)));
  }
  document.querySelectorAll('[data-workspace-lang]').forEach(button => button.addEventListener('click',() => {
    if (language === button.dataset.workspaceLang) return;
    language = window.JTLanguage.select(button.dataset.workspaceLang);
    render();
    document.dispatchEvent(new Event('jt-language-change'));
  }));
  render();
  return {get language(){return language;}, copy, notice(text){ return copy(byTranslation.get(text) ?? text); }};
})();
