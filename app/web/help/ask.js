(() => {
  const controls = document.getElementById('ask-controls');
  const form = document.getElementById('ask-form');
  const query = form.elements.q;
  const status = document.getElementById('ask-status');
  const result = document.getElementById('ask-result');
  const copy = JSON.parse(document.getElementById('ask-messages').textContent);
  const scenarioCopy = JSON.parse(document.getElementById('scenario-messages').textContent);
  let pending;

  function node(tag, text) {
    const element = document.createElement(tag);
    element.textContent = text;
    return element;
  }

  function renderAnswer(match) {
    const heading = node('h3', match.question);
    const body = node('p', match.answer);
    body.className = 'help-ask-answer';
    result.append(heading, body);
    const sources = document.createElement('ul');
    for (const source of match.sources) {
      const url = new URL(source.url, location.href);
      if (url.protocol !== 'https:' && url.origin !== location.origin) continue;
      const item = document.createElement('li');
      const link = node('a', source.label);
      link.href = url.href;
      item.append(link);
      sources.append(item);
    }
    if (sources.childElementCount) result.append(node('h4', copy.sources), sources);
    return heading;
  }

  function renderChoices(matches) {
    const heading = node('h3', copy.choices);
    const list = document.createElement('ul');
    list.className = 'help-ask-choices';
    for (const match of matches) {
      const item = document.createElement('li');
      const button = node('button', match.question);
      button.type = 'button';
      button.addEventListener('click', () => ask({id: match.id}));
      item.append(button);
      list.append(item);
    }
    result.append(heading, list);
    return heading;
  }

  function renderDecision(decision, outcome) {
    if (!decision || !Array.isArray(decision.rule_ids)) return;
    const details = document.createElement('details');
    details.className = 'help-ask-decision';
    const facts = document.createElement('dl');
    facts.append(node('dt', copy.policy), node('dd', decision.policy_version));
    if (decision.rule_ids.length) {
      facts.append(node('dt', copy.rules), node('dd', decision.rule_ids.join(', ')));
    }
    details.append(node('summary', copy.explain), node('p', copy.outcomes[outcome]), facts);
    result.append(details);
  }

  async function ask(params) {
    if (pending) pending.abort();
    const controller = new AbortController();
    pending = controller;
    // A choice button may disappear while its answer loads.
    const focusStartedInside = controls.contains(document.activeElement);
    result.hidden = true;
    result.replaceChildren();
    status.classList.remove('help-sr');
    status.textContent = copy.loading;
    const url = new URL(form.action);
    url.search = new URLSearchParams({...params, lang: form.elements.lang.value});
    try {
      const response = await fetch(url, {signal: controller.signal, headers: {Accept: 'application/json'}});
      if (!response.ok) throw new Error('Help request failed');
      const data = await response.json();
      if (controller.signal.aborted) return;
      const canSimulate = Boolean(data.scenario_family || data.scenario_id);
      let heading;
      if (data.status === 'answered' && data.matches.length) {
        heading = renderAnswer(data.matches[0]);
      } else if (data.status === 'choices' && data.matches.length) {
        heading = renderChoices(data.matches);
      } else if (data.status === 'unavailable') {
        heading = node('h3', canSimulate ? scenarioCopy.incomplete : copy.unavailable);
        result.append(heading);
      } else throw new Error('Unknown help response');
      renderDecision(data.decision, data.status);
      if (canSimulate) {
        const open = node('button', scenarioCopy.handoff);
        open.className = 'help-ask-scenario';
        open.type = 'button';
        open.addEventListener('click', () => {
          document.dispatchEvent(new CustomEvent('jt:help-scenario', {detail: data}));
        });
        result.append(open);
      }
      result.hidden = false;
      const active = document.activeElement;
      if (focusStartedInside && (active === document.body || controls.contains(active))) {
        status.textContent = '';
        heading.tabIndex = -1;
        heading.focus();
      } else {
        status.textContent = heading.textContent;
        status.classList.add('help-sr');
      }
    } catch (error) {
      if (!controller.signal.aborted) status.textContent = copy.error;
    }
  }

  form.addEventListener('submit', event => {
    event.preventDefault();
    query.value = query.value.trim();
    if (form.reportValidity()) ask({q: query.value});
  });
  for (const button of controls.querySelectorAll('[data-example]')) {
    button.addEventListener('click', () => {
      query.value = button.textContent;
      ask({id: button.dataset.example});
    });
  }
  controls.hidden = false;
})();
