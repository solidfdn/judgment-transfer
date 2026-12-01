/* Preserve only the presentation of the same loaded record during a language switch. */
window.JTLanguageContext = (() => {
  function details(container, key = (_, index) => index) {
    if (!container) return () => {};
    const open = new Set();
    container.querySelectorAll('details').forEach((item, index) => {
      if (item.open) open.add(key(item, index));
    });
    return () => container.querySelectorAll('details').forEach((item, index) => {
      if (open.has(key(item, index))) item.open = true;
    });
  }

  function resultKey(item, index) {
    if (item.id) return 'id:' + item.id;
    const task = item.closest('details[data-task]');
    if (!task) return 'other:' + index;
    const child = item === task ? -1 : [...task.querySelectorAll('details')].indexOf(item);
    return JSON.stringify([task.dataset.run, task.dataset.task, child]);
  }

  // Let the installed question component provide its current labels and callbacks.
  // The answer and citations are the exact original DOM nodes, including their source links.
  function rememberQuestion(host) {
    if (!host) return () => {};
    const input = host.querySelector('input,textarea');
    const draft = input?.value;
    const output = host.querySelector('.jt-compare-answer');
    const status = host.querySelector('.jt-compare-status');
    const answer = [...(output?.childNodes || [])];
    // A remounted form has no pending request of its own.
    const feedback = output?.getAttribute('aria-busy') === 'true' ? '' : status?.textContent;
    const answerLanguage = output?.lang || host.lang || document.documentElement.lang;
    return target => {
      if (!target) return;
      const nextInput = target.querySelector('input,textarea');
      if (nextInput && draft != null) nextInput.value = draft;
      const nextOutput = target.querySelector('.jt-compare-answer');
      if (answer.length && nextOutput) {
        for (const node of answer) {
          if (node.nodeType === 1 && !node.hasAttribute('lang')) node.lang = answerLanguage;
        }
        nextOutput.replaceChildren(...answer);
      }
      const nextStatus = target.querySelector('.jt-compare-status');
      if (nextStatus && feedback) {
        const original = document.createElement('span');
        original.lang = answerLanguage;
        original.textContent = feedback;
        nextStatus.replaceChildren(original);
      }
    };
  }
  // One press preserves the reply; a second press switches immediately.
  let queued;
  function clearQueue() {
    if (!queued) return;
    queued.observer.disconnect();
    queued.note.remove();
    queued = undefined;
  }
  document.addEventListener('click', event => {
    const button = event.target.closest?.('button[data-workspace-lang],button[data-demo-lang]');
    if (!button) return;
    const target = button.dataset.workspaceLang || button.dataset.demoLang;
    if (queued) {
      const repeat = queued.button === button;
      clearQueue();
      if (repeat || target === document.documentElement.lang) return;
    }
    if (target === document.documentElement.lang ||
        !document.querySelector('.jt-compare-question .jt-compare-answer[aria-busy="true"]')) return;
    event.preventDefault();
    event.stopImmediatePropagation();
    const note = document.createElement('p');
    note.className = 'note';
    note.setAttribute('role','status');
    note.textContent = document.documentElement.lang === 'ja'
      ? '回答を受け取ると英語に切り替わります。回答を待たずに切り替えるには、もう一度 EN を選んでください。'
      : 'The page will switch to Japanese when the answer arrives. Choose JP again to switch without waiting.';
    (button.closest('header') || button.parentElement).after(note);
    const observer = new MutationObserver(() => {
      if (document.querySelector('.jt-compare-question .jt-compare-answer[aria-busy="true"]')) return;
      clearQueue();
      if (button.isConnected) button.click();
    });
    queued = {button, note, observer};
    observer.observe(document.body, {subtree:true, childList:true, attributes:true, attributeFilter:['aria-busy']});
  }, true);
  return {details, resultKey, rememberQuestion};
})();
