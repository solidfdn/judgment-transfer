(() => {
  const controls = document.getElementById('ask-controls');
  const form = document.getElementById('ask-form');
  const query = form.elements.q;
  const status = document.getElementById('ask-status');
  const result = document.getElementById('ask-result');
  const copy = JSON.parse(document.getElementById('ask-messages').textContent);
  const scenarioCopy = JSON.parse(document.getElementById('scenario-messages').textContent);
  const languageLinks = Array.from(document.querySelectorAll('.help-language a'), link => [link, link.href]);
  let pending;

  function selectAnswer(id) {
    for (const [link, base] of languageLinks) {
      const url = new URL(base);
      url.searchParams.delete('case');
      url.searchParams.delete('answer');
      if (id) url.searchParams.set('answer', id);
      url.hash = 'ask-jt';
      link.href = url;
    }
    // A copied or reloaded answer URL contains only the published record ID.
    const here = new URL(location.href);
    here.searchParams.delete('case');
    if (id) here.searchParams.set('answer', id);
    else here.searchParams.delete('answer');
    here.hash = 'ask-jt';
    history.replaceState(history.state, '', here);
  }

  function editQuestion() {
    query.focus();
    query.setSelectionRange(query.value.length, query.value.length);
  }

  function action(label, activate, className = 'help-ask-action') {
    const button = node('button', label);
    button.type = 'button';
    button.className = className;
    button.addEventListener('click', activate);
    return button;
  }

  function node(tag, text) {
    const element = document.createElement(tag);
    element.textContent = text;
    return element;
  }

  function shareAnswer(id) {
    const url = new URL(location.pathname, location.origin);
    url.searchParams.set('lang', form.elements.lang.value);
    url.searchParams.set('answer', id);
    url.hash = 'ask-jt';
    const link = node('a', copy.permalink);
    link.href = url.href;
    link.className = 'help-answer-link';
    if (!navigator.clipboard?.writeText) return link;
    const button = action(copy.copy_link, async () => {
      try {
        await navigator.clipboard.writeText(url.href);
        if (!button.isConnected) return;
        button.textContent = copy.copied;
        status.textContent = copy.copied;
        status.classList.add('help-sr');
      } catch {
        // The browser's native link menu still offers Copy link.
        if (!button.isConnected) return;
        button.replaceWith(link);
        link.focus();
      }
    });
    return button;
  }

  function renderAnswer(match) {
    const heading = node('h3', match.question);
    const body = node('p', match.answer);
    body.className = 'help-ask-answer';
    result.append(heading, body);
    const sources = document.createElement('ul');
    sources.className = 'help-ask-sources';
    const evidenceFirst = [...match.sources].sort((a, b) => Number(a.is_qa_guide) - Number(b.is_qa_guide));
    for (const source of evidenceFirst) {
      let url;
      try { url = new URL(source.url); } catch { continue; }
      if (url.origin !== 'https://github.com' || url.username || url.password ||
          !/^\/solidfdn\/judgment-transfer\/blob\/[0-9a-f]{40}\//.test(url.pathname)) continue;
      const item = document.createElement('li');
      const link = node('a', source.label);
      link.href = url.href;
      link.target = '_blank';
      link.rel = 'noopener noreferrer';
      link.append(node('span', ' (' + copy.new_tab + ')'));
      link.lastElementChild.className = 'help-sr';
      item.append(link);
      if (source.location) item.append(node('small', source.location));
      sources.append(item);
    }
    if (sources.childElementCount) result.append(node('h4', copy.sources), sources);
    result.append(shareAnswer(match.id));
    return heading;
  }

  function renderChoices(data) {
    const heading = node('h3', data.matches.length === 1 ? copy.single_choice : copy.choices);
    const list = document.createElement('ul');
    list.className = 'help-ask-choices';
    for (const match of data.matches) {
      const item = document.createElement('li');
      const button = action(match.question, () => ask({id: match.id}, data), 'help-ask-option');
      button.dataset.topic = match.id;
      item.append(button);
      list.append(item);
    }
    result.append(heading, list);
    result.append(action(copy.edit, editQuestion));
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

  function render(data) {
    const canSimulate = Boolean(data.scenario_family || data.scenario_id);
    let heading;
    if (data.status === 'answered' && data.matches.length) {
      heading = renderAnswer(data.matches[0]);
    } else if (data.status === 'choices' && data.matches.length) {
      heading = renderChoices(data);
    } else if (data.status === 'unavailable') {
      heading = node('h3', canSimulate ? scenarioCopy.incomplete : copy.unavailable);
      result.append(heading);
      if (!canSimulate) {
        result.append(node('p', copy.refine_hint), action(copy.edit, editQuestion));
      }
    } else throw new Error('Unknown help response');
    if (canSimulate) {
      const open = node('button', scenarioCopy.handoff);
      open.className = 'help-ask-scenario';
      open.type = 'button';
      open.addEventListener('click', () => {
        document.dispatchEvent(new CustomEvent('jt:help-scenario', {detail: data}));
      });
      result.append(open);
    }
    renderDecision(data.decision, data.status);
    selectAnswer(data.status === 'answered' ? data.matches[0].id : null);
    return heading;
  }

  async function ask(params, previousChoices) {
    document.dispatchEvent(new Event('jt:help-asking'));
    if (pending) pending.abort();
    const controller = new AbortController();
    pending = controller;
    // A choice button may disappear while its answer loads.
    const initiator = document.activeElement;
    result.hidden = true;
    result.replaceChildren();
    status.after(result);
    if (new URL(location.href).searchParams.has('answer')) selectAnswer(null);
    status.classList.remove('help-sr');
    status.textContent = copy.loading;
    const url = new URL(form.action);
    url.search = new URLSearchParams({...params, lang: form.elements.lang.value});
    try {
      const response = await fetch(url, {signal: controller.signal, headers: {Accept: 'application/json'}});
      if (!response.ok) throw new Error('Help request failed');
      const data = await response.json();
      if (controller.signal.aborted) return;
      const heading = render(data);
      if (previousChoices && data.status === 'answered' && previousChoices.matches.length > 1) {
        const back = action(copy.return_choices, () => {
          result.replaceChildren();
          render(previousChoices);
          result.querySelector('[data-topic="' + data.matches[0].id + '"]')?.focus();
        });
        result.append(back);
      } else if (previousChoices && data.status === 'answered') {
        result.append(action(copy.edit, editQuestion));
      }
      if (params.id && !query.value && data.status === 'answered') query.value = data.matches[0].question;
      result.hidden = false;
      const active = document.activeElement;
      if ((active === initiator && controls.contains(active)) || (active === document.body && !initiator.isConnected)) {
        status.textContent = '';
        heading.tabIndex = -1;
        heading.focus();
      } else {
        status.textContent = heading.textContent;
        status.classList.add('help-sr');
      }
    } catch (error) {
      if (controller.signal.aborted) return;
      selectAnswer(null);
      status.textContent = copy.error;
      const retry = action(copy.retry, () => ask(params, previousChoices));
      result.replaceChildren(retry);
      result.hidden = false;
    } finally {
      if (pending === controller) pending = undefined;
    }
  }

  function cancelPending() {
    if (!pending) return;
    pending.abort();
    pending = undefined;
    status.textContent = '';
    // The previous result card was cleared when this request started.
    // A different panel may already own the current share URL.
    if (new URL(location.href).searchParams.has('answer')) selectAnswer(null);
  }
  document.addEventListener('jt:help-case-edit', cancelPending);
  query.addEventListener('input', cancelPending);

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
  const current = new URL(location.href);
  const ids = current.searchParams.getAll('answer');
  if (!current.searchParams.has('case') && ids.length === 1 && /^[QGEK]\d{2,3}$/.test(ids[0])) {
    const embedded = document.getElementById('ask-initial-data');
    if (embedded) {
      const data = JSON.parse(embedded.textContent);
      // A shared URL opens in reading order. New searches display their
      // response after the form. Neither transition overrides scroll history.
      controls.prepend(result);
      render(data);
      query.value = data.matches[0].question;
      result.hidden = false;
      document.getElementById('ask-initial')?.remove();
    } else {
      ask({id: ids[0]});
    }
  }
})();
