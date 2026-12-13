// Synthetic failure injection; checkpoints are serialized and reloaded into fresh hosts.
async function scenario(host,natural,mode) {
  const task="Analyze two sources then combine";
  let saved,calls={a:0,b:0,c:0},writes=0,checks=0,selects=0;
  const config={
    catalog:["a","b","c"].map(name=>({name,path:"skills/"+name+"/SKILL.md"})),
    select:async()=>{selects++;return {actions:[
      {id:"a",kind:"skill",target:"a"},{id:"b",kind:"skill",target:"b"},
      {id:"c",kind:"skill",target:"c",depends_on:["a","b"]},
      {id:"w",kind:"tool",target:"github.create_file",args:{path:"test.txt",content:"fixture"},depends_on:["c"]}],
      acceptance:[{id:"done",evidence_from:["w"]}]};},
    readSkill:async s=>"instructions for "+s.name,
    analyze:async ({step})=>{calls[step.id]++;if(step.id==="b"&&calls.b===1){
      if(mode==="throw")throw Error("synthetic unavailable model");
      return {blocked:"synthetic unavailable model"};
    }return {output:"completed "+step.id,source:"fixture"};},
    verify:async()=>{checks++;return {checks:[{id:"done",passed:true,evidence:{fixture:true}}]};}
  };
  const make=()=>natural(host({mcp__GitHub__create_file:async()=>{writes++;return {result:{commit_sha:"fixture"}}}},
     {checkpoint:async s=>{saved=JSON.stringify(s)},authorizeWrite:async()=>true}),config);
  let first,threw=false;
  try{first=await make().run(task)}catch{threw=true}
  const prior=JSON.parse(saved);
  const snapshot={savedA:prior.results.a?.status??null,savedB:prior.results.b?.status??null,
    pending:prior.pending_model?.map(x=>x.id),writesBeforeResume:writes};
  const final=await make().run(task,{state:JSON.parse(saved)});
  return {first:first?.status??"THREW",threw,...snapshot,final:final.status,calls,writes,checks,selects};
}
async function exercise(host,natural) {
  const ok=(b,msg)=>{if(!b)throw Error(msg)};
  const blocked=await scenario(host,natural,"blocked"),thrown=await scenario(host,natural,"throw");
  for(const v of [blocked,thrown]){
    ok(v.first==="BLOCKED"&&!v.threw&&v.savedA==="SUCCESS"&&v.savedB===null,"partial saved");
    ok(v.pending.join(",")==="b"&&v.writesBeforeResume===0,"only failed sibling pending");
    ok(v.final==="VERIFIED"&&v.calls.a===1&&v.calls.b===2&&v.calls.c===1&&v.writes===1&&v.checks===1&&v.selects===1,"resume only unfinished work");
  }
  let writes=0,saved;
  const engine=host({mcp__GitHub__create_file:async()=>{writes++;return {result:{commit_sha:"x"}}}},{checkpoint:async s=>{saved=JSON.stringify(s)},authorizeWrite:async()=>true});
  const cfg={catalog:[{name:"a",path:"a"},{name:"b",path:"b"}],select:async()=>({actions:[{id:"a",kind:"skill",target:"a"},{id:"b",kind:"skill",target:"b"},{id:"w",kind:"tool",target:"github.create_file",args:{path:"x",content:"x"},depends_on:["a"]}],acceptance:[{id:"x",evidence_from:["w","b"]}]}),readSkill:async()=>"instruction",analyze:async({step})=>step.id==="a"?{output:"valid result",source:"fixture"}:{blocked:"unavailable"}};
  const r=await natural(engine,cfg).run("stop after partial");
  ok(r.status==="BLOCKED"&&writes===0&&JSON.parse(saved).results.a.status==="SUCCESS","partial save never dispatches dependent write in failed run");
  return {blocked,thrown,dependentWriteDuringFailure:writes,assertionGroups:7};
}
module.exports={exercise,scenario};
if(typeof require!=="undefined"&&require.main===module){
  const {test}=require("node:test"),{legionHost}=require("../legion_host.js"),{naturalHost}=require("../natural_host.js");
  test("partial native results survive interrupted sibling and resume",async()=>console.log(JSON.stringify(await exercise(legionHost,naturalHost))));
}
