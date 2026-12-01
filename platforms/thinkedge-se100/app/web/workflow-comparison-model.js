/* Normalize two owner-authorized exports and the server's independently checked quotations.
   No inference, network access, workspace mutation or example-data substitution. */
window.JTWorkflowComparisonModel = (() => {
  const protocol = 'APPROVED_RULE_ENGINE_V1';
  const object = value => value !== null && typeof value === 'object' && !Array.isArray(value);
  const text = value => typeof value === 'string' && Boolean(value.trim());
  const sha = value => typeof value === 'string' && /^[a-f0-9]{64}$/.test(value);
  const owns = (obj,key) => Object.prototype.hasOwnProperty.call(obj,key);
  const requiredChecks = ['workspace_id','mode','split','dataset_hash','repeats','case_ids','model_settings',
    'execution_protocol','code','complete','current_evidence','guidance_order','arms','source_versions'];
  const typedKey = (caseId, repeat) => JSON.stringify([caseId,repeat]);
  function equal(a,b) {
    if (a === b) return true;
    if (Array.isArray(a)) return Array.isArray(b) && a.length===b.length && a.every((v,i)=>equal(v,b[i]));
    if (!object(a) || !object(b)) return false;
    const keys = Object.keys(a);
    return keys.length===Object.keys(b).length && keys.every(k=>owns(b,k) && equal(a[k],b[k]));
  }

  function comparable(left,right,comparison) {
    const a = left?.run, b = right?.run;
    if (!a || !b || !text(a.run_id) || !text(b.run_id) || a.run_id===b.run_id ||
        comparison?.comparable!==true || comparison.before_run_id!==a.run_id ||
        comparison.after_run_id!==b.run_id || !object(comparison.checks) ||
        requiredChecks.some(key=>comparison.checks[key]!==true) || Object.values(comparison.checks).some(check=>check!==true)) return false;
    if (!text(a.workspace_id) || a.workspace_id!==b.workspace_id ||
        !['LIVE','MOCK','LOCAL_OV'].includes(a.mode) || a.mode!==b.mode || a.split!=='dev' || b.split!=='dev' ||
        a.execution_protocol!==protocol || b.execution_protocol!==protocol || a.arm!=='C_JT_RULES' ||
        b.arm!=='C_JT_RULES' || (b.baseline_run_id && b.baseline_run_id!==a.run_id) ||
        !sha(a.code_hash) || !sha(b.code_hash) || !sha(a.domain_hash) || !sha(b.domain_hash) ||
        !sha(a.dataset_hash) || a.dataset_hash!==b.dataset_hash || !object(a.model_settings) ||
        !equal(a.model_settings,b.model_settings) || !Number.isSafeInteger(a.repeats) ||
        a.repeats<1 || a.repeats>3 || a.repeats!==b.repeats || !Array.isArray(a.case_ids) ||
        !a.case_ids.length || !a.case_ids.every(text) || new Set(a.case_ids).size!==a.case_ids.length ||
        !equal(a.case_ids,b.case_ids) || left.metrics?.complete!==true || right.metrics?.complete!==true ||
        left.metrics.stale || right.metrics.stale) return false;
    // A server can allow two different code hashes only after its registered compatibility audit.
    if ((comparison.baseline_code_hash && comparison.baseline_code_hash!==a.code_hash) ||
        (comparison.after_code_hash && comparison.after_code_hash!==b.code_hash) ||
        (a.code_hash!==b.code_hash && (comparison.checks.code!==true || !text(comparison.code_review)))) return false;
    const x=a.domain, y=b.domain;
    if (!x || !y || !text(x.domain_id) || x.domain_id!==y.domain_id ||
        !Number.isSafeInteger(x.version) || !Number.isSafeInteger(y.version) ||
        x.version<0 || y.version<=x.version || !Array.isArray(x.actions) || !Array.isArray(y.actions) ||
        !object(x.source_hashes) || !Object.keys(x.source_hashes).length ||
        !object(y.source_hashes) || !object(a.source_hashes) || !object(b.source_hashes)) return false;
    return Object.entries(x.source_hashes).every(([sid,hash])=>sha(hash) &&
      a.source_hashes[sid]===hash && b.source_hashes[sid]===hash && y.source_hashes[sid]===hash) &&
      Object.entries(y.source_hashes).every(([sid,hash])=>sha(hash) && b.source_hashes[sid]===hash);
  }

  // A repeated identifier cannot select the first or last of two different records.
  function index(items, key) {
    const map = new Map();
    for (const item of Array.isArray(items)?items:[]) {
      if (!object(item)) continue;
      const id = key(item);
      if (id != null) map.set(id,map.has(id)?null:item);
    }
    return map;
  }
  function side(view) {
    const run=view.run, cases=new Set(run.case_ids), tasks=new Map(), taskIds=new Set();
    if (!Array.isArray(view.tasks)) return null;
    for (const t of view.tasks) {
      if (!t || !text(t.task_id) || !cases.has(t.case_id) || !Number.isSafeInteger(t.repeat) ||
          t.repeat<1 || t.repeat>run.repeats || t.run_id!==run.run_id || t.workspace_id!==run.workspace_id ||
          t.arm!==run.arm || taskIds.has(t.task_id)) return null;
      const key=typedKey(t.case_id,t.repeat);
      if (tasks.has(key)) return null;
      tasks.set(key,t);taskIds.add(t.task_id);
    }
    return {run,tasks,caseEvidence:index(view.case_evidence,e=>e.case_id),actions:index(run.domain.actions,a=>a.action_id),
      receipts:index(view.receipts,r=>r.receipt_id),traces:index(view.traces,t=>t.trace_id),
      rules:index(run.domain.rules,r=>r.rule_id),sources:index(view.source_metadata || run.evidence_sources_snapshot,s=>s.source_id)};
  }
  function saved(side,key) {
    const task=side.tasks.get(key), d=task?.decision;
    if (task?.status!=='COMPLETED' || !d || d.case_id!==task.case_id ||
        !['HOLD','PROPOSE'].includes(d.outcome) || !Array.isArray(d.rule_ids) || !d.rule_ids.every(text) ||
        !Array.isArray(task.receipt_ids) || !task.receipt_ids.length) return null;
    const receipt=side.receipts.get(task.receipt_ids[task.receipt_ids.length-1]), action=side.actions.get(d.action_id);
    if (!receipt || !action || !text(action.label) || receipt.task_id!==task.task_id ||
        receipt.case_id!==task.case_id || receipt.run_id!==side.run.run_id ||
        receipt.domain_hash!==side.run.domain_hash || !sha(receipt.case_hash) || receipt.action_id!==d.action_id ||
        !equal(receipt.rule_ids,d.rule_ids) || !object(task.state) || !equal(receipt.after_state,task.state) ||
        d.outcome!==(d.action_id===side.run.domain.default_action_id?'HOLD':action.disposition||'PROPOSE')) return null;
    return {task,receipt,action};
  }
  function shown(record) {
    if (!record) return null;
    return {actionId:record.action.action_id,label:record.action.label,outcome:record.task.decision.outcome,classification:record.action.disposition?
      'approved':record.task.decision.outcome==='HOLD'?'default':'legacy',taskId:record.task.task_id};
  }
  function category(a,b) {
    if (!a || !b) return 'unverified';
    const wasHold=a.outcome==='HOLD', nowHold=b.outcome==='HOLD';
    if (wasHold && !nowHold) return 'progressed';
    if (!wasHold && nowHold) return 'stopped';
    if (a.actionId!==b.actionId) return 'rerouted';
    return wasHold?'held':'same';
  }
  const blankEvidence = () => ({status:'unverified',ruleIds:[],citations:[],approval:null,traceId:null});
  function cardFor(cards, prior, current, run) {
    if (!prior || !current) return null;
    const t=current.task, c=cards.get(typedKey(t.case_id,t.repeat));
    if (!c || c.case_id!==t.case_id || c.repeat!==t.repeat || c.before_id!==prior.receipt.action_id ||
        c.after_id!==current.receipt.action_id || c.approval_version!==run.domain.version ||
        (c.before_outcome!==undefined && c.before_outcome!==prior.task.decision.outcome) ||
        (c.after_outcome!==undefined && c.after_outcome!==current.task.decision.outcome) ||
        c.changed!==(c.before_id!==c.after_id || prior.task.decision.outcome!==current.task.decision.outcome) || !equal(c.rule_ids,current.receipt.rule_ids)) return null;
    return c;
  }
  function approved(card, run) {
    const a=card?.approval;
    if (!a || a.version!==run.domain.version || !text(a.name) || !text(a.at) ||
        typeof a.href!=='string' || !/^\/api\/v1\/history\/record_[a-zA-Z0-9_-]+$/.test(a.href)) return null;
    return {version:a.version,name:a.name,at:a.at,href:a.href};
  }
  function executingTrace(current, after, card) {
    const t=current.task, ids=t.trace_ids;
    if (card?.facts_verified!==true || !Array.isArray(ids) || !ids.length || ids[ids.length-1]!==card.trace_id) return null;
    const trace=after.traces.get(card.trace_id);
    if (!trace || trace.mode!=='RULE_ENGINE' || trace.purpose!=='approved_rule_execution' ||
        trace.settings?.code_hash!==after.run.code_hash || trace.payload?.approved_version!==after.run.domain.version ||
        trace.payload.case?.case_id!==t.case_id || !equal(trace.payload.case.facts,card.facts) ||
        trace.result?.action_id!==current.receipt.action_id || trace.result.outcome!==t.decision.outcome ||
        trace.result.case_id!==t.case_id || !equal(trace.result.rule_ids,current.receipt.rule_ids)) return null;
    return trace;
  }
  function verifiedEvidence(before,after,current,card,trace) {
    const out=blankEvidence();
    if (!card) return out;
    out.approval=approved(card,after.run);
    if (!trace) return out;
    out.traceId=trace.trace_id;
    if (!out.approval || current.task.decision_origin!=='APPROVED_RULE' || card.condition_verified!==true ||
        !Array.isArray(card.sources) || !Array.isArray(trace.result.source_refs)) return out;
    for (const source of card.sources) {
      if (!source || !text(source.source_id) || !text(source.name) || !text(source.locator) || !text(source.quote) ||
          !['added_match','matched'].includes(source.role) || !sha(source.version_hash) ||
          after.run.domain.source_hashes[source.source_id]!==source.version_hash ||
          source.href!==out.approval.href+'/sources/'+encodeURIComponent(source.source_id)) continue;
      const meta=after.sources.get(source.source_id);
      if(!meta || meta.workspace_id!==after.run.workspace_id || meta.name!==source.name || meta.version_hash!==source.version_hash) continue;
      const sameRef = ref => ref && ref.source_id===source.source_id && ref.version_hash===source.version_hash &&
        ref.locator===source.locator && text(ref.quote) && ref.quote.trim().replace(/\s+/g,' ')===source.quote.trim().replace(/\s+/g,' ');
      const matchingRules=card.rule_ids.filter(id=>{
        const rule=after.rules.get(id);
        return rule && rule.action_id===current.receipt.action_id && Array.isArray(rule.source_refs) &&
          rule.source_refs.some(ref=>sameRef(ref) && trace.result.source_refs.some(t=>equal(t,ref))) &&
          (source.role!=='added_match' || (meta.human===true && !owns(before.run.source_hashes,source.source_id) && !equal(rule,before.rules.get(id))));
      });
      if(!matchingRules.length) continue;
      const citation={sourceId:source.source_id,sourceName:source.name,versionHash:source.version_hash,locator:source.locator,
        quote:source.quote,role:source.role,href:source.href,isHumanExplanation:meta.human===true,
        explainer:meta.human===true && text(source.explanation_author_name) &&
          source.explanation_author_name===meta.explanation_author_name ? source.explanation_author_name : null};
      if(!out.citations.some(existing=>equal(existing,citation)))out.citations.push(citation);
      for(const id of matchingRules)if(!out.ruleIds.includes(id))out.ruleIds.push(id);
    }
    if(out.citations.length)out.status=out.citations.some(c=>c.role==='added_match')?'added_match':'matched';
    return out;
  }
  function caseTitle(caseId,card,trace,side,record) {
    if (!trace) return caseId;
    const c=trace.payload.case;
    const recordedName = [c.title,...['title','name','claimant_name','request_subject'].map(field=>c.facts?.[field])]
      .find(value=>text(value) && value!==c.raw_text);
    if (text(card.name) && card.name===recordedName) return card.name;
    if (recordedName) return recordedName;
    const proof=card.upload_identity, review=side.caseEvidence.get(caseId);
    if (!proof || !review || review.status!=='CONFIRMED' || review.workspace_id!==side.run.workspace_id ||
        review.case_hash!==record?.receipt.case_hash || proof.case_hash!==review.case_hash ||
        review.case_draft_id!==proof.draft_id || review.record_id!==proof.record_id ||
        !equal(review.reviewed_case,c) || review.source_hashes?.[proof.source_id]!==proof.version_hash ||
        !Array.isArray(review.sources) || review.sources.length!==1) return caseId;
    const file=review.sources[0];
    const filename=file.name;
    return file.case_id===caseId && file.workspace_id===side.run.workspace_id && file.source_id===proof.source_id &&
      file.version_hash===proof.version_hash && text(filename) && filename===proof.filename &&
      filename.replace(/\.[^.]+$/,'')===card.name ? card.name : caseId;
  }
  function caseConditions(after,current,card,trace,evidence) {
    const empty={facts:null,conditions:[],defaultHold:false};
    if (!trace) return empty;
    const domain=after.run.domain, inputs=domain.input_fields, states=domain.state_fields;
    const actual=trace.payload.case.facts;
    if (!Array.isArray(inputs) || !Array.isArray(states) || !object(actual)) return empty;
    const fields=index(inputs.concat(states),f=>f.field_id);
    const fieldLabel=id=>text(card.field_labels?.[id])?card.field_labels[id]:fields.get(id)?.label || id;
    const missing=current.task.decision.missing_fields;
    const verifiedMissing=Array.isArray(missing) && equal(missing,trace.result.missing_fields) &&
      missing.every(id=>fields.has(id) && (!owns(actual,id) || actual[id]===null));
    const facts=inputs.map(field=>{
      const id=field.field_id, recorded=owns(actual,id) && actual[id]!==null;
      return {id,label:fieldLabel(id),recorded,value:recorded?actual[id]:null,missing:verifiedMissing?missing.includes(id):null};
    });
    // The engine evaluates its saved input state together with the original case facts. Only the rule
    // as a whole was selected; members of an 'any' group are alternatives, not individual matches.
    const values=Object.assign(Object.create(null),actual,trace.payload.state || {});
    const value=id=>owns(values,id)?values[id]:null;
    const conditions=[];
    for (const ruleId of evidence.ruleIds) {
      const when=after.rules.get(ruleId)?.when;
      for (const mode of ['all','any']) {
        for (const predicate of Array.isArray(when?.[mode])?when[mode]:[]) {
          const id=predicate?.field_id, rhs=predicate?.rhs_field_id || null;
          if (!fields.has(id) || !text(predicate.operator) || (rhs && !fields.has(rhs))) continue;
          conditions.push({ruleId,mode,fieldId:id,label:fieldLabel(id),operator:predicate.operator,observed:value(id),
            expected:rhs?value(rhs):owns(predicate,'value')?predicate.value:null,rhsFieldId:rhs,rhsLabel:rhs?fieldLabel(rhs):null});
        }
      }
    }
    const defaultHold=current.task.decision_origin==='APPROVED_RULE_DEFAULT' && trace.result.outcome==='HOLD' &&
      !trace.result.rule_ids.length && trace.result.action_id===domain.default_action_id;
    return {facts,conditions,defaultHold};
  }
  // Display a human-approved handoff only if its literal words occur in a verified
  // source for this very rule. An ambiguous handoff must remain unresolved.
  function followupFor(after,evidence,card,trace,current) {
    const followup={};
    for (const key of ['followup_step','followup_owner']) {
      const matches=new Map();
      for (const id of evidence.ruleIds) {
        const rule=after.rules.get(id), value=rule?.[key];
        if (!text(value)) continue;
        for (const c of evidence.citations) {
          if (!c.quote.includes(value) || !rule.source_refs.some(ref=>ref.source_id===c.sourceId &&
              ref.version_hash===c.versionHash && ref.locator===c.locator && ref.quote===c.quote)) continue;
          const sources=matches.get(value)||[];
          if (!sources.includes(c)) sources.push(c);
          matches.set(value,sources);
        }
      }
      if (matches.size===1) {
        const [value,sources]=matches.entries().next().value;
        followup[key]={value,sources};
      } else if (matches.size>1) followup[key]={conflict:true};
    }
    const approval=evidence.approval, fallback=after.run.domain.default_handoff;
    if (approval && fallback && trace && current?.task.decision_origin==='APPROVED_RULE_DEFAULT' &&
        !trace.result.rule_ids.length && trace.result.outcome==='HOLD' && trace.result.action_id===after.run.domain.default_action_id) {
      const ref=fallback.source_ref, meta=after.sources.get(ref.source_id);
      if (meta?.workspace_id===after.run.workspace_id && meta.version_hash===ref.version_hash &&
          after.run.domain.source_hashes[ref.source_id]===ref.version_hash && trace.result.source_refs.some(r=>equal(r,ref))) {
        for (const key of ['followup_step','followup_owner']) {
          const item=card?.followup?.[key],source=item?.sources?.[0];
          if (!source || item.value!==fallback[key] || !text(item.value) || !ref.quote.includes(item.value) ||
              source.role!=='approved_default_followup' || source.name!==meta.name ||
              source.href!==approval.href+'/sources/'+encodeURIComponent(ref.source_id) ||
              !Object.keys(ref).every(k=>source[k]===ref[k]))continue;
          followup[key]={value:item.value,sources:[{sourceName:meta.name,sourceId:ref.source_id,versionHash:ref.version_hash,
            locator:ref.locator,quote:ref.quote,href:source.href,role:source.role}]};
        }
      }
    }
    return {followup,nextAction:followup.followup_step?.value || null};
  }

  function build({before,after,comparison,evidence}={}) {
    if (!comparable(before,after,comparison)) return null;
    const left=side(before),right=side(after);
    if (!left || !right || (evidence && (evidence.before_run_id!==left.run.run_id || evidence.after_run_id!==right.run.run_id ||
        evidence.error?.code==='INVALID_EVIDENCE'))) return null;
    const cards=index(evidence?.cards,c=>typedKey(c.case_id,c.repeat)),rows=[];
    for(let repeat=1;repeat<=right.run.repeats;repeat++) {
      for(const caseId of right.run.case_ids) {
        const id=typedKey(caseId,repeat);
        let old=saved(left,id), now=saved(right,id);
        if(old && now && old.receipt.case_hash!==now.receipt.case_hash){old=null;now=null;}
        const a=shown(old), b=shown(now), card=cardFor(cards,old,now,right.run);
        const trace=card?executingTrace(now,right,card):null;
        const verified=verifiedEvidence(left,right,now,card,trace);
        if (trace && text(card.before) && text(card.after)) {
          a.label=card.before;
          b.label=card.after;
        }
        rows.push({id,caseId,repeat,title:caseTitle(caseId,card,trace,right,now),
          caseText:text(trace?.payload.case.raw_text)?trace.payload.case.raw_text:null,group:category(a,b),before:a,after:b,
          actionDescription:now && text(now.action.description)?now.action.description:null,
          ...followupFor(right,verified,card,trace,now),
          evidence:verified,...caseConditions(right,now,card,trace,verified)});
      }
    }
    return {workspaceId:right.run.workspace_id,title:right.run.domain.title,beforeRunId:left.run.run_id,afterRunId:right.run.run_id,
      beforeVersion:left.run.domain.version,afterVersion:right.run.domain.version,rows};
  }
  return {build};
})();
