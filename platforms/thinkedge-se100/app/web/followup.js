'use strict';

// Notes describe work performed by people after a saved case attempt.
window.JTFollowup = (() => {
  const drafts = new Map();
  const label = (en, ja) => window.JTLocale?.language === 'ja' ? ja : en;
  function node(tag, text) {
    const element = document.createElement(tag);
    if (text !== undefined) element.textContent = text;
    return element;
  }

  function panelFor(runId, task) {
    const path = '/runs/' + encodeURIComponent(runId) + '/tasks/' + encodeURIComponent(task.task_id) + '/followups';
    const panel = node('details');
    panel.className = 'case-followup';
    panel.dataset.followupTask = task.task_id;
    const summary = node('summary', label('Follow-up on this case', 'その後の対応'));
    const status = node('p');
    status.setAttribute('role', 'status');
    const help = node('p', label('Record the work people did after this result and who acts next.','この判断の後に人が行った対応と、次の担当を記録します。'));
    const list = node('ol');
    const form = node('form');
    form.hidden = true;
    const inputs = {};
    const draft = drafts.get(path) || {};
    const fields = [
      ['author', label('Recorded by','記録した担当者'), 'input', 120],
      ['note', label('What happened after the decision?','その後、どのように対応しましたか'), 'textarea', 2000],
      ['next_owner', label('Next person or team (optional)','次の担当者・担当部署（任意）'), 'input', 120]
    ];
    for (const [key, caption, tag, maxLength] of fields) {
      const field = node('label', caption);
      const input = node(tag);
      input.maxLength = maxLength;
      input.name = key;
      input.required = key !== 'next_owner';
      input.value = draft[key] || '';
      if (tag === 'textarea') input.rows = 2;
      input.oninput = () => {draft[key] = input.value; drafts.set(path, draft);};
      inputs[key] = input;
      field.append(input);
      form.append(field);
    }
    const save = node('button', label('Save follow-up','対応を記録する'));
    save.type = 'submit';
    save.className = 'secondary';
    form.append(save);
    panel.append(summary, help, list, form, status);
    let loaded = false, loading = false;

    function render(record) {
      const entries = [...record.entries].reverse();
      list.replaceChildren();
      for (const item of entries) {
        const line = node('li');
        const time = node('time', new Date(item.recorded_at).toLocaleString(window.JTLocale?.language || 'en', {timeZoneName:'short'}));
        time.dateTime = item.recorded_at;
        const byline = node('p', item.author + ' · ');
        byline.append(time);
        line.append(byline, node('p', item.note));
        if (item.next_owner) line.append(node('p', label('Next: ','次の担当：') + item.next_owner));
        list.append(line);
      }
      form.hidden = entries.length >= record.limit;
      status.textContent = form.hidden ? label('The limit of 20 follow-ups has been reached.', '記録上限の20件に達しました。')
        : entries.length ? '' : label('No follow-up has been recorded yet.', 'この案件の対応はまだ記録されていません。');
    }

    panel.addEventListener('toggle', async () => {
      if (!panel.open || loading || loaded) return;
      loading = true;
      status.textContent = label('Loading follow-ups…','対応の記録を読み込み中…');
      try {
        const record = await api(path, null, 'GET');
        loaded = true;
        render(record);
      } catch (error) {
        status.textContent = error.message;
      } finally {loading = false;}
    });
    form.onsubmit = async event => {
      event.preventDefault();
      if (save.disabled || !form.reportValidity()) return;
      const values = Object.fromEntries(Object.entries(inputs).map(([key, input]) => [key, input.value.trim()]));
      if (!values.author || !values.note) {
        status.textContent = label('Enter the person who recorded this and a follow-up note.', '記録した担当者名と対応内容を入力してください。');
        return;
      }
      const serial = JSON.stringify(values);
      if (draft.signature !== serial) Object.assign(draft, {signature:serial, key:crypto.randomUUID()});
      drafts.set(path, draft);
      save.disabled = true;
      form.inert = true;
      try {
        const record = await api(path, values, 'POST', draft.key);
        drafts.delete(path);
        for (const key of Object.keys(draft)) delete draft[key];
        form.reset();
        render(record);
        if (!form.hidden) status.textContent = label('Follow-up saved.', '対応を記録しました。');
      } catch (error) {
        status.textContent = error.message;
      } finally {save.disabled = false; form.inert = false;}
    };
    return panel;
  }

  function mount(view) {
    const rows = document.querySelectorAll('#results-table tr[data-result-group]');
    view.tasks.forEach((task,index) => {
      const cell = rows[index]?.lastElementChild;
      if (cell && ['COMPLETED','FAILED','CANCELLED'].includes(task.status)) cell.append(panelFor(view.run.run_id, task));
    });
  }
  return {mount};
})();
