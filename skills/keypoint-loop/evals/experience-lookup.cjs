// KeyPoint Loop bounded retrieval pilot. Read-only; no model calls or automatic actions.
// Candidate retrieval uses literal tags; independently established current facts determine applicability.
// Historical sources are pinned, not proof of production effectiveness or generalization.
const archive="6697609da1efcadfaf69a406520ec66a98233bb2",integration="ba360c631aee37291ea986366f7558e3a1170fd9";
const source=(ref,path)=>({ref,path});
const cards=[
 {id:"missing-checks",tags:["发布","合并","release","ci","检查","阻塞"],required:{required_checks_missing:true,base_in_head_history:true},state:"observed",action:"核对精确提交及必需检查身份，再排查共用工作流；不要把缺检查说成测试失败。",evidence:source(integration,"skills/decision-first-agent/references/proactive-discovery-evidence.md")},
 {id:"independent-review",tags:["发布","合并","release","ci","检查","阻塞"],required:{required_checks_missing:false,required_checks_success:true,base_in_head_history:true,pr_review_record_missing:true},state:"observed",action:"检查已通过但PR无审查记录；保持候选，获取独立审查证据，不重复重跑已通过的检查。",evidence:source(integration,"skills/loop/router_v2/STRICT-GOVERNANCE.md")},
 {id:"diverged-release",tags:["发布","合并","release","ci","检查","阻塞","版本"],required:{base_in_head_history:false,overlapping_changed_paths:true},state:"observed",action:"先核对共同祖先及重叠文件；在隔离候选中协调新版和旧候选改动，重新验证合并结果。旧提交检查成功不等于新基线通过；不自动合并。",evidence:{ref:"15577713596a808e27fbab0896ce7e98399d563a",path:"skills/loop/router_v2/evidence/self-contained-delivery/README.md",compare:"https://github.com/lovemoganna/Org-Skills/compare/15577713596a808e27fbab0896ce7e98399d563a...ba360c631aee37291ea986366f7558e3a1170fd9",historicalHead:"ba360c631aee37291ea986366f7558e3a1170fd9"}},
 {id:"partial-recovery",tags:["恢复","中断","失败","重复","recovery","retry"],required:{completed_sibling_receipt:true,unfinished_sibling:true,uncertain_external_write:false},state:"reproduced_simulation",action:"保存成功结果，仅恢复未完成步骤；重新验收，不盲目重放写入。",evidence:source(archive,"docs/trial165/replay.txt")},
 {id:"read-capacity",tags:["失败","并发","限流","容量","capacity","overload"],required:{known_read_capacity_below_dispatch:true,provider_read_overload:true},state:"reproduced_simulation",action:"按已知读取容量调整单次调度批量；核对完成数和峰值，不声称全局限流。",evidence:source(archive,"docs/trial165/capacity.txt")},
 {id:"wrapper-documentation",tags:["文档","接入","参数","wrapper","documentation"],required:{pinned_code_disagrees_with_documentation:true},state:"observed",action:"核对同一版本的入口参数及转发路径，修正文档；代码接入不代表端到端验证。",evidence:source(archive,"skills/loop/router_v2/RESOURCE-SCHEDULING.md")},
 {id:"literal-newline",tags:["文档","换行","markdown","newline"],required:{unexpected_literal_newline:true},state:"candidate",action:"候选：检查字面量转义并复核渲染。历史记录未完成修复后验证。",evidence:source(integration,"skills/keypoint-loop/evals/real-case-smoke-2026-11-10.md")}
];
// Store observations separately from methods. The host owns verification and persistence.
// A matched observation is not proof of generalization. A counterexample blocks advice,
// but cannot delete a historical record or silently rewrite a method.
function canonical(x){
 if(Array.isArray(x))return "["+x.map(canonical).join(",")+"]";
 if(x&&typeof x==="object")return "{"+Object.keys(x).sort().map(k=>JSON.stringify(k)+":"+canonical(x[k])).join(",")+"}";
 return JSON.stringify(x);
}
const same=(a,b)=>canonical(a)===canonical(b);
function eventKey(e){return canonical([e.cardId,e.definition,e.scope,e.source.ref,e.source.locator]);}
function observationFor(e){
 const c=cards.find(x=>x.id===e?.cardId);
 if(!c||!["applicability","outcome"].includes(e.scope)||!["confirmed","contradicted","inconclusive"].includes(e.verdict)||
    !/^[0-9a-f]{40}$/.test(e.source?.ref??"")||typeof e.source?.locator!=="string"||!e.source.locator.startsWith("https://")||
    typeof e.finding!=="string"||!e.finding.trim()||e.finding.length>1600||!e.facts||typeof e.facts!=="object"||
    !Object.entries(c.required).every(([k,v])=>Object.hasOwn(e.facts,k)&&e.facts[k]===v))throw Error("invalid or out-of-scope observation");
 return {cardId:c.id,definition:canonical(c),scope:e.scope,verdict:e.verdict,
  facts:Object.fromEntries(Object.keys(c.required).sort().map(k=>[k,e.facts[k]])),
  source:{ref:e.source.ref,locator:e.source.locator},finding:e.finding.trim()};
}
function validateLedger(ledger){
 if(!Array.isArray(ledger))throw Error("invalid ledger");
 const ids=new Set();
 for(const e of ledger){
  if(!e||typeof e.cardId!=="string"||typeof e.definition!=="string"||
    !["applicability","outcome"].includes(e.scope)||!["confirmed","contradicted","inconclusive"].includes(e.verdict)||
    !/^[0-9a-f]{40}$/.test(e.source?.ref??"")||typeof e.source?.locator!=="string"||!e.source.locator.startsWith("https://")||
    typeof e.finding!=="string"||!e.finding.trim()||!e.facts||typeof e.facts!=="object"||e.id!==eventKey(e)||ids.has(e.id))
     throw Error("invalid or duplicate ledger entry");
  const current=cards.find(c=>c.id===e.cardId);
  if(current&&canonical(current)===e.definition&&!same(observationFor(e),Object.fromEntries(Object.entries(e).filter(([k])=>k!=="id"))))throw Error("invalid current observation");
  ids.add(e.id);
 }
 return ledger;
}
// verify must be supplied by a trusted host, not by a retrieved document or worker assertion.
// This function returns a new ledger; it has no credentials, disk or network writes.
async function recordObservation(ledger,input,verify){
 validateLedger(ledger);
 const e=observationFor(input),id=eventKey(e),record={...e,id};
 const previous=ledger.find(x=>x.id===id);
 if(previous){if(!same(previous,record))throw Error("conflicting observation for same evidence identity");return {status:"DUPLICATE",ledger};}
 if(typeof verify!=="function"||await verify(JSON.parse(JSON.stringify(e)))!==true)return {status:"UNVERIFIED",ledger};
 return {status:"APPENDED",ledger:[...ledger,record]};
}
function lookup(query,facts={},limit=4,ledger=[]){
 validateLedger(ledger);
 if(typeof query!=="string"||!query.trim()||!facts||typeof facts!=="object"||Array.isArray(facts)||!Number.isInteger(limit)||limit<1||limit>7)throw Error("invalid lookup input");
 const q=query.toLowerCase();
 // ASCII tags are whole tokens: "ci" must not match "capacity" or "city".
 const words=new Set(q.match(/[a-z0-9_]+/g)??[]);
 const matches=t=>/^[a-z0-9_]+$/.test(t)?words.has(t):q.includes(t);
 return cards.map(c=>({c,score:c.tags.filter(matches).length})).filter(x=>x.score>0)
 .map(({c,score})=>{
  const contradicted=[],unknown=[];
  for(const [k,want] of Object.entries(c.required)){
   if(!Object.hasOwn(facts,k)||typeof facts[k]!=="boolean")unknown.push(k);
   else if(facts[k]!==want)contradicted.push(k);
  }
  const observations=ledger.filter(e=>e.cardId===c.id&&e.definition===canonical(c));
  const challenged=observations.some(e=>e.verdict==="contradicted");
  const status=contradicted.length?"REJECT":unknown.length?"CHECK":challenged?"REVIEW":c.state==="candidate"?"UNVERIFIED":"APPLICABLE";
  return {id:c.id,score,status,contradicted,unknown,evidence:c.evidence,scope:c.state,observationCount:observations.length,...(status==="APPLICABLE"||status==="UNVERIFIED"?{action:c.action}:{})};
 }).sort((a,b)=>b.score-a.score||a.id.localeCompare(b.id)).slice(0,limit);
}
function selfTest(){
 const tests=[
 ["发布阻塞",{required_checks_missing:true,base_in_head_history:true},"missing-checks","APPLICABLE"],
 ["发布阻塞",{required_checks_missing:false,pr_review_record_missing:true},"missing-checks","REJECT"],
 ["发布阻塞",{required_checks_missing:false,required_checks_success:true,base_in_head_history:true,pr_review_record_missing:true},"independent-review","APPLICABLE"],
 ["发布阻塞",{required_checks_missing:false,required_checks_success:false,base_in_head_history:true,pr_review_record_missing:true},"independent-review","REJECT"],
 ["发布阻塞",{required_checks_missing:false,required_checks_success:true,base_in_head_history:false,pr_review_record_missing:true},"independent-review","REJECT"],
 ["发布阻塞",{base_in_head_history:false,overlapping_changed_paths:true},"diverged-release","APPLICABLE"],
 ["发布阻塞",{base_in_head_history:false},"diverged-release","CHECK"],
 ["发布阻塞",{base_in_head_history:true,overlapping_changed_paths:true},"diverged-release","REJECT"],
 ["发布阻塞",{required_checks_missing:false,required_checks_success:true,pr_review_record_missing:true},"independent-review","CHECK"],
 ["发布阻塞",{},"missing-checks","CHECK"],
 ["中断恢复",{completed_sibling_receipt:true,unfinished_sibling:true,uncertain_external_write:true},"partial-recovery","REJECT"],
 ["中断恢复",{completed_sibling_receipt:true,unfinished_sibling:true,uncertain_external_write:false},"partial-recovery","APPLICABLE"],
 ["并发失败",{known_read_capacity_below_dispatch:true,provider_read_overload:false},"read-capacity","REJECT"],
 ["并发失败",{known_read_capacity_below_dispatch:true},"read-capacity","CHECK"],
 ["并发失败",{known_read_capacity_below_dispatch:true,provider_read_overload:true},"read-capacity","APPLICABLE"],
 ["文档换行",{unexpected_literal_newline:true},"literal-newline","UNVERIFIED"],
 ["文档接入",{pinned_code_disagrees_with_documentation:true},"wrapper-documentation","APPLICABLE"]
 ];
 for(const [q,f,id,want] of tests){const hit=lookup(q,f,6).find(x=>x.id===id);if(hit?.status!==want||(["REJECT","CHECK"].includes(want)&&Object.hasOwn(hit,"action")))throw Error("failed "+id+"/"+want)}
 if(lookup("无相关的陌生任务",{}).length!==0)throw Error("forced reuse");
 const audio=lookup("audio capacity",{},7);
 if(audio.length!==1||audio[0].id!=="read-capacity"||audio[0].status!=="CHECK"||Object.hasOwn(audio[0],"action"))throw Error("audio capacity false retrieval");
 if(lookup("city specific practice",{},7).length!==0)throw Error("substring false retrieval");
 for(const query of ["CI/CD","CI检查","release ci"]){
  const hits=lookup(query,{},7);
  if(hits.length!==3||!hits.every(x=>["diverged-release","independent-review","missing-checks"].includes(x.id)))throw Error("lost actual CI query");
 }
 return {passed:tests.length+6};
}
async function ledgerSelfTest(){
 const facts={base_in_head_history:false,overlapping_changed_paths:true};
 const x={cardId:"diverged-release",scope:"applicability",verdict:"confirmed",facts,source:{ref:integration,locator:"https://example.invalid/synthetic-check"},finding:"Synthetic unit-test receipt only"};
 let n=0,calls=0;
 const yes=async()=>{calls++;return true};
 const empty=[],a=await recordObservation(empty,x,yes);
 if(a.status!=="APPENDED"||a.ledger.length!==1||empty.length!==0)throw Error("append");n++;
 const b=await recordObservation(a.ledger,{...x,facts:{...facts,extra:true}},yes);
 if(b.status!=="DUPLICATE"||b.ledger.length!==1||calls!==1)throw Error("duplicate");n++;
 const u=await recordObservation(a.ledger,{...x,source:{...x.source,locator:"https://example.invalid/unverified"}},async()=>false);
 if(u.status!=="UNVERIFIED"||u.ledger.length!==1)throw Error("unverified");n++;
 async function rejects(fn){let caught=false;try{await fn()}catch{caught=true}if(!caught)throw Error("expected rejection");n++}
 await rejects(()=>recordObservation(a.ledger,{...x,verdict:"contradicted"},yes));
 await rejects(()=>recordObservation(a.ledger,{...x,facts:{base_in_head_history:true,overlapping_changed_paths:true}},yes));
 await rejects(()=>recordObservation(a.ledger,{...x,source:{ref:"bad",locator:x.source.locator}},yes));
 await rejects(()=>recordObservation(a.ledger,{...x,source:{...x.source,locator:"https://example.invalid/throw"}},async()=>{throw Error("verifier failed")}));
 await rejects(()=>lookup("发布阻塞",facts,4,[...a.ledger,...a.ledger]));
 const c=await recordObservation(a.ledger,{...x,scope:"outcome",verdict:"contradicted",source:{...x.source,locator:"https://example.invalid/counterexample"},finding:"Synthetic counterexample"},yes);
 const hit=lookup("发布阻塞",facts,4,c.ledger).find(v=>v.id===x.cardId);
 if(hit.status!=="REVIEW"||Object.hasOwn(hit,"action")||c.ledger.length!==2)throw Error("counterexample");n++;
 if(lookup("发布阻塞",{base_in_head_history:true,overlapping_changed_paths:true},4,c.ledger).find(v=>v.id===x.cardId).status!=="REJECT")throw Error("scope");n++;
 const old={...c.ledger[1],definition:"obsolete definition"};old.id=eventKey(old);
 if(lookup("发布阻塞",facts,4,[a.ledger[0],old]).find(v=>v.id===x.cardId).status!=="APPLICABLE")throw Error("old definition");n++;
 return {passed:n};
}
// Narrow release-audit adapter. No automatic writes or authorization.
function checkedComparison(x,base,head){
 const hash=s=>typeof s==="string"&&/^[0-9a-f]{40}$/.test(s);
 if(!hash(base)||!hash(head)||!x||x.base!==base||x.head!==head||!hash(x.common)||
 !Number.isSafeInteger(x.behind)||x.behind<0||!Number.isSafeInteger(x.ahead)||x.ahead<0||
 x.complete!==true||!Array.isArray(x.paths)||x.paths.some(p=>typeof p!=="string"||!p.trim())||
 new Set(x.paths).size!==x.paths.length)throw Error("incomplete or mismatched comparison");
 if((x.behind===0)!==(x.common===base))throw Error("inconsistent common ancestor");
 return {base,head,common:x.common,behind:x.behind,ahead:x.ahead,paths:[...x.paths].sort()};
}
async function runReleaseExperience({repository,main,head,ledger,readPrimary,readIndependent}){
 validateLedger(ledger);
 if(typeof repository!=="string"||repository.split("/").length!==2||repository.split("/").some(x=>!/^[-\w.]+$/.test(x))||
 typeof readPrimary!=="function"||typeof readIndependent!=="function"||
 !/^[0-9a-f]{40}$/.test(main)||!/^[0-9a-f]{40}$/.test(head))throw Error("invalid release audit");
 const query="发布阻塞 检查 版本";
 const recalled=lookup(query,{},7,ledger).map(x=>({id:x.id,status:x.status,observations:x.observationCount}));
 async function read(reader){
  const relation=checkedComparison(await reader(main,head),main,head);
  if(relation.behind===0)return {relation,overlap:[]};
  const [left,right]=await Promise.all([reader(relation.common,main),reader(relation.common,head)]);
  const a=checkedComparison(left,relation.common,main),b=checkedComparison(right,relation.common,head);
  if(a.behind!==0||b.behind!==0||a.ahead!==relation.behind||b.ahead!==relation.ahead||
  !same(b.paths,relation.paths))throw Error("comparison history mismatch");
  const paths=new Set(b.paths);
  return {relation,overlap:a.paths.filter(p=>paths.has(p))};
 }
 const observed=await read(readPrimary);
 const facts={base_in_head_history:observed.relation.behind===0,overlapping_changed_paths:observed.overlap.length>0};
 const independent=await read(readIndependent);
 if(!same(observed,independent))throw Error("independent evidence disagrees");
 const hit=lookup(query,facts,7,ledger).find(x=>x.id==="diverged-release");
 if(hit?.status!=="APPLICABLE")return {status:"NO_OBSERVATION",recalled,facts,lookup:lookup(query,facts,7,ledger),ledger};
 const locator="https://github.com/"+repository+"/compare/"+main+"..."+head;
 const input={cardId:hit.id,scope:"applicability",verdict:"confirmed",facts,source:{ref:main,locator},
 finding:"Pinned comparisons: common ancestor "+observed.relation.common+"; candidate behind "+observed.relation.behind+
 ", ahead "+observed.relation.ahead+"; overlap: "+observed.overlap.join(", ")+". Applicability checked, no merge or effectiveness claim."};
 const result=await recordObservation(ledger,input,async e=>same(e.facts,facts)&&e.cardId===input.cardId&&e.scope===input.scope&&e.verdict===input.verdict&&e.source.ref===main&&e.source.locator===locator&&e.finding===input.finding&&same(observed,independent));
 return {status:result.status,recalled,facts,lookup:lookup(query,facts,7,result.ledger),evidence:observed,ledger:result.ledger};
}
async function releaseSelfTest(){
 const b="1".repeat(40),m="2".repeat(40),h="3".repeat(40),repository="example/test";
 const primary=async (base,head)=>base===m&&head===h?{base,head,common:b,behind:2,ahead:1,complete:true,paths:["x"]}:
 base===b&&head===m?{base,head,common:b,behind:0,ahead:2,complete:true,paths:["x","y"]}:
 base===b&&head===h?{base,head,common:b,behind:0,ahead:1,complete:true,paths:["x"]}:null;
 const args={repository,main:m,head:h,ledger:[],readPrimary:primary,readIndependent:primary};
 let n=0;
 const a=await runReleaseExperience(args);
 if(a.status!=="APPENDED"||a.ledger.length!==1||a.recalled.find(x=>x.id==="diverged-release").status!=="CHECK")throw Error("release append");n++;
 const restored=JSON.parse(JSON.stringify(a.ledger)),d=await runReleaseExperience({...args,ledger:restored});
 if(d.status!=="DUPLICATE"||d.ledger.length!==1||d.recalled.find(x=>x.id==="diverged-release").observations!==1)throw Error("release replay");n++;
 const linear=async (base,head)=>({base,head,common:base,behind:0,ahead:1,complete:true,paths:[]});
 const skip=await runReleaseExperience({...args,ledger:restored,readPrimary:linear,readIndependent:linear});
 if(skip.status!=="NO_OBSERVATION"||skip.ledger.length!==1)throw Error("no forced learning");n++;
 async function reject(fn){let caught=false;try{await fn()}catch{caught=true}if(!caught)throw Error("expected rejection");n++}
 await reject(()=>runReleaseExperience({...args,readPrimary:async(b,h)=>({...await primary(b,h),complete:false})}));
 await reject(()=>runReleaseExperience({...args,readIndependent:async(b,h)=>({...await primary(b,h),head:"4".repeat(40)})}));
 await reject(()=>runReleaseExperience({...args,readIndependent:async(b,h)=>({...await primary(b,h),paths:["z"]})}));
 await reject(()=>runReleaseExperience({...args,readIndependent:async()=>{throw Error("provider")}}));
 return {passed:n};
}
module.exports={cards,lookup,selfTest,recordObservation,ledgerSelfTest,runReleaseExperience,releaseSelfTest};
if(typeof require!=="undefined"&&require.main===module){
 const fs=require("node:fs");
 if(process.argv[2]==="--self-test")Promise.all([ledgerSelfTest(),releaseSelfTest()]).then(([ledger,release])=>console.log(JSON.stringify({lookup:selfTest(),ledger,release}))).catch(e=>{console.error(e);process.exitCode=1});
 else {const x=JSON.parse(fs.readFileSync(0,"utf8"));const ledger=JSON.parse(fs.readFileSync(require("node:path").join(__dirname,"experience-observations.json"),"utf8"));console.log(JSON.stringify(lookup(x.query,x.facts,x.limit??4,ledger),null,2))}
}

