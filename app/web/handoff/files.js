'use strict';
globalThis.JTHandoffFiles = (() => {
  const isObject = v => v !== null && typeof v === 'object' && !Array.isArray(v);
  const isText = v => typeof v === 'string' && v.trim().length > 0;
  const hex = v => typeof v === 'string' && /^[\da-f]{64}$/u.test(v);
  const scalar = v => v === null || typeof v === 'string' || typeof v === 'boolean' || Number.isFinite(v);
  async function read(file) {
    if (!file || file.size === 0 || file.size > 2 * 1024 * 1024) throw Error('file');
    return JSON.parse(await file.text());
  }
  async function checksum(text) {
    const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(text));
    return Array.from(new Uint8Array(digest), x => x.toString(16).padStart(2,'0')).join('');
  }
  const answerHash = answer => checksum(JSON.stringify([answer.format,answer.packet_id,answer.request_sha256,
    answer.signature,answer.expected_action_id,answer.basis]));
  async function unpack(packet) {
    if (!isObject(packet) || packet.format !== 'JT_HANDOFF_REQUEST_V1' || !isText(packet.payload) ||
        !hex(packet.sha256) || !hex(packet.signature)) throw Error('request');
    if (await checksum(packet.payload) !== packet.sha256) throw Error('request');
    const item = JSON.parse(packet.payload);
    if (!isObject(item) || !isText(item.packet_id) || !isText(item.workflow_title) || !isText(item.title) ||
        !Number.isInteger(item.version) || !isObject(item.field_labels) || !isObject(item.facts) ||
        !isObject(item.initial_state) || !isText(item.default_action_label) || !Array.isArray(item.actions) ||
        !item.actions.length || !Array.isArray(item.rules)) throw Error('request');
    for (const [k,v] of [...Object.entries(item.facts), ...Object.entries(item.initial_state)]) {
      if (!Object.hasOwn(item.field_labels,k) || !isText(item.field_labels[k]) || !scalar(v)) throw Error('request');
    }
    if (!item.actions.every(a => isObject(a) && isText(a.action_id) && isText(a.label)) ||
        !item.rules.every(r => isObject(r) && isText(r.statement) && Array.isArray(r.source_refs) &&
          r.source_refs.every(s => isObject(s) && (isText(s.locator) || isObject(s.locator)) && typeof s.quote === 'string'))) throw Error('request');
    const operators=['eq','ne','gt','gte','lt','lte','in','exists'];
    for (const {when} of item.rules) {
      if(!when)continue;
      if(!isObject(when) || !['all','any'].every(group => Array.isArray(when[group]) && when[group].every(c =>
        isObject(c) && operators.includes(c.operator) && Object.hasOwn(item.field_labels,c.field_id) &&
        (Object.hasOwn(c,'rhs_field_id') ? Object.hasOwn(item.field_labels,c.rhs_field_id) :
          Array.isArray(c.value) ? c.value.every(scalar) : scalar(c.value))))) throw Error('request');
    }
    return item;
  }
  async function validAnswer(o) {
    const keys = ['format','packet_id','request_sha256','signature','expected_action_id','basis','answer_sha256'];
    return isObject(o) && o.format === 'JT_HANDOFF_ANSWER_V1' && Object.keys(o).length === keys.length &&
      keys.every(k => Object.hasOwn(o,k)) && isText(o.packet_id) && hex(o.request_sha256) && hex(o.signature) &&
      isText(o.expected_action_id) && isText(o.basis) && o.basis.length <= 2000 && hex(o.answer_sha256) && await answerHash(o) === o.answer_sha256;
  }
  function download(value, filename) {
    const a = document.createElement('a');
    const url = URL.createObjectURL(new Blob([JSON.stringify(value,null,2)],{type:'application/json'}));
    a.href = url; a.download = filename; document.body.append(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  return Object.freeze({read,unpack,validAnswer,answerHash,download});
})();
