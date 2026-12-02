// Public help evidence is served from the same JT deployment as the answer.
function jtHelpSourceURL(path) {
  if (typeof path !== 'string') return null;
  try {
    const url = new URL(path, location.href);
    if (url.origin === location.origin && !url.username && !url.password &&
        /^\/help\/sources\/[a-f0-9]{32}$/.test(url.pathname)) return url;
  } catch { /* Ignore malformed or unsupported references. */ }
  return null;
}

(() => {
  const returnButton = document.querySelector('[data-return-tab]');
  if (returnButton) {
    returnButton.hidden = false;
    returnButton.addEventListener('click', () => {
      window.close();
      // Browsers can keep a manually opened tab alive. The return instructions remain readable.
      document.querySelector('[data-return-guide]')?.focus();
    });
  }
  const example = document.querySelector('[data-case-example]');
  if (example) example.hidden = false;
})();
