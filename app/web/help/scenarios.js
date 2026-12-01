(() => {
  const section = document.getElementById('what-if');
  const form = document.getElementById('scenario-form');
  const family = form.elements.family;
  const fields = document.getElementById('scenario-facts');
  const grid = fields.querySelector('.help-scenario-fields');
  const count = document.getElementById('scenario-count');
  const submit = document.getElementById('scenario-submit');
  const status = document.getElementById('scenario-status');
  const result = document.getElementById('scenario-result');
  const retry = document.getElementById('scenario-retry');
  const copy = JSON.parse(document.getElementById('scenario-messages').textContent);
  const language = document.documentElement.lang;
  const languageLinks = Array.from(document.querySelectorAll('.help-language a'), link => [link, link.href]);
  let families = [];
  let pending;
  let retryAction;
  let handoff;

  function node(tag, text) {
    const element = document.createElement(tag);
    element.textContent = text;
    return element;
  }

  function caseURL(base, id) {
    const url = new URL(base);
    url.searchParams.delete('answer');
    url.searchParams.set('case', id);
    url.hash = 'what-if';
    return url;
  }

  function clearResult() {
    pending?.abort();
    result.hidden = true;
    result.replaceChildren();
    retry.hidden = true;
    status.textContent = '';
    for (const [link, base] of languageLinks) link.href = base;
  }

  async function request(params, signal) {
    const url = new URL(form.action);
    url.search = new URLSearchParams({...params, lang: language});
    const response = await fetch(url, {signal, headers: {Accept: 'application/json'}});
    if (!response.ok) throw new Error('Scenario request failed');
    return response.json();
  }

  function selectedFamily() {
    return families.find(item => item.id === family.value);
  }

  function showFields(choices = {}) {
    clearResult();
    grid.replaceChildren();
    const workflow = selectedFamily();
    fields.hidden = submit.hidden = count.hidden = !workflow;
    if (!workflow) return;
    const size = Number(workflow.count).toLocaleString(language);
    count.textContent = copy.count.replace('{count}', size);
    for (const field of workflow.fields) {
      const label = node('label', field.label);
      const select = document.createElement('select');
      select.name = field.id;
      select.required = true;
      select.add(new Option(copy.choose, ''));
      for (const option of field.options) select.add(new Option(option.label, option.value));
      const value = choices[field.id];
      if (value != null && field.options.some(option => String(option.value) === String(value))) {
        select.value = String(value);
      }
      label.append(select);
      grid.append(label);
    }
  }

  function render(data) {
    const workflow = selectedFamily();
    const heading = node('h3', copy.outcome);
    const outcome = node('p', data.answer);
    outcome.className = 'help-case-outcome';
    result.append(heading);
    if (data.before) {
      const comparison = document.createElement('dl');
      comparison.className = 'help-case-comparison';
      comparison.append(node('dt', copy.before), node('dd', data.before.answer),
                        node('dt', copy.after), node('dd', data.answer));
      result.append(comparison, node('p', data.changed ? copy.changed : copy.same));
    } else result.append(outcome);
    result.append(node('h4', copy.reason), node('p', data.reason));
    const rules = data.decision.rule_ids || [];
    result.append(node('h4', rules.length ? copy.rules : copy.code),
                  node('p', rules.length ? rules.join(', ') : data.decision.action_id || copy.default_rule));
    const facts = document.createElement('details');
    const factList = document.createElement('dl');
    factList.className = 'help-case-comparison';
    facts.className = 'help-ask-decision';
    facts.append(node('summary', copy.case));
    for (const field of workflow.fields) {
      const option = field.options.find(item => String(item.value) === String(data.choices[field.id]));
      if (option) factList.append(node('dt', field.label), node('dd', option.label));
    }
    facts.append(factList);
    result.append(facts);
    const sources = document.createElement('ul');
    for (const source of data.sources) {
      const url = new URL(source.url, location.href);
      if (url.protocol !== 'https:' && url.origin !== location.origin) continue;
      const link = node('a', source.label);
      link.href = url;
      const item = document.createElement('li');
      item.append(link);
      sources.append(item);
    }
    if (sources.childElementCount) result.append(node('h4', copy.sources), sources);
    const permalink = node('a', copy.permalink + ' · ' + data.id);
    permalink.href = caseURL(location.href, data.id);
    permalink.className = 'help-case-link';
    result.append(permalink);
    for (const [link, base] of languageLinks) link.href = caseURL(base, data.id);
    result.hidden = false;
    return heading;
  }

  async function evaluate(params, focus) {
    clearResult();
    const controller = new AbortController();
    pending = controller;
    const active = document.activeElement;
    status.textContent = copy.evaluating;
    try {
      const data = await request(params, controller.signal);
      if (controller.signal.aborted) return;
      if (params.id) {
        family.value = data.family;
        // showFields clears previous requests; this request has finished.
        pending = undefined;
        showFields(data.choices);
      }
      const heading = render(data);
      status.textContent = '';
      if (focus && (active === document.activeElement || document.activeElement === document.body)) {
        heading.tabIndex = -1;
        heading.focus();
      }
    } catch (error) {
      if (controller.signal.aborted) return;
      status.textContent = copy.error;
      retry.hidden = false;
      retryAction = () => evaluate(params, true);
    }
  }

  function followHandoff(detail) {
    if (detail.scenario_id) {
      evaluate({id: detail.scenario_id}, true);
      return;
    }
    family.value = detail.scenario_family || '';
    showFields(detail.scenario_facts || {});
    const firstMissing = Array.from(grid.querySelectorAll('select')).find(select => !select.value);
    (firstMissing || (selectedFamily() ? submit : family)).focus();
  }

  async function load() {
    retry.hidden = true;
    status.textContent = copy.loading;
    try {
      const data = await request({});
      families = data.families;
      family.replaceChildren(new Option(copy.placeholder, ''));
      for (const item of families) family.add(new Option(item.label, item.id));
      form.hidden = false;
      status.textContent = '';
      const id = new URL(location.href).searchParams.get('case');
      if (handoff) followHandoff(handoff);
      else if (id) evaluate({id}, false);
    } catch (error) {
      status.textContent = copy.error;
      retry.hidden = false;
      retryAction = load;
    }
  }

  family.addEventListener('change', () => showFields());
  grid.addEventListener('change', clearResult);
  form.addEventListener('submit', event => {
    event.preventDefault();
    if (form.reportValidity()) evaluate(Object.fromEntries(new FormData(form)), true);
  });
  retry.addEventListener('click', () => retryAction());
  document.addEventListener('jt:help-scenario', event => {
    handoff = event.detail;
    if (families.length) followHandoff(handoff);
    else section.scrollIntoView();
  });
  section.hidden = false;
  load();
})();
