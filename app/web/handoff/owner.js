'use strict';
window.JTHandoffOwner = (() => {
  const el=id=>document.getElementById(id);
  const copy={
    matchedCount:[' matched the expected action.','件で、記入された判断と承認条件の対応が一致しました。'],
    respondent:['Answer in the returned file','回答ファイルに記録された判断'],
    scope:['This comparison checks the chosen action. Read the reason alongside the cited passages. The file does not verify the respondent’s identity.','照合の対象は選ばれた対応です。判断理由は引用箇所と照らしてお読みください。回答者の本人確認は行っていません。'],
    matched:['Returned action matches','回答と承認条件の対応が一致'],
    unexpected_proceed:['Respondent held; approved conditions allowed action','回答は保留、承認条件では次の対応へ'],
    unnecessary_hold:['Respondent proceeded; approved conditions held','回答は次の対応へ、承認条件では保留'],
    different_action:['Different next action','回答と承認条件の次の対応が異なる'],
    title:['Ask the next person to decide','次の担当者に判断を依頼する'],
    disclosure:['The request includes this case, its starting state, all approved conditions and their cited passages. Give the file and the response-page link to the next person.','依頼には、この案件の事実・開始時の状態・承認済みの条件とその引用箇所が入ります。ファイルと回答ページのリンクを次の担当者に渡してください。'],
    save:['Save handover request','引継ぎ依頼を保存'],link:['Response page','回答ページ'],
    import:['Import and compare response','回答を読み込んで照合'],
    help:['Open the response returned to you. JT compares the choice with the approved conditions for the case you issued.','相手から戻った回答ファイルを選んでください。依頼時の案件と承認条件に照らし、選ばれた対応と理由を確認できます。'],
    needTitle:['Enter a title for this case and review its facts above.','この案件のタイトルを入力し、上の事実を確認してください。'],
    created:['Request saved. Give the JSON file and the response-page link to the person taking over.','依頼を保存しました。JSONファイルと回答ページのリンクを引継ぎ先にお渡しください。'],
    received:['The returned decision is shown below.','受け取った回答と照合結果を下に表示しました。'],
    issuing:['Preparing the request…','依頼ファイルを準備しています。'],
    grading:['Comparing the returned answer…','回答と承認条件を照合しています。'],
    invalid:['Choose the JT response JSON returned for this workspace.','この作業スペース宛てに戻ったJT回答用JSONを選択してください。'],
    failed:['The handover could not be completed. Reopen the workspace and try again.','手続きを完了できませんでした。作業スペースを開き直して再度お試しください。'],
    stale:['The approved version or evidence has changed. Issue a new request using the current approval.','承認版または根拠となる資料が変わりました。現在の承認版で改めて依頼してください。'],
    conflict:['A different response has already been saved for this request. Open the first result in Saved checks.','この依頼には別の回答がすでに保存されています。保存済みの検証で最初の回答を開いてください。'],
    reserved:['These facts belong to an issued request. Use that request file or enter a different case.','この事実の組合せで依頼済みです。保存した依頼ファイルを使うか、別の案件を入力してください。'],
    duplicate:['These facts were used in an earlier case. Enter an unfamiliar case.','この事実の組合せは以前の案件で使われています。初めて試す案件を入力してください。'],
    full:['This workspace has reached the limit for requests or saved checks.','この作業スペースの依頼または検証の保存数が上限に達しています。'],
    locked:['This workspace is locked. Reopen a saved check to read it.','この作業スペースは確定済みです。保存済みの検証は履歴で読めます。'],
    size:['This file or case exceeds the supported size. Use a smaller file or case.','ファイルまたは案件が容量の上限を超えています。'],
  };
  const errorKey={INVALID_HANDOFF:'invalid',VERSION_CONFLICT:'stale',STALE:'stale',HANDOFF_ANSWER_CONFLICT:'conflict',
    HANDOFF_RESERVED:'reserved',FRESH_CASE_DUPLICATE:'duplicate',HANDOFF_LIMIT:'full',FRESH_CHECK_LIMIT:'full',FROZEN:'locked',INPUT_TOO_LARGE:'size'};
  let key='', allowed=false, writable=false, working=false, last=null, statusKey='', hasError=false, statusTarget='';
  const ja=()=>window.JTLocale?.language==='ja';
  const t=k=>copy[k][ja()?1:0];
  function display() {
    document.querySelectorAll('[data-handoff-copy]').forEach(e=>e.textContent=t(e.dataset.handoffCopy));
    const url='/assets/handoff/index.html?lang='+(ja()?'ja':'en');
    el('handoff-recipient-link').href=url;
    el('handoff-home').href=url;
    el('handoff-create').disabled=!writable||working;
    el('handoff-import').disabled=!allowed||working;
    for(const id of ['handoff-owner-result','handoff-request-status']){
      const output=el(id);
      output.textContent=id===statusTarget && statusKey?t(statusKey):'';
      output.dataset.error=String(id===statusTarget && hasError);
    }
  }
  function status(target,k,error=false){statusTarget=target;statusKey=k;hasError=error;display();}
  function sync(workspace,canCreate,canImport){
    if(key!==workspace){key=workspace;last=null;statusKey='';working=false;el('handoff-import').value='';}
    writable=canCreate;allowed=canImport;
    el('handoff-return').hidden=!key;
    display();
  }
  el('handoff-create').addEventListener('click',async()=>{
    if(!writable||working)return;
    const input=window.JTFreshChecks.handoffInput();
    if(!input){status('handoff-request-status','needTitle',true);return;}
    const fingerprint=JSON.stringify(input), original=key;
    if(last?.fingerprint!==fingerprint)last={fingerprint,id:crypto.randomUUID()};
    working=true;status('handoff-request-status','issuing');
    try{
      const packet=await api('/workspaces/'+encodeURIComponent(ws.workspace_id)+'/handoff-requests',input,'POST',last.id);
      if(key!==original)return;
      JTHandoffFiles.download(packet,'JT-request-'+packet.sha256.slice(0,12)+'.json');
      status('handoff-request-status','created');
    }catch(error){if(key===original)status('handoff-request-status',errorKey[error.details?.code]||'failed',true);}
    finally{if(key===original){working=false;display();}}
  });
  el('handoff-import').addEventListener('change',async event=>{
    const handle=event.target,file=handle.files[0],original=key;
    if(!allowed||working||!file)return;
    working=true;status('handoff-owner-result','grading');
    try{
      const answer=await JTHandoffFiles.read(file);
      if(key!==original)return;
      if(!await JTHandoffFiles.validAnswer(answer))throw Error('invalid');
      if(key!==original)return;
      const record=await api('/workspaces/'+encodeURIComponent(ws.workspace_id)+'/handoff-answers',answer);
      if(key!==original)return;
      window.JTFreshChecks.acceptReturned(record);
      status('handoff-owner-result','received');
    }catch(error){
      if(key===original)status('handoff-owner-result',error.details?(errorKey[error.details.code]||'failed'):'invalid',true);
    }finally{if(key===original){handle.value='';working=false;display();}}
  });
  document.addEventListener('jt-language-change',display);
  display();
  return {sync,copy: t};
})();
