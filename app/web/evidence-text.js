/* Present a translation without changing the evidence returned by the record. */
window.JTEvidenceText = (() => {
  'use strict';
  const jaScript = /[\p{Script=Hiragana}\p{Script=Katakana}\p{Script=Han}]/u;
  const escape = value => String(value ?? '').replace(/[&<>"']/g, ch =>
    ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'}[ch]));

  function translate(original) {
    const map = window.JTExpenseJa || {};
    const lines = original.trimEnd().split(/\r?\n/);
    if (lines.every(line => !line || Object.hasOwn(map, line)))
      return lines.map(line => map[line] || '').join('\n');
    return window.JTReviewEvidenceJa?.translate(original) || null;
  }

  function html(original, options = {}) {
    if (!original) return '';
    const {language=document.documentElement.lang, tag='blockquote', className='', translation, originalLanguage} = options;
    const block = (value, lang) => '<'+tag+(className?' class="'+escape(className)+'"':'')+
      (lang?' lang="'+escape(lang)+'"':'')+' dir="auto">'+escape(value)+'</'+tag+'>';
    if (language !== 'ja' || jaScript.test(original)) return block(original, originalLanguage);
    const japanese = translation || translate(original);
    if (!japanese && !/[A-Za-z]/.test(original)) return block(original, originalLanguage);
    const primary = japanese
      ? '<small>日本語訳</small>'+block(japanese, 'ja')
      : '<p>この記載は原文で確認できます。</p>';
    return '<div class="jt-evidence-text">'+primary+
      '<details><summary>原文を読む</summary>'+block(original, originalLanguage)+'</details></div>';
  }

  function node(original, options) {
    const container = document.createElement('template');
    container.innerHTML = html(original, options);
    return container.content.firstElementChild || document.createTextNode('');
  }
  return {html, node};
})();
