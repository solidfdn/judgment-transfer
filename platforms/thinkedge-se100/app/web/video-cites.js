'use strict';
window.JTVideoCites = (() => {
  const tr = (en, ja) => document.documentElement.lang === 'ja' ? ja : en;
  const bounds = locator => /^seconds:(\d+(?:\.\d+)?)-(\d+(?:\.\d+)?)$/.exec(locator || '');
  let closeCurrent = null;

  function button(ref, source, options = {}) {
    const range = bounds(ref?.locator);
    const wid = options.workspaceId || (typeof ws !== 'undefined' && ws?.workspace_id);
    if (!range || !wid || !ref?.source_id || !/^[0-9a-f]{64}$/.test(ref.version_hash) ||
        (source?.mime && source.mime !== 'video/mp4')) return null;
    const node = document.createElement('button');
    node.type = 'button';
    node.className = 'secondary jt-video-open';
    node.textContent = tr('Play recording · '+range[1]+'–'+range[2]+' s', '録画の該当箇所を再生（'+range[1]+'〜'+range[2]+'秒）');
    Object.assign(node.dataset, {videoWorkspace: wid, sourceId: ref.source_id,
      fileHash: ref.version_hash, locator: ref.locator, fileName: source?.name || ref.name || ref.source_id});
    if (options.recordId) node.dataset.recordId = options.recordId;
    else if (Number.isInteger(options.approvalVersion)) node.dataset.approvalVersion = options.approvalVersion;
    return node;
  }

  async function open(trigger) {
    closeCurrent?.();
    const data = trigger.dataset, range = bounds(data.locator);
    if (!range || typeof ws === 'undefined' || ws?.workspace_id !== data.videoWorkspace) return;
    const start = Number(range[1]), end = Number(range[2]);
    const dialog = document.createElement('dialog');
    dialog.className = 'jt-video-dialog';
    const heading = document.createElement('h2');
    heading.id = 'jt-video-heading';
    heading.textContent = data.fileName;
    dialog.setAttribute('aria-labelledby', heading.id);
    const status = document.createElement('p');
    status.setAttribute('role', 'status');
    status.textContent = tr('Opening the cited recording…', '該当する版の録画を確認しています…');
    const video = document.createElement('video');
    video.controls = true;
    video.playsInline = true;
    video.hidden = true;
    const replay = document.createElement('button');
    replay.type = 'button';
    replay.className = 'secondary';
    replay.textContent = tr('Replay this section', 'この箇所をもう一度再生');
    replay.hidden = true;
    const close = document.createElement('button');
    close.type = 'button';
    close.className = 'secondary';
    close.textContent = tr('Close recording', '録画を閉じる');
    dialog.append(heading, status, video, replay, close);
    document.body.append(dialog);
    const controller = new AbortController();
    let url = '', disposed = false;
    function dispose() {
      if (disposed) return;
      disposed = true;
      controller.abort();
      video.pause();
      video.removeAttribute('src');
      video.load();
      if (url) URL.revokeObjectURL(url);
      dialog.remove();
      window.removeEventListener('pagehide', dispose);
      if (closeCurrent === dispose) closeCurrent = null;
      if (trigger.isConnected) trigger.focus({preventScroll:true});
    }
    closeCurrent = dispose;
    dialog.addEventListener('close', dispose, {once:true});
    window.addEventListener('pagehide', dispose, {once:true});
    close.onclick = () => dialog.close();
    dialog.showModal();
    close.focus();
    const sectionText = tr('Cited section · '+range[1]+'–'+range[2]+' seconds',
      '判断の根拠となった箇所：'+range[1]+'〜'+range[2]+'秒');
    function playSection() {
      video.currentTime = start;
      video.play().catch(() => {});
    }
    video.addEventListener('loadedmetadata', () => {
      if (!disposed) {status.textContent=sectionText; replay.hidden=false;playSection();}
    }, {once:true});
    video.addEventListener('timeupdate', () => {
      if (video.currentTime >= end && !video.paused) video.pause();
    });
    video.addEventListener('error', () => {
      if (!disposed) status.textContent=tr('This browser could not play the recording.', 'このブラウザでは録画を再生できませんでした。');
    });
    replay.onclick = playSection;
    const params = new URLSearchParams({version_hash:data.fileHash, locator:data.locator});
    if (data.recordId) params.set('record_id', data.recordId);
    else if (data.approvalVersion !== undefined) params.set('approval_version', data.approvalVersion);
    const path = '/api/v1/workspaces/'+encodeURIComponent(data.videoWorkspace)+'/sources/'+encodeURIComponent(data.sourceId)+'/video?'+params;
    try {
      const headers = (typeof admin !== 'undefined' && admin) ? {'X-JT-Admin':admin} : {};
      const response = await fetch(path, {credentials:'same-origin', signal:controller.signal, headers});
      if (!response.ok || !response.headers.get('Content-Type')?.startsWith('video/mp4')) throw Error();
      const blob = await response.blob();
      if (disposed) return;
      url = URL.createObjectURL(blob);
      video.hidden = false;
      video.src = url+'#t='+range[1]+','+range[2];
    } catch {
      if (!disposed) status.textContent=tr('The cited version could not be opened. Check the file or saved approval.',
        '引用された版の録画を開けませんでした。資料または保存済みの承認記録を確認してください。');
    }
  }
  document.addEventListener('click', event => {
    const trigger = event.target.closest?.('button[data-video-workspace]');
    if (trigger) open(trigger);
  });
  return {button, control:(ref,src,opts) => button(ref,src,opts)?.outerHTML || ''};
})();
