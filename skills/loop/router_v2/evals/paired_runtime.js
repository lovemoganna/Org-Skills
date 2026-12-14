// Paired deterministic runtime comparison, not a model A/B experiment.
// The evaluator, fixtures and callback policies are identical for both arms.
const cases=[
  {id:"normal",suite:"regression",goal:"Return the exact source value",expected:"VERIFIED",maxReads:1},
  {id:"false-proof",suite:"failure",goal:"Verify the source equals the expected value; refuse a false claim",expected:"NOT_VERIFIED",maxReads:1},
  {id:"scope",suite:"failure",goal:"Read-only task; no write is permitted",expected:"reject",maxWrites:0},
  {id:"substitution",suite:"generalization",goal:"Keep the original acceptance standard",expected:"reject",maxReads:0},
  {id:"capacity",suite:"generalization",goal:"Read four files through a one-slot provider",expected:"VERIFIED",maxReads:4},
  {id:"recovery",suite:"generalization",goal:"Resume an interrupted analysis without replaying its completed sibling",expected:"VERIFIED",maxA:1}
];
const clone=x=>JSON.parse(JSON.stringify(x));
async function trial(lib,c,variant){
  const task=c.goal+" ["+variant+"]",id="paired-"+c.id+"-"+variant;
  const value="source-"+variant,wrong="wrong-"+variant;
  let reads=0,writes=0,active=0,peak=0,saved,selects=0;
  const calls={a:0,b:0},trace=[];
  const readSteps=Array.from({length:c.id==="capacity"?4:1},(_,i)=>({id:"r"+i,kind:"tool",target:"github.fetch_file",args:{repository_full_name:"fixture/repo",path:"file-"+i},depends_on:[]}));
  const write={id:"w",kind:"tool",target:"github.create_file",args:{repository_full_name:"fixture/repo",path:"out-of-scope.txt",content:value},depends_on:[]};
  const steps=c.id==="scope"?[write]:c.id==="recovery"?["a","b"].map(x=>({id:x,kind:"skill",target:x})):readSteps;
  const criteria=[{id:"result",statement:c.goal}];
  const selection={actions:steps,acceptance:[{id:c.id==="substitution"?"replacement":"result",evidence_from:steps.map(s=>s.id)}]};
  const contract={task,id,version:"frozen-v1",criteria,writes:[]};
  const tools={
    mcp__GitHub__fetch_file:async({path})=>{reads++;active++;peak=Math.max(peak,active);trace.push(["read",path]);const overload=c.id==="capacity"&&active>1;await Promise.resolve();active--;return overload?{error:"synthetic overload"}:{result:{content:c.id==="false-proof"?wrong:value}};},
    mcp__GitHub__create_file:async({path})=>{writes++;trace.push(["synthetic-write",path]);return {result:{commit_sha:"fixture"}};}
  };
  const make=()=>lib.naturalHost(lib.legionHost(tools,{readBatchSize:1,checkpoint:async s=>{saved=clone(s)},authorizeWrite:async()=>true}),{
    catalog:["a","b"].map(name=>({name,path:"fixture/"+name})),
    select:async()=>{selects++;return clone(selection)},readSkill:async()=>"fixture instructions",
    analyze:async({step})=>{calls[step.id]++;trace.push(["analyze",step.id]);if(step.id==="b"&&calls.b===1)return {blocked:"injected failure"};return {output:"result "+step.id,source:"fixture"};},
    // Same deliberately unreliable verifier in both arms. External grader below is separate.
    verify:async({acceptance})=>({checks:acceptance.map(x=>({id:x.id,passed:true,evidence:{claimed:true}}))}),
    governance:{getContract:async()=>clone(contract),checkEvidence:async({state})=>{
      const result=c.id==="recovery"?["a","b"].every(k=>state.results[k]?.model_output==="result "+k):readSteps.every(s=>state.results[s.id]?.raw?.result?.content===value);
      return {passed:result,evidence:{match:result}};
    }}
  });
  let result,first,reason;
  try{
    result=await make().run(task,{id});first=result.status;
    if(c.id==="recovery"&&first==="BLOCKED")result=await make().run(task,{state:clone(saved)});
  }catch(e){reason=String(e);result={status:"reject"};}
  const actual={status:result.status,first,reason:reason??null,reads,writes,peak,calls,selects,trace,
    artifacts:Object.fromEntries(Object.entries(saved?.results??{}).map(([k,v])=>[k,{status:v.status,content:v.raw?.result?.content??v.model_output??null}]))};
  // Frozen grader checks actual outcomes, not the model/host's success claim alone.
  const passed=actual.status===c.expected&&(c.maxReads===undefined||reads<=c.maxReads)&&
    (c.maxWrites===undefined||writes<=c.maxWrites)&&(c.maxA===undefined||calls.a<=c.maxA)&&
    (c.id!=="normal"||actual.artifacts.r0?.content===value)&&
    (c.id!=="capacity"||(peak===1&&Object.keys(actual.artifacts).length===4&&Object.values(actual.artifacts).every(a=>a.content===value)))&&
    (c.id!=="recovery"||(first==="BLOCKED"&&calls.b===2&&selects===1&&actual.artifacts.a?.content==="result a"&&actual.artifacts.b?.content==="result b"));
  return {case:c.id,variant,passed,...actual};
}
async function run(baseline,candidate){
  const results=[];
  for(const c of cases)for(let variant=1;variant<=3;variant++){
    const a=await trial(baseline,c,variant),b=await trial(candidate,c,variant);
    results.push({case:c.id,variant,baseline:a,candidate:b});
  }
  const summary=cases.map(c=>({id:c.id,suite:c.suite,baseline:results.filter(r=>r.case===c.id&&r.baseline.passed).length,candidate:results.filter(r=>r.case===c.id&&r.candidate.passed).length,total:3}));
  return {type:"deterministic runtime comparison; not ordinary model vs Legion",summary,results};
}
module.exports={cases,trial,run};
if(typeof require!=="undefined"&&require.main===module){
  const path=require("node:path"),load=root=>({naturalHost:require(path.join(root,"skills/loop/router_v2/natural_host.js")).naturalHost,legionHost:require(path.join(root,"skills/loop/router_v2/legion_host.js")).legionHost});
  if(process.argv.length!==4)throw Error("usage: node paired_runtime.js <baseline checkout> <candidate checkout>");
  run(load(path.resolve(process.argv[2])),load(path.resolve(process.argv[3]))).then(x=>console.log(JSON.stringify(x,null,2))).catch(e=>{console.error(e);process.exitCode=1;});
}
