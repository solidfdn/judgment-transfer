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
