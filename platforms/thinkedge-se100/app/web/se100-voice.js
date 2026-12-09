/* The browser records mono audio and sends bounded PCM to the same SE100 session. */
'use strict';
(() => {
  const tr = (en, ja) => document.documentElement.lang === 'ja' ? ja : en;
  const label = () => tr('Voice input', '音声入力');
  const maxSeconds = 45;
  const targetRate = 16000;
  const inputs = '#goal, #initial-explanation, #condition-chat-question, #ask-query';
  const supported = window.isSecureContext && navigator.mediaDevices?.getUserMedia &&
    window.AudioContext && window.AudioWorkletNode && window.OfflineAudioContext &&
    typeof HTMLDialogElement !== 'undefined';
  const seen = new WeakSet();
  let active;
  const el = (tag, text) => {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    return node;
  };
  const button = (text, run) => {
    const node = el('button', text);
    node.type = 'button';
    node.className = 'secondary se100-voice-button';
    node.addEventListener('click', run);
    return node;
  };
  const release = stream => stream?.getTracks().forEach(track => track.stop());

  function stopAudio(job) {
    job.capture = null;
    clearTimeout(job.timer);
    clearTimeout(job.flushTimeout);
    release(job.stream);
    job.stream = null;
    if (job.context && job.context.state !== 'closed') job.context.close().catch(() => {});
    job.context = null;
  }

  function teardown(job) {
    if (active !== job) return;
    active = null;
    stopAudio(job);
    clearTimeout(job.networkTimeout);
    job.abort.abort();
    job.chunks.length = 0;
    job.panel.remove();
    (job.inserted && !window.matchMedia('(pointer: coarse)').matches ? job.field : job.trigger).focus({preventScroll: true});
  }

  function show(job, phase, message = '') {
    job.phase = phase;
    job.status.textContent = message;
    job.record.textContent = phase === 'recording'
      ? tr('Stop & transcribe', '停止して文字にする') : tr('Record', '録音する');
    job.record.disabled = phase === 'starting' || phase === 'processing';
    job.language.disabled = job.record.disabled || phase === 'recording';
    job.review.hidden = phase !== 'review';
  }

  function failure(job, message) {
    if (job !== active) return;
    stopAudio(job);
    job.chunks.length = 0;
    show(job, 'idle', message);
  }

  async function toWav(chunks, samples, rate) {
    const length = Math.min(maxSeconds * targetRate, Math.floor(samples * targetRate / rate));
    const offline = new OfflineAudioContext(1, length, targetRate);
    const audio = offline.createBuffer(1, samples, rate);
    const raw = audio.getChannelData(0);
    let offset = 0;
    for (const chunk of chunks) {
      raw.set(chunk, offset);
      offset += chunk.length;
    }
    const source = offline.createBufferSource();
    source.buffer = audio;
    source.connect(offline.destination);
    source.start();
    const rendered = (await offline.startRendering()).getChannelData(0);
    const bytes = new ArrayBuffer(44 + 2 * length);
    const data = new DataView(bytes);
    const fourCC = (at, text) => [...text].forEach((character, index) => data.setUint8(at + index, character.charCodeAt(0)));
    fourCC(0, 'RIFF');
    data.setUint32(4, bytes.byteLength - 8, true);
    fourCC(8, 'WAVE');
    fourCC(12, 'fmt ');
    data.setUint32(16, 16, true);
    data.setUint16(20, 1, true);
    data.setUint16(22, 1, true);
    data.setUint32(24, targetRate, true);
    data.setUint32(28, targetRate * 2, true);
    data.setUint16(32, 2, true);
    data.setUint16(34, 16, true);
    fourCC(36, 'data');
    data.setUint32(40, length * 2, true);
    rendered.forEach((sample, index) => data.setInt16(44 + 2 * index,
      Math.round(32767 * Math.max(-1, Math.min(1, sample))), true));
    return bytes;
  }

  const notHeard = () => tr('No speech was heard. Move closer to the microphone and try again.',
    '音声を聞き取れませんでした。マイクに近づいて、もう一度録音してください。');
  const unavailable = () => tr('Could not transcribe the recording. Try again or type your text.',
    '文字起こしができませんでした。もう一度録音するか、キーボードで入力してください。');

  async function recognize(job) {
    if (job !== active || job.finalizing) return;
    job.finalizing = true;
    stopAudio(job);
    const chunks = job.chunks.splice(0);
    const count = job.samples;
    const rate = job.rate;
    if (count < rate / 4) return failure(job, notHeard());
    const request = new AbortController();
    const abortRequest = () => request.abort();
    job.abort.signal.addEventListener('abort', abortRequest, {once: true});
    job.networkTimeout = setTimeout(abortRequest, 70000);
    try {
      const [wav, response] = await Promise.all([
        toWav(chunks, count, rate),
        fetch('/api/v1/session', {signal: request.signal, cache: 'no-store'})
      ]);
      if (!response.ok) throw new Error('session');
      const {csrf} = await response.json();
      if (job !== active) return;
      if (!csrf) throw new Error('session token');
      const reply = await fetch('/api/v1/voice/transcribe?lang=' + job.language.value, {
        method: 'POST', signal: request.signal, body: wav,
        headers: {'Content-Type': 'audio/wav', 'X-CSRF-Token': csrf, 'Idempotency-Key': crypto.randomUUID()}
      });
      const result = await reply.json();
      if (job !== active) return;
      if (!reply.ok || typeof result.text !== 'string' || !result.text.trim()) {
        const code = result.error?.code;
        const message = code === 'VOICE_EMPTY' ? notHeard() : code === 'VOICE_BUSY'
          ? tr('Another recording is being transcribed. Try again in a moment.', '別の録音を文字起こししています。少し待ってからお試しください。')
          : unavailable();
        return failure(job, message);
      }
      job.transcript.value = result.text.trim();
      show(job, 'review', tr('Check the transcript before inserting it.', '文字起こしを確認・修正してから入力欄に反映してください。'));
      job.apply.focus();
    } catch {
      failure(job, unavailable());
    } finally {
      clearTimeout(job.networkTimeout);
      job.abort.signal.removeEventListener('abort', abortRequest);
    }
  }

  function stop(job) {
    if (job !== active || job.phase !== 'recording') return;
    clearTimeout(job.timer);
    show(job, 'processing', tr('Transcribing on SE100…', 'SE100で文字起こし中…'));
    job.worklet.port.postMessage('flush');
    job.flushTimeout = setTimeout(() => recognize(job), 350);
  }

  async function start(job) {
    const capture = job.capture = Symbol();
    job.samples = 0;
    job.chunks.length = 0;
    job.finalizing = false;
    job.transcript.value = '';
    show(job, 'starting', tr('Waiting for microphone access…', 'マイクの利用許可を待っています…'));
    try {
      job.context = new AudioContext();
      const context = job.context;
      const resume = context.resume();
      const grant = navigator.mediaDevices.getUserMedia({audio: {channelCount: 1}, video: false})
        .then(stream => {
          if (job !== active || job.capture !== capture) { release(stream); return null; }
          job.stream = stream;
          return stream;
        });
      const [stream] = await Promise.all([grant, context.audioWorklet.addModule('/assets/se100-microphone.js?v=se100.38'), resume]);
      if (!stream || job !== active || job.capture !== capture) return;
      job.rate = context.sampleRate;
      job.worklet = new AudioWorkletNode(context, 'se100-microphone', {
        numberOfInputs: 1, numberOfOutputs: 1, channelCount: 1, channelCountMode: 'explicit'
      });
      job.worklet.port.onmessage = event => {
        if (job !== active || job.finalizing) return;
        if (event.data === null) { void recognize(job); return; }
        const remaining = maxSeconds * job.rate - job.samples;
        const chunk = event.data.subarray(0, remaining);
        if (chunk.length) {
          job.chunks.push(chunk);
          job.samples += chunk.length;
        }
        if (job.samples >= maxSeconds * job.rate) stop(job);
      };
      context.createMediaStreamSource(stream).connect(job.worklet);
      // The worklet leaves its output silent.
      job.worklet.connect(context.destination);
      stream.getTracks().forEach(track => track.addEventListener('ended', () => {
        if (job.phase === 'recording') stop(job);
      }, {once: true}));
      show(job, 'recording', tr('Recording. Up to 45 seconds.', '録音中。最大45秒です。'));
      job.record.focus();
      job.timer = setTimeout(() => stop(job), maxSeconds * 1000);
    } catch (error) {
      if (job.capture !== capture) return;
      failure(job, error?.name === 'NotAllowedError'
        ? tr('Allow microphone access in the browser to record.', 'ブラウザーでマイクの利用を許可してください。')
        : tr('The microphone could not be opened. Check your audio input device.', 'マイクを開けませんでした。入力機器を確認してください。'));
    }
  }

  function scope() {
    return typeof ws === 'undefined' ? location.pathname : JSON.stringify([ws?.workspace_id, ws?.version]);
  }

  function insert(job) {
    const value = job.transcript.value.trim();
    if (!value) return;
    const field = job.field;
    if (!field.isConnected || field.disabled || field.readOnly || field.value !== job.original || job.scope !== scope()) {
      job.status.textContent = tr('The target field changed. Open voice input again for the current field.',
        '対象の入力欄が変わりました。現在の欄からもう一度音声入力を開いてください。');
      return;
    }
    const replacedSuggestion = field.id === 'ask-query' && field.dataset.suggestedQuestion === job.original;
    const base = replacedSuggestion ? '' : job.original.trimEnd();
    const separator = field.tagName === 'TEXTAREA' ? '\n' : ' ';
    const normalized = field.tagName === 'INPUT' ? value.replace(/\s+/g, ' ') : value;
    const text = base ? base + separator + normalized : normalized;
    if (field.maxLength >= 0 && text.length > field.maxLength) {
      job.status.textContent = tr('Shorten the transcript to fit the field.', '入力欄に収まるよう、文字起こしを短くしてください。');
      return;
    }
    field.value = text;
    field.dispatchEvent(new Event('input', {bubbles: true}));
    delete field.dataset.suggestedQuestion;
    job.inserted = true;
    field.setSelectionRange(text.length, text.length);
    job.panel.close();
  }

  function open(field, trigger) {
    if (active || field.disabled || field.readOnly) return;
    const panel = el('dialog');
    panel.className = 'se100-voice-panel';
    const heading = el('h2', label());
    heading.id = 'se100-voice-title';
    panel.setAttribute('aria-labelledby', heading.id);
    const banner = el('p', supported
      ? tr('Speak into this device’s microphone. SE100 turns the recording into editable text.',
           'お使いの端末のマイクで話すと、SE100が編集できる文字にします。')
      : tr('Open JT on localhost through the SSH connection, or on an HTTPS address, to use the microphone.',
           'SSH接続で http://127.0.0.1:8090/ を開くか、HTTPSの接続先からマイクを使ってください。'));
    const controls = el('div');
    controls.className = 'se100-voice-actions';
    const language = el('select');
    language.setAttribute('aria-label', tr('Spoken language', '話す言語'));
    language.append(new Option('日本語', 'ja'), new Option('English', 'en'));
    language.value = document.documentElement.lang === 'ja' ? 'ja' : 'en';
    const status = el('p');
    status.setAttribute('role', 'status');
    const review = el('div');
    const transcript = el('textarea');
    transcript.id = 'se100-voice-text';
    transcript.rows = 4;
    const prompt = el('label', tr('Editable transcript', '文字起こし（編集可）'));
    prompt.htmlFor = transcript.id;
    const job = {field, trigger, panel, original: field.value, scope: scope(), language, status,
      review, transcript, chunks: [], abort: new AbortController()};
    const close = button(tr('Close', '閉じる'), () => panel.close());
    job.record = button(tr('Record', '録音する'), () => job.phase === 'recording' ? stop(job) : start(job));
    job.apply = button(tr('Insert into field', '入力欄に反映'), () => insert(job));
    controls.append(language, job.record, close);
    if (!supported) { language.hidden = true; job.record.hidden = true; }
    review.append(prompt, transcript, job.apply);
    panel.append(heading, banner, controls, status, review);
    active = job;
    show(job, 'idle');
    document.body.append(panel);
    panel.addEventListener('close', () => teardown(job));
    panel.showModal();
  }

  function attach(root) {
    if (root.nodeType !== Node.ELEMENT_NODE) return;
    const fields = root.matches(inputs) ? [root] : root.querySelectorAll(inputs);
    for (const field of fields) {
      if (seen.has(field) || field.disabled || field.readOnly) continue;
      seen.add(field);
      const trigger = button(label(), () => open(field, trigger));
      trigger.classList.add('se100-voice-launch');
      trigger.setAttribute('aria-haspopup', 'dialog');
      trigger.setAttribute('aria-controls', field.id);
      if (field.id === 'ask-query') field.form.append(trigger);
      else field.after(trigger);
    }
  }

  attach(document.documentElement);
  const chat = document.getElementById('condition-discussion');
  if (chat) new MutationObserver(changes => {
    for (const change of changes) for (const node of change.addedNodes) attach(node);
  }).observe(chat, {subtree: true, childList: true});
  document.addEventListener('jt-language-change', () => {
    if (active) active.panel.close();
    document.querySelectorAll('.se100-voice-launch').forEach(node => { node.textContent = label(); });
  });
  window.addEventListener('pagehide', () => { if (active) teardown(active); });
})();
