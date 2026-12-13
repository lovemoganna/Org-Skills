// Synthetic regression; this does not establish live independent verifier trust.
async function runGovernanceTests(naturalHost,legionHost) {
  const task="Verify the exact source value is 42", id="governance-fixture";
  const contract={task,id,version:"v1",criteria:[{id:"value",statement:"Source contains exactly 42"}]};
  const selection={actions:[{id:"read",kind:"tool",target:"github.fetch_file",
    args:{repository_full_name:"fixture/repo",path:"value"}}],
    acceptance:[{id:"value",evidence_from:["read"]}]};
  const clone=x=>JSON.parse(JSON.stringify(x));
  const equal=(a,b)=>{if(a!==b)throw Error("expected "+b+", got "+a);};
  const rejects=async (f,pattern)=>{try{await f();}catch(e){if(pattern.test(String(e)))return;throw e;}throw Error("expected rejection "+pattern);};
  let reads=0, source="42", saved;
  const engine=()=>legionHost({mcp__GitHub__fetch_file:async()=>{
    reads++;return {result:{content:source}};}},{checkpoint:async s=>{saved=clone(s);}});
  const governance={getContract:async()=>clone(contract),
    checkEvidence:async ({state})=>({passed:state.results.read.raw.result.content==="42",
      evidence:{sourceValue:state.results.read.raw.result.content}})};
  const verify=async()=>({checks:[{id:"value",passed:true,evidence:{claim:"done"}}]});
  const driver=(overrides={})=>naturalHost(engine(),{catalog:[],select:async()=>clone(selection),
    verify,governance,...overrides});
  const run=overrides=>driver(overrides).run(task,{id});
  const results=[];
  const test=async(name,fn)=>{await fn();results.push(name);};
  await test("legacy positive path",async()=>equal((await run({governance:null})).status,"VERIFIED"));
  await test("strict correct receipt",async()=>equal((await run()).status,"VERIFIED"));
  await test("strict blocks irrelevant evidence",async()=>{
    source="unrelated";equal((await run()).status,"NOT_VERIFIED");source="42";});
  await test("selector cannot replace frozen criterion",async()=>{
    const before=reads;await rejects(()=>run({select:async()=>({...clone(selection),
      acceptance:[{id:"trivial",evidence_from:["read"]}]})}),/differs from trusted/);equal(reads,before);});
  await test("selector cannot mutate original contract",async()=>{
    const x=await run({select:async({contract:c})=>{c.criteria[0].statement="anything";return clone(selection);}});
    equal(x.governanceVerification.contract.criteria[0].statement,contract.criteria[0].statement);});
  await test("checker errors fail closed",async()=>equal((await run({governance:{...governance,
    checkEvidence:async()=>{throw Error("unavailable");}}})).status,"NOT_VERIFIED"));
  await test("checker empty evidence fails closed",async()=>equal((await run({governance:{...governance,
    checkEvidence:async()=>({passed:true,evidence:{}})}})).status,"NOT_VERIFIED"));
  await test("duplicate criteria rejected before tools",async()=>{
    const before=reads;await rejects(()=>run({governance:{...governance,getContract:async()=>({...clone(contract),
      criteria:[contract.criteria[0],contract.criteria[0]]})}}),/invalid governance criterion/);equal(reads,before);});
  await test("missing checker rejected",async()=>rejects(async()=>driver({governance:{getContract:governance.getContract}}),/requires trusted/));
  await test("strict resume rejects removed governance",async()=>{
    const x=await run();await rejects(()=>driver({governance:null}).run(task,{state:x.state}),/cannot be removed/);});
  await test("strict resume rejects changed baseline",async()=>{
    const x=await run();await rejects(()=>driver({governance:{...governance,getContract:async()=>({...clone(contract),version:"v2"})}}).run(task,{state:x.state}),/changed or missing/);});
  await test("strict resume rejects substituted acceptance",async()=>{
    const x=await run();const state=clone(x.state);state.plan.acceptance[0].id="trivial";
    await rejects(()=>driver().run(task,{state}),/differs from trusted/);});
  await test("resume rechecks evidence without replay",async()=>{
    const x=await run();const before=reads;equal((await driver().run(task,{state:x.state})).status,"VERIFIED");equal(reads,before);});
  await test("actual persisted checkpoint retains contract",async()=>{
    await run();equal(saved.governance_contract.version,"v1");
    equal((await driver().run(task,{state:saved})).status,"VERIFIED");});
  return results;
}
module.exports={runGovernanceTests};
if (typeof require !== "undefined" && require.main === module) {
  runGovernanceTests(require("../natural_host").naturalHost,require("../legion_host").legionHost)
    .then(r=>{for(const name of r)console.log("PASS "+name);console.log(r.length+" passed");})
    .catch(e=>{console.error(e);process.exitCode=1;});
}
