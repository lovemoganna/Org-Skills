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
function lookup(query,facts={},limit=4){
 if(typeof query!=="string"||!query.trim()||!facts||typeof facts!=="object"||Array.isArray(facts)||!Number.isInteger(limit)||limit<1||limit>7)throw Error("invalid lookup input");
 const q=query.toLowerCase();
 return cards.map(c=>({c,score:c.tags.filter(t=>q.includes(t)).length})).filter(x=>x.score>0)
 .map(({c,score})=>{
  const contradicted=[],unknown=[];
  for(const [k,want] of Object.entries(c.required)){
   if(!Object.hasOwn(facts,k)||typeof facts[k]!=="boolean")unknown.push(k);
   else if(facts[k]!==want)contradicted.push(k);
  }
  const status=contradicted.length?"REJECT":unknown.length?"CHECK":c.state==="candidate"?"UNVERIFIED":"APPLICABLE";
  return {id:c.id,score,status,contradicted,unknown,evidence:c.evidence,scope:c.state,...(status==="APPLICABLE"||status==="UNVERIFIED"?{action:c.action}:{})};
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
 return {passed:tests.length+1};
}
module.exports={cards,lookup,selfTest};
if(typeof require!=="undefined"&&require.main===module){
 const fs=require("node:fs");
 if(process.argv[2]==="--self-test")console.log(JSON.stringify(selfTest()));
 else {const x=JSON.parse(fs.readFileSync(0,"utf8"));console.log(JSON.stringify(lookup(x.query,x.facts,x.limit??4),null,2))}
}

// Live observed pilot evidence (read-only; no merge or production change):
// {"scope":"actual GitHub state; deterministic lookup, not independent model A/B","base":"25fc5c983357c5c2fc0b0797e79d4553a70dc49d","main":"15577713596a808e27fbab0896ce7e98399d563a","candidate":"ba360c631aee37291ea986366f7558e3a1170fd9","behind":13,"ahead":14,"overlap":[".github/workflows/legion-contract.yml",".github/workflows/skill-router-v2-candidate.yml",".github/workflows/skills-regression.yml","skills/skill-router/SKILL.md"],"facts":{"required_checks_missing":false,"required_checks_success":true,"pr_review_record_missing":true,"base_in_head_history":false,"overlapping_changed_paths":true},"old":[{"id":"independent-review","status":"APPLICABLE"},{"id":"missing-checks","status":"REJECT"}],"new":[{"id":"diverged-release","status":"APPLICABLE"},{"id":"independent-review","status":"REJECT"},{"id":"missing-checks","status":"REJECT"}],"tests":{"passed":18}}
