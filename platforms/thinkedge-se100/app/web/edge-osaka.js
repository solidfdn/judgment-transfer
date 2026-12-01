const form = document.querySelector('[data-inference]');
if (form) {
  const status = form.querySelector('[role="status"]');
  const button = form.querySelector('button');
  form.addEventListener('submit', () => {
    status.hidden = false;
    button.disabled = true;
  });
  window.addEventListener('pageshow', () => {
    status.hidden = true;
    button.disabled = false;
  });
}
