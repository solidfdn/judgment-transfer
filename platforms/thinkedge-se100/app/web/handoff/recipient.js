'use strict';
(() => {
  const $ = id => document.getElementById(id), files = JTHandoffFiles;
  const copy = {
    title:['Respond to a handover','引継ぎ依頼に回答する'],
    intro:['Open the request file from the person handing over this work. Your case and answer stay in this browser.','引継ぎ元から受け取った依頼ファイルを開いてください。案件の閲覧と回答の記入は、このブラウザ内で行えます。'],
    open:['Open request file','依頼ファイルを開く'], your:['Your decision','あなたの判断'],
    action:['What should happen next?','次にどの対応を取りますか。'],
    basis:['Which case fact and which instruction support your choice?','案件のどの事実と、手順のどの記載を根拠にしましたか。'],
    save:['Save response','回答を保存'], returnFile:['Return the saved response file to the person who gave you the case.','保存した回答ファイルを、依頼を受け取った相手にお渡しください。'],
    choose:['Choose an action','対応を選択'], facts:['Case facts','案件の事実'], state:['Starting state','開始時の状態'],
    policy:['Approved procedure','承認済みの手順'], version:['Version','版'], cited:['Read the cited passage','根拠の記載を読む'],
    missing:['Not supplied','情報なし'], yes:['Yes','はい'], no:['No','いいえ'], priority:['Priority','優先順位'], conditions:['Check the approved conditions','承認した条件を確認する'],
    all:['All must hold','すべてを満たす'], any:['At least one must hold','いずれかを満たす'],
    eq:['equals','と等しい'], ne:['differs from','と異なる'], gt:['is greater than','を超える'], gte:['is at least','以上'],
    lt:['is less than','未満'], lte:['is at most','以下'], in:['is one of','のいずれか'],
    exists:['is recorded','記載がある'], absent:['is missing','記載がない'],
    smaller:['When conditions overlap, the smaller priority number is checked first.','複数の条件が重なる場合は、優先順位の数字が小さいものから確認します。'],
    next:['Action','対応'], fallback:['When no condition permits an action','どの条件でも対応を決められないとき'],
    visual:['Ask the sender for the named file to check the cited location.','文字による引用はありません。記載されたファイル名と位置を引継ぎ元に確認できます。'],
    ready:['Request opened. Review the case and the approved procedure, then record your decision.','依頼を開きました。案件と承認済みの手順を確認し、自分の判断を記入してください。'],
    saved:['Response saved. Return the JSON file to the person who sent the request.','回答を保存しました。JSONファイルを依頼元にお渡しください。'],
    invalid:['This request could not be verified. Open the unchanged JT request JSON from the sender.','依頼ファイルを確認できませんでした。依頼元から受け取ったJTの依頼用JSONを、そのまま開いてください。'],
    badBasis:['Select an action and enter the reason for your decision.','対応を選び、判断した理由を記入してください。'],
  };
  let lang = window.JTLanguage.current;
  let envelope=null, item=null, message='', reading=0;
  const t = key => copy[key][lang==='ja'?1:0];
  function node(tag,value) {const el=document.createElement(tag);if(value!=null)el.textContent=value;return el;}
  function showStatus(key,error=false) {
    message=key;
    $('handoff-status').textContent=key?t(key):'';
    $('handoff-status').dataset.error=String(error);
  }
  function scalarValue(value) {
    if(value===null)return t('missing');
    if(value===true||value===false)return t(value?'yes':'no');
    return String(value);
  }
  function conditionText(condition) {
    const label=item.field_labels[condition.field_id], op=condition.operator;
    if(op==='exists')return label+' · '+t(condition.value===false?'absent':'exists');
    const operand=condition.rhs_field_id?item.field_labels[condition.rhs_field_id]:Array.isArray(condition.value)?
      condition.value.map(scalarValue).join(lang==='ja'?'、':', '):scalarValue(condition.value);
    return lang==='ja'?label+' · '+operand+' '+t(op):label+' '+t(op)+' '+operand;
  }
  function factsTable(title, values) {
    const section=node('section'), dl=node('dl'); dl.className='case-facts';
    section.append(node('h3',title),dl);
    for (const [key,value] of Object.entries(values)) {
      const row=node('div');
      const display=scalarValue(value);
      row.append(node('dt',item.field_labels[key]),node('dd',display));
      dl.append(row);
    }
    return section;
  }
  function paint() {
    document.documentElement.lang=lang;
    document.querySelector('header nav').setAttribute('aria-label',lang==='ja'?'言語':'Language');
    document.title=t('title')+' — Judgment Transfer';
    document.querySelectorAll('[data-copy]').forEach(el=>el.textContent=t(el.dataset.copy));
    document.querySelectorAll('[data-language]').forEach(el=>el.setAttribute('aria-pressed',String(el.dataset.language===lang)));
    const host=$('handoff-detail'), form=$('handoff-form');
    host.replaceChildren(); host.hidden=form.hidden=!item;
    showStatus(message,$('handoff-status').dataset.error==='true');
    if(!item)return;
    host.append(node('p',item.workflow_title+' · '+t('version')+' '+item.version),node('h2',item.title),factsTable(t('facts'),item.facts));
    if(Object.keys(item.initial_state).length)host.append(factsTable(t('state'),item.initial_state));
    host.append(node('h2',t('policy')));
    if(item.rules.length>1)host.append(node('p',t('smaller')));
    for(const rule of item.rules) {
      const block=node('section'); block.className='rule';
      block.append(node('h3',rule.statement));
      if(rule.action_label)block.append(node('p',t('next')+' · '+rule.action_label));
      if(Number.isFinite(rule.priority))block.append(node('small',t('priority')+' '+rule.priority));
      if(rule.when) {
        const detail=node('details');detail.append(node('summary',t('conditions')));
        for(const group of ['all','any']) {
          if(!rule.when[group].length)continue;
          const list=node('ul');
          for(const condition of rule.when[group])list.append(node('li',conditionText(condition)));
          detail.append(node('strong',t(group)),list);
        }
        block.append(detail);
      }
      if(rule.source_refs.length) {
        const detail=node('details');detail.append(node('summary',t('cited')));
        for(const ref of rule.source_refs) {
          if(ref.quote)detail.append(JTEvidenceText.node(ref.quote,{language:lang}));
          else detail.append(node('p',t('visual')));
          const where=typeof ref.locator==='string'?ref.locator:JSON.stringify(ref.locator);
          detail.append(node('p',[ref.name,where].filter(Boolean).join(' · ')));
        }
        block.append(detail);
      }
      host.append(block);
    }
    host.append(node('h3',t('fallback')),node('p',item.default_action_label));
    const select=$('handoff-action'), choice=select.value;
    select.replaceChildren(new Option(t('choose'),''));
    for(const a of item.actions)select.append(new Option(a.label,a.action_id));
    if(item.actions.some(a=>a.action_id===choice))select.value=choice;
    const actionHelp=node('div');actionHelp.id='handoff-action-help';
    for(const a of item.actions)if(a.description && a.description!==a.label) {
      const line=node('p');line.append(node('strong',a.label),document.createTextNode(' · '+a.description));actionHelp.append(line);
    }
    $('handoff-action-help')?.remove();
    if(actionHelp.children.length)select.after(actionHelp);
  }
  $('handoff-request').addEventListener('change',async event=>{
    const file=event.target.files[0], request=++reading;
    envelope=item=null;message='';$('handoff-form').reset();paint();
    if(!file)return;
    try {
      const packet=await files.read(file), data=await files.unpack(packet);
      if(request!==reading)return;
      envelope=packet;item=data;paint();showStatus('ready');
    }catch(_){if(request===reading)showStatus('invalid',true);}
  });
  $('handoff-form').addEventListener('submit',async event=>{
    event.preventDefault();
    if(!item)return;
    const expected=$('handoff-action').value,basis=$('handoff-basis').value.trim();
    if(!item.actions.some(a=>a.action_id===expected)||!basis){showStatus('badBasis',true);return;}
    const original=envelope;
    const answer={format:'JT_HANDOFF_ANSWER_V1',packet_id:item.packet_id,request_sha256:envelope.sha256,
      signature:envelope.signature,expected_action_id:expected,basis};
    answer.answer_sha256=await files.answerHash(answer);
    if(envelope!==original)return;
    files.download(answer,'JT-response-'+envelope.sha256.slice(0,12)+'.json');
    showStatus('saved');
  });
  document.querySelectorAll('[data-language]').forEach(b=>b.addEventListener('click',()=>{
    if(b.dataset.language===lang)return;
    const restore=JTLanguageContext.details($('handoff-detail'));
    lang=window.JTLanguage.select(b.dataset.language);
    paint();
    restore();
  }));
  paint();
})();