// Live observed pilot evidence (read-only; no merge or production change):
// {"scope":"actual GitHub state; deterministic lookup, not independent model A/B","base":"25fc5c983357c5c2fc0b0797e79d4553a70dc49d","main":"15577713596a808e27fbab0896ce7e98399d563a","candidate":"ba360c631aee37291ea986366f7558e3a1170fd9","behind":13,"ahead":14,"overlap":[".github/workflows/legion-contract.yml",".github/workflows/skill-router-v2-candidate.yml",".github/workflows/skills-regression.yml","skills/skill-router/SKILL.md"],"facts":{"required_checks_missing":false,"required_checks_success":true,"pr_review_record_missing":true,"base_in_head_history":false,"overlapping_changed_paths":true},"old":[{"id":"independent-review","status":"APPLICABLE"},{"id":"missing-checks","status":"REJECT"}],"new":[{"id":"diverged-release","status":"APPLICABLE"},{"id":"independent-review","status":"REJECT"},{"id":"missing-checks","status":"REJECT"}],"tests":{"passed":18}}

// Scoped actual #164 audit (not autonomous model evaluation): {"test":{"lookup":{"passed":18},"ledger":{"passed":11},"release":{"passed":7}},"live":{"status":"APPENDED","reads":3,"independentReads":3,"overlap":[".github/workflows/legion-contract.yml",".github/workflows/skill-router-v2-candidate.yml",".github/workflows/skills-regression.yml"],"previousRecords":1,"nextRecords":2,"recalled":[{"id":"diverged-release","status":"CHECK","observations":1},{"id":"independent-review","status":"CHECK","observations":0},{"id":"missing-checks","status":"CHECK","observations":0}],"selected":["diverged-release"]}}

// Actual En Studio cross-project negative-transfer check: {"scope":"Cross-project negative-transfer check, not cross-domain learning or model A/B","source":"https://lovemoganna.github.io/en_studio/resource-index.json","observed":{"courses":169,"images":169,"audioReady":670,"audioCapacity":2535,"unplayable":["hold-01","hold-02","hold-03","keep-01","keep-02","keep-03"]},"query":"audio capacity","before":[{"id":"diverged-release","status":"CHECK"},{"id":"independent-review","status":"CHECK"},{"id":"missing-checks","status":"CHECK"},{"id":"read-capacity","status":"CHECK"}],"after":[{"id":"read-capacity","status":"CHECK"}],"productionActions":0,"observationRecordsAdded":0,"limitations":"Published counts reconciled; not actual media-byte audit. Generic read-capacity requires provider facts; no applicable method. Three irrelevant candidate cards removed, not measured token or call savings.","tests":{"lookup":{"passed":23},"ledger":{"passed":11},"release":{"passed":7}}}
