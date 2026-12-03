(() => {
  'use strict';
  const host = document.getElementById('ask-voice');
  if (!host) return;
  const form = document.getElementById('ask-form');
  const query = form.elements.q;
  const submit = form.querySelector('button[type="submit"]');
  const toggle = document.getElementById('ask-voice-toggle');
  const label = toggle.querySelector('.help-voice-label');
  const language = document.getElementById('ask-voice-language');
  const cancel = document.getElementById('ask-voice-cancel');
  const status = document.getElementById('ask-voice-status');
  const idleLabel = label.textContent;
  const lang = document.documentElement.lang;
  const t = (en, ja) => lang === 'ja' ? ja : en;
  const maxTime = 45000;
  const notHeard = t('No speech was recognized. Move closer to the microphone and try again.', '音声を聞き取れませんでした。マイクに近づいて、もう一度お試しください。');
  const unavailable = t('Transcription is unavailable. Try again or type your question.', '文字起こしを利用できません。もう一度試すか、質問を入力してください。');
  const tooLong = t('Shorten your question to 500 characters before sending.', '質問を500文字以内に編集してから送信してください。');
  const unsupported = t('Use your keyboard’s dictation or type your question in this browser.', 'このブラウザでは、キーボードの音声入力または文字入力をご利用ください。');
  const mimeTypes = ['audio/webm;codecs=opus', 'audio/mp4', 'audio/webm', 'audio/ogg;codecs=opus'];
  let current;
  host.hidden = false;
  if (!window.isSecureContext || !navigator.mediaDevices?.getUserMedia || typeof window.MediaRecorder?.isTypeSupported !== 'function') {
    toggle.hidden = true;
    language.hidden = true;
    status.textContent = unsupported;
    return;
  }
  const mimeType = mimeTypes.find(type => MediaRecorder.isTypeSupported(type));
  if (!mimeType) {
    toggle.hidden = true;
    language.hidden = true;
    status.textContent = unsupported;
    return;
  }

  function show(phase, message) {
    const recording = phase === 'recording';
    const busy = phase !== 'idle';
    label.textContent = recording ? t('Stop & transcribe', '停止して文字にする') : idleLabel;
    toggle.setAttribute('aria-pressed', String(recording));
    toggle.disabled = busy && !recording;
    language.disabled = busy;
    cancel.hidden = !busy;
    submit.disabled = busy;
    status.textContent = message;
  }

  function release(stream) {
    if (stream) for (const track of stream.getTracks()) track.stop();
  }

  function finish(message) {
    const job = current;
    if (job) {
      current = undefined;
      clearTimeout(job.timer);
      job.abort.abort();
      if (job.recorder && job.recorder.state !== 'inactive') {
        try { job.recorder.stop(); } catch { /* interrupted by the audio device */ }
      }
      release(job.stream);
      job.chunks.length = 0;
    }
    show('idle', message);
  }

  function applyText(job, transcript) {
    // A suggested question is only an example. A typed draft keeps its text
    // on either side of the selection, as it does when the user types.
    if (query.value !== job.original) {
      finish(t('Your question changed. Record again to add to it.', '質問が編集されました。音声を追加するには、もう一度録音してください。'));
      return;
    }
    const before = job.original.slice(0, job.start);
    const after = job.original.slice(job.end);
    // In English, keep an inserted word separate from its neighbours.
    const leftSpace = /[\p{Script=Latin}\d]$/u.test(before) && /^[\p{Script=Latin}\d]/u.test(transcript) ? ' ' : '';
    const rightSpace = /[\p{Script=Latin}\d.!?]$/u.test(transcript) && /^[\p{Script=Latin}\d]/u.test(after) ? ' ' : '';
    const inserted = leftSpace + transcript + rightSpace;
    const active = document.activeElement;
    const focusQuery = host.contains(active) || active === document.body || active === query;
    finish(t('Review your question, then choose Ask.', '質問を確認し、「質問する」を押してください。'));
    query.value = before + inserted + after;
    query.setSelectionRange(before.length + inserted.length, before.length + inserted.length);
    query.dispatchEvent(new Event('input', {bubbles: true}));
    if (query.value.length > query.maxLength) status.textContent = tooLong;
    // Do not open an iPhone keyboard over the transcribed question on stop.
    if (focusQuery && !window.matchMedia('(pointer: coarse)').matches) query.focus({preventScroll: true});
  }

  async function transcribe(job) {
    if (current !== job) return;
    clearTimeout(job.timer);
    release(job.stream);
    const audio = new Blob(job.chunks, {type: job.recorder.mimeType || mimeType});
    job.chunks.length = 0;
    if (!audio.size) { finish(notHeard); return; }
    show('processing', t('Transcribing…', '文字起こし中…'));
    job.timer = setTimeout(() => {
      if (current === job) finish(unavailable);
    }, 50000);
    const options = {signal: job.abort.signal, credentials: 'same-origin', cache: 'no-store'};
    try {
      const session = await fetch(host.dataset.session, options);
      if (!session.ok) throw new Error();
      const {csrf} = await session.json();
      if (current !== job) return;
      if (!csrf) throw new Error();
      const url = new URL(host.dataset.endpoint, location.href);
      url.searchParams.set('lang', job.language);
      const key = Array.from(crypto.getRandomValues(new Uint8Array(16)), byte => byte.toString(16).padStart(2, '0')).join('');
      const response = await fetch(url, {
        ...options, method: 'POST', body: audio,
        headers: {'Content-Type': audio.type, 'X-CSRF-Token': csrf, 'Idempotency-Key': key}
      });
      if (current !== job) return;
      if (!response.ok) {
        const errors = {
          413: t('Please record a shorter question.', '質問を短くして、もう一度録音してください。'),
          415: unsupported,
          422: notHeard,
          429: t('Voice input has reached its usage limit. You can still type your question.', '音声入力の利用上限に達しました。質問は文字で入力できます。')
        };
        finish(errors[response.status] || unavailable);
        return;
      }
      const {text} = await response.json();
      if (current !== job) return;
      if (typeof text !== 'string' || !text.trim()) { finish(notHeard); return; }
      applyText(job, text.trim());
    } catch {
      if (current === job) finish(unavailable);
    }
  }

  function stop(job) {
    if (current !== job || job.recorder?.state !== 'recording') return;
    job.requestedStop = true;
    clearTimeout(job.timer);
    show('processing', t('Transcribing…', '文字起こし中…'));
    try { job.recorder.stop(); } catch { finish(unavailable); }
  }

  async function start() {
    const original = query.value;
    const replaceExample = query.dataset.suggestedQuestion === original && query.selectionStart === query.selectionEnd;
    const job = {
      original, start: replaceExample ? 0 : query.selectionStart,
      end: replaceExample ? original.length : query.selectionEnd,
      language: language.value, abort: new AbortController(), chunks: []
    };
    current = job;
    show('permission', t('Allow microphone access to start recording.', '録音を始めるには、マイクの使用を許可してください。'));
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {channelCount: 1, echoCancellation: true, noiseSuppression: true, autoGainControl: true}
      });
      if (current !== job) { release(stream); return; }
      job.stream = stream;
      if (document.hidden) { finish(''); return; }
      const recorder = new MediaRecorder(stream, {mimeType, audioBitsPerSecond: 64000});
      job.recorder = recorder;
      recorder.ondataavailable = event => {
        if (current === job && event.data.size) job.chunks.push(event.data);
      };
      const interrupted = () => {
        if (current === job && !job.requestedStop) finish(t('Recording was interrupted. Please try again.', '録音が中断されました。もう一度お試しください。'));
      };
      recorder.onerror = () => { if (current === job) finish(unavailable); };
      recorder.onstop = () => job.requestedStop ? transcribe(job) : interrupted();
      for (const track of stream.getAudioTracks()) track.addEventListener('ended', interrupted, {once: true});
      recorder.start();
      show('recording', t('Recording (up to 45 seconds). When recording stops, Google Cloud transcribes your question.', '録音中（最大45秒）。停止すると、Google Cloudで質問を文字にします。'));
      job.timer = setTimeout(() => stop(job), maxTime);
    } catch (error) {
      if (current !== job) return;
      const permission = error.name === 'NotAllowedError' || error.name === 'SecurityError';
      finish(permission
        ? t('Microphone access is off. Allow it in your browser or type your question.', 'マイクを使用できません。ブラウザで使用を許可するか、質問を入力してください。')
        : t('Could not start the microphone. Check your input device or type your question.', 'マイクを開始できませんでした。入力機器を確認するか、質問を入力してください。'));
    }
  }

  toggle.addEventListener('click', () => current ? stop(current) : start());
  cancel.addEventListener('click', () => {
    finish(t('Voice input canceled.', '音声入力をキャンセルしました。'));
    toggle.focus();
  });
  query.addEventListener('input', () => {
    if (current) finish(t('Voice input canceled. You can continue editing.', '音声入力をキャンセルしました。続けて編集できます。'));
    query.setCustomValidity(query.value.length > query.maxLength ? tooLong : '');
  });
  document.addEventListener('jt:help-asking', () => { if (current) finish(''); });
  document.addEventListener('visibilitychange', () => {
    if (document.hidden && current?.recorder?.state === 'recording') finish(t('Recording canceled.', '録音をキャンセルしました。'));
  });
  window.addEventListener('pagehide', () => { if (current) finish(''); });
})();
