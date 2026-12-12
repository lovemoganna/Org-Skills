"use strict";
// Pure evidence-record checks; no external calls or authorization.
function nonempty(x){return typeof x==="string"&&x.trim().length>0}

function history(rows){
 if(!Array.isArray(rows))throw Error("records must be an array");
 const ids=new Set(),groups=new Map(),excluded=[];
 for(const r of rows){
  if(!r||!["run_id","task_id","skill_ref","source_ref","outcome"].every(k=>nonempty(r[k]))||!["PASS","FAIL","UNKNOWN"].includes(r.outcome))throw Error("invalid record");
  if(ids.has(r.run_id))throw Error("duplicate run_id");ids.add(r.run_id);
  if(r.kind!=="observed"||r.outcome!=="FAIL"||!nonempty(r.mechanism)||!nonempty(r.failure_evidence)){excluded.push(r.run_id);continue}
  if(!groups.has(r.mechanism))groups.set(r.mechanism,[]);
  groups.get(r.mechanism).push(r);
 }
 return {candidates:[...groups].map(([mechanism,items])=>({mechanism,distinct_tasks:new Set(items.map(r=>r.task_id)).size,runs:items.map(r=>r.run_id),sources:items.map(r=>r.source_ref),status:new Set(items.map(r=>r.task_id)).size>=2?"REVIEW_CANDIDATE":"SINGLE_CASE"})),excluded,scope:"record screening only; source truth and causal grouping require independent review"};
}

function transition(spec,events){
 if(!spec||!Array.isArray(spec.states)||!spec.states.length||!spec.states.every(nonempty)||new Set(spec.states).size!==spec.states.length||!spec.states.includes(spec.initial)||!Array.isArray(spec.edges)||!Array.isArray(events))throw Error("invalid specification");
 const edges=new Map(),ids=new Set(),ops=new Set(),states=new Map(),violations=[];
 for(const e of spec.edges){if(!e||!spec.states.includes(e.from)||!spec.states.includes(e.to)||!nonempty(e.action)||typeof e.requires_evidence!=="boolean"||typeof e.requires_operation!=="boolean")throw Error("invalid edge");const key=JSON.stringify([e.from,e.action,e.to]);if(edges.has(key))throw Error("duplicate edge");edges.set(key,e)}
 if(events.length===0)return {passed:false,violations:[{reason:"missing_trace"}],final_states:{},scope:"no observed transition; not verified"};
 for(const e of events){
  if(!e||!["id","entity","from","to","action"].every(k=>nonempty(e[k])))throw Error("invalid event");
  const current=states.get(e.entity)??spec.initial,edge=edges.get(JSON.stringify([e.from,e.action,e.to]));
  let reason=null;
  if(ids.has(e.id))reason="duplicate_event";
  else if(current!==e.from)reason="wrong_previous_state";
  else if(!edge)reason="illegal_transition";
  else if(edge.requires_evidence&&!nonempty(e.evidence_ref))reason="missing_evidence";
  else if(edge.requires_operation&&(!nonempty(e.operation_id)||ops.has(e.operation_id)))reason="missing_or_duplicate_operation";
  ids.add(e.id);
  if(reason){violations.push({event:e.id,entity:e.entity,reason});continue}
  if(edge.requires_operation)ops.add(e.operation_id);
  states.set(e.entity,e.to);
 }
 return {passed:violations.length===0,violations,final_states:Object.fromEntries(states),scope:"declared transition and supplied trace consistency only; not proof of runtime enforcement or evidence authenticity"};
}

function prGate(expected,receipt){
 const keys=["head_sha","base_sha","gate_id"];
 if(!expected||!receipt||!keys.every(k=>nonempty(expected[k])&&expected[k]===receipt[k])||!nonempty(receipt.evidence_ref)||!Array.isArray(expected.required_checks)||!expected.required_checks.length||!expected.required_checks.every(nonempty)||new Set(expected.required_checks).size!==expected.required_checks.length||!Array.isArray(receipt.checks))return false;
 const seen=new Set();
 for(const c of receipt.checks){if(!c||!nonempty(c.id)||seen.has(c.id)||!nonempty(c.evidence_ref)||c.status!=="PASS")return false;seen.add(c.id)}
 return expected.required_checks.every(k=>seen.has(k));
}
module.exports={history,transition,prGate};
if(require.main===module){try{const fs=require("node:fs");const input=JSON.parse(fs.readFileSync(process.argv[3],"utf8"));const kind=process.argv[2];let result;if(kind==="history")result=history(input);else if(kind==="transition")result=transition(input.spec,input.events);else if(kind==="pr")result={passed:prGate(input.expected,input.receipt)};else throw Error("unknown mode");console.log(JSON.stringify(result,null,2));process.exitCode=result.passed===false?1:0;}catch(e){console.error(e.message);process.exitCode=2;}}
