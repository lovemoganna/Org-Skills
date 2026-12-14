// Cross-layer integration: deterministic callbacks exercise runtime and actual helper modules.
async function runSystem(lib,input,expected) {
  const task="Assess release readiness without changing main",id="integrated-read-only",assert=(ok,msg)=>{if(!ok)throw Error(msg)};
  const names=["scan","revise","decide"],calls={scan:0,revise:0,decide:0},reads={rules:0,prs:0};
  let saved,peak=0,active=0,checks=0,writes=0,selects=0;
  const contract={task,id,version:"v1",criteria:[{id:"decision",statement:"Exact observed readiness gaps, updated rule status, queue scenario and safe retirement decision"}],writes:[]};
  const governance={getContract:async()=>contract,checkEvidence:async({state})=>{
    checks++;
    const value=JSON.parse(state.results.decide.model_output);
    return {passed:JSON.stringify(value)===JSON.stringify(expected),evidence:{value,expected}};
  }};
  const make=()=>lib.natural(lib.host({
    mcp__Fixture__read:async({key})=>{active++;peak=Math.max(peak,active);reads[key]++;await Promise.resolve();active--;return {value:input[key]};},
    mcp__GitHub__create_file:async()=>{writes++;return {result:{commit_sha:"forbidden"}}}
  },{approvedAdapters:{"fixture.read":{effect:"read",names:["mcp__Fixture__read"],check:r=>r.value!=null}},readBatchSize:1,checkpoint:async s=>{saved=JSON.stringify(s)},authorizeWrite:async()=>true}),{
    catalog:names.map(name=>({name,path:"fixture/"+name})),readSkill:async()=> "pinned fixture instructions",governance,
    select:async()=>{selects++;return {actions:[
      {id:"rules",kind:"tool",target:"fixture.read",args:{key:"rules"}},
      {id:"prs",kind:"tool",target:"fixture.read",args:{key:"prs"}},
      {id:"scan",kind:"skill",target:"scan",depends_on:["rules","prs"]},
      {id:"revise",kind:"skill",target:"revise",depends_on:["rules"]},
      {id:"decide",kind:"skill",target:"decide",depends_on:["scan","revise"]}],
      acceptance:[{id:"decision",evidence_from:["decide"]}]};},
    analyze:async({step,inputs})=>{
      calls[step.id]++;
      const raw=k=>inputs[k].raw.value;
      const model=k=>JSON.parse(inputs[k].model_output);
      let out;
      if(step.id==="scan"){
        const x=lib.audit.inspectRequiredChecks(raw("rules"),raw("prs"));
        out=x.rows.map(r=>({number:r.number,missing:r.missing.length,failed:r.failed.length,unknown:r.unknown.length}));
      }else if(step.id==="revise"){
        if(calls.revise===1)return {blocked:"injected analysis failure"};
        const current=raw("rules").filter(r=>r.type==="required_status_checks").length?"required":"none";
        out=lib.revision.reassess({policy:"none",baseline:"same"},{policy:current,baseline:"same"},
          [{id:"release",facts:["policy"],parents:[]},{id:"baseline",facts:["baseline"],parents:[]}]).claims.map(c=>c.state);
      }else{
        out={scan:model("scan"),revision:model("revise"),queue:lib.queue.simulate({initial:20,arrivals:Array(5).fill(130),capacity:Array(5).fill(100),limit:100}).end,
          retirement:lib.retirement.assess({id:"duplicate checks",comparableEvidence:true,replacementAvailable:false,cases:[{id:"same files",result:"pass"}]}).decision};
      }
      return {output:JSON.stringify(out),source:"deterministic integration fixture"};
    },verify:async()=>({checks:[{id:"decision",passed:true,evidence:{claimed:true}}]})
  });
  const initial=await make().run(task,{id});
  const snapshot=JSON.parse(saved);
  assert(initial.status==="BLOCKED"&&snapshot.results.scan.status==="SUCCESS"&&!snapshot.results.revise&&checks===0&&writes===0,"save only completed sibling");
  const final=await make().run(task,{state:JSON.parse(saved)});
  assert(final.status==="VERIFIED"&&calls.scan===1&&calls.revise===2&&calls.decide===1&&reads.rules===1&&reads.prs===1&&peak===1&&checks===1&&writes===0&&selects===1,"combined resume and independent result check");
  return {initial:initial.status,final:final.status,calls,reads,peak,checks,writes,output:JSON.parse(final.state.results.decide.model_output)};
}
function fixture(){
  const h="a".repeat(40),rule={type:"required_status_checks",parameters:{required_status_checks:[{context:"gate",integration_id:42}]}};
  return {input:{rules:[rule],prs:[{number:1,head:h,checks:{total_count:0,check_runs:[]}},{number:2,head:h,checks:{total_count:1,check_runs:[{name:"gate",app:{id:42},head_sha:h,status:"completed",conclusion:"success"}]}}]},
    expected:{scan:[{number:1,missing:1,failed:0,unknown:0},{number:2,missing:0,failed:0,unknown:0}],revision:["RECHECK","NO_OBSERVED_CHANGE"],queue:170,retirement:"HOLD"}};
}
module.exports={runSystem,fixture};
if(typeof require!=="undefined"&&require.main===module){
  const {test}=require("node:test");
  const lib={host:require("../legion_host").legionHost,natural:require("../natural_host").naturalHost,
    audit:require("../../../decision-first-agent/scripts/audit_required_checks"),queue:require("../../../causal-net-loop/scripts/queue_scenario"),
    revision:require("../../../causal-net-loop/scripts/reassess_dependencies"),retirement:require("../../../../scripts/retirement_preflight")};
  test("combined governance, capacity, recovery, and decision evidence",async()=>{const f=fixture();console.log(JSON.stringify(await runSystem(lib,f.input,f.expected)))});
}
