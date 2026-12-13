// Deterministic test of actual engine dispatch, using a synthetic capacity-limited provider.
async function exercise(baseHost,newHost){
  const assert=(ok,msg)=>{if(!ok)throw Error(msg)};
  const plan={id:"capacity-test",goal:"read four independent files then one dependent file",
    steps:[...Array.from({length:4},(_,i)=>({id:"r"+i,kind:"tool",target:"github.fetch_file",args:{path:"r"+i},depends_on:[]})),
      {id:"final",kind:"tool",target:"github.fetch_file",args:{path:"final"},depends_on:["r0","r1","r2","r3"]}],
    acceptance:[{id:"all",evidence_from:["r0","r1","r2","r3","final"]}]};
  async function run(factory,opts,capacity){
    let active=0,peak=0,calls=0;const completed=new Set(),order=[];
    const tool=async ({path})=>{calls++;active++;peak=Math.max(peak,active);const overload=active>capacity;
      const early=path==="final"&&completed.size!==4;
      await Promise.resolve();active--;
      if(overload||early)return {error:"synthetic capacity/dependency failure"};
      completed.add(path);order.push(path);return {result:{content:path}};};
    const host=factory({mcp__GitHub__fetch_file:tool},opts);
    const r=await host.advance(host.init(plan));
    return {status:r.summary.status,completed:r.summary.completed,peak,calls,order};
  }
  const before=await run(baseHost,{},1),after=await run(newHost,{readBatchSize:1},1);
  assert(before.peak===3&&before.status==="FAILED"&&before.completed<5,"baseline reproduces overload");
  assert(after.peak===1&&after.status==="COMPLETED_UNVERIFIED"&&after.completed===5&&after.calls===5,"serial capacity recovers");
  const two=await run(newHost,{readBatchSize:2},2);
  assert(two.peak===2&&two.completed===5&&two.order.at(-1)==="final","two slots and dependencies");
  const def=await run(newHost,{},3),old=await run(baseHost,{},3),three=await run(newHost,{readBatchSize:3},3);
  assert(JSON.stringify(def)===JSON.stringify(old)&&JSON.stringify(three)===JSON.stringify(old),"default compatibility");
  for(const bad of [0,4,-1,1.5,"1",null,NaN]){
    let rejected=false;try{newHost({},{readBatchSize:bad})}catch{rejected=true}
    assert(rejected,"invalid cap accepted");
  }
  let writes=0;
  const writePlan={id:"w",goal:"must not bypass permission",steps:[{id:"w",kind:"tool",target:"github.create_file",args:{path:"x",content:"x"},depends_on:[]}],acceptance:[{id:"w",evidence_from:["w"]}]};
  const h=newHost({mcp__GitHub__create_file:async()=>{writes++;return {result:{commit_sha:"x"}}}},{readBatchSize:1});
  const r=await h.advance(h.init(writePlan));
  assert(writes===0&&r.summary.status==="BLOCKED","write authorization preserved");
  return {before,after,two,default: def,assertions:12};
}
module.exports={exercise};
if(typeof require!=="undefined"&&require.main===module){
  const {test}=require("node:test"),{legionHost}=require("../legion_host.js");
  // Reconstruct only the previous fixed-limit line, checked against baseline before submission.
  const fs=require("node:fs"),path=require("node:path");
  const current=fs.readFileSync(path.join(__dirname,"../legion_host.js"),"utf8");
  const old=current.replace(/  \/\/ Trusted host chooses a smaller read batch[^\n]*\n  \/\/ This bounds dispatch[^\n]*\n  const MAX_PARALLEL = options\.readBatchSize[^\n]*\n  if \(!Number\.isSafeInteger\(MAX_PARALLEL\)[^\n]*\n    throw Error\("readBatchSize must be an integer from 1 to 3"\);/,"  const MAX_PARALLEL = 3;");
  if(old===current)throw Error("baseline reconstruction failed");
  const m={exports:{}};new Function("module",old)(m);
  test("trusted read batch capacity, compatibility, and write gate",async()=>console.log(JSON.stringify(await exercise(m.exports.legionHost,legionHost))));
}
