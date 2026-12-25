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

  await test("read-only contract rejects even authorized unrelated write",async()=>{
    let writes=0;
    const writeHost=legionHost({mcp__GitHub__create_file:async()=>{writes++;return {commit_sha:"fixture"};}},
      {checkpoint:async()=>{},authorizeWrite:async()=>true});
    const action={id:"read",kind:"tool",target:"github.create_file",
      args:{repository_full_name:"fixture/repo",path:"unexpected",content:"x"}};
    const bound=naturalHost(writeHost,{catalog:[],select:async()=>({actions:[action],acceptance:selection.acceptance}),
      verify,governance});
    await rejects(()=>bound.run(task,{id}),/write effects differ/);equal(writes,0);
  });
  const writeAction={id:"read",kind:"tool",target:"github.create_file",
    args:{repository_full_name:"fixture/repo",path:"approved",content:"42"}};
  const writeContract={...clone(contract),writes:[{id:writeAction.id,target:writeAction.target,args:clone(writeAction.args)}]};
  let writeCount=0, writeCheckpoint;
  const writeDriver=(action=writeAction,scope=writeContract,authorized=true)=>naturalHost(
    legionHost({mcp__GitHub__create_file:async()=>{writeCount++;return {commit_sha:"fixture"};}},
      {checkpoint:async state=>{writeCheckpoint=clone(state);},authorizeWrite:async()=>authorized}),
    {catalog:[],select:async()=>({actions:[clone(action)],acceptance:selection.acceptance}),verify,
      governance:{getContract:async()=>clone(scope),
        checkEvidence:async({state})=>({passed:state.results.read?.status==="SUCCESS",evidence:{fixture:true}})}});
  await test("exact separately scoped static write is permitted",async()=>{
    equal((await writeDriver().run(task,{id})).status,"VERIFIED");equal(writeCount,1);
  });
  await test("write scope never substitutes for host authorization",async()=>{
    const before=writeCount;const x=await writeDriver(writeAction,writeContract,false).run(task,{id});
    equal(x.state.results.read.error,"WRITE_AUTHORIZATION_REQUIRED");equal(writeCount,before);
  });
  await test("changed destination rejected before write",async()=>{
    const before=writeCount;await rejects(()=>writeDriver({...writeAction,args:{...writeAction.args,path:"other"}})
      .run(task,{id}),/write effects differ/);equal(writeCount,before);
  });
  await test("changed payload rejected before write",async()=>{
    const before=writeCount;await rejects(()=>writeDriver({...writeAction,args:{...writeAction.args,content:"other"}})
      .run(task,{id}),/write effects differ/);equal(writeCount,before);
  });
  await test("unresolved references forbidden in approved write scope",async()=>{
    const scope={...writeContract,writes:[{...writeContract.writes[0],args:{...writeAction.args,
      content:{$from:"read",path:["raw"]}}}]};
    await rejects(()=>writeDriver(writeAction,scope).run(task,{id}),/invalid governance write scope/);
  });
  await test("resume cannot substitute previously scoped write",async()=>{
    const x=await writeDriver().run(task,{id});const state=clone(x.state);
    state.plan.steps[0].args.path="other";const before=writeCount;
    await rejects(()=>writeDriver().run(task,{state}),/write effects differ/);equal(writeCount,before);
  });
  await test("approved write cannot be silently dropped",async()=>{
    const before=writeCount;
    const reader=naturalHost(engine(),{catalog:[],select:async()=>clone(selection),verify,
      governance:{...governance,getContract:async()=>clone(writeContract)}});
    // A host without the approved write capability rejects the contract even earlier.
    await rejects(()=>reader.run(task,{id}),/invalid governance write scope|write effects differ/);equal(writeCount,before);
  });
  await test("selector cannot pass substituted statement to verifier",async()=>{
    const x=await run({select:async()=>({...clone(selection),
      acceptance:[{...selection.acceptance[0],statement:"anything",extra:"ignore original criterion"}]}),
      verify:async({acceptance})=>{
        equal(acceptance[0].statement,contract.criteria[0].statement);
        equal(Object.hasOwn(acceptance[0],"extra"),false);
        return verify();
      }});
    equal(x.status,"VERIFIED");
  });
  await test("strict resume rejects changed statement",async()=>{
    const x=await run();const state=clone(x.state);state.plan.acceptance[0].statement="anything";
    await rejects(()=>driver().run(task,{state}),/differs from trusted/);
  });
  return results;
}

 // Work wrapper wiring only: actual Work/Legion/natural JS, simulated shell,
 // session storage, standard adapters and connector. Not a live Work E2E.
async function runWorkGovernanceTests(workLegion, sources) {
  const task="Verify fixture value is 42",id="work-governance-fixture";
  const contract={task,id,version:"v1",criteria:[{id:"value",statement:"Exact value 42"}]};
  const selection={actions:[{id:"read",kind:"tool",target:"github.fetch_file",
    args:{repository_full_name:"fixture/repo",path:"value"}}],
    acceptance:[{id:"value",evidence_from:["read"]}]};
  const run=async (strict, value) => {
    let generation=0;
    const tools={
      mcp__GitHub__fetch_file:async()=>({result:{content:value}}),
      exec_command:async ({cmd})=>{
        const ok=output=>({exit_code:0,output});
        if(cmd.startsWith("cat -- ")) {
          const match=Object.keys(sources).find(n=>cmd.endsWith("/"+n+"'"));
          if(match) return ok(sources[match]);
          if(cmd.endsWith("/standard_tools.js'")) return ok("async function standardLegionTools(){return {adapters:{},toolBindings:{},details:{},writeGrants:{}}}");
        }
        if(cmd==="mktemp") return ok("/tmp/work-governance-fixture");
        if(cmd.startsWith("printf %s ")||cmd.startsWith("rm -f -- ")) return ok("");
        if(cmd.includes("work_session.py")) {
          if(cmd.includes("'catalog'")) return ok("[]");
          if(cmd.includes("'open'")) return ok(JSON.stringify({generation:0,state:null}));
          if(cmd.includes("'save'")) return ok(JSON.stringify(++generation));
        }
        throw Error("unexpected fixture shell request: "+cmd);
      }
    };
    const governance={getContract:async()=>contract,checkEvidence:async({state})=>({
      passed:state.results.read.raw.result.content==="42",
      evidence:{value:state.results.read.raw.result.content}
    })};
    const result=await workLegion(tools,{checkout:"/fixture",session:"/fixture/session",id,
      select:async()=>selection,verify:async()=>({checks:[{id:"value",passed:true,evidence:{claim:"done"}}]}),
      ...(strict?{governance}:{})}).run(task);
    return result.status;
  };
  const observed=[await run(false,"wrong"),await run(true,"wrong"),await run(true,"42")];
  const expected=["VERIFIED","NOT_VERIFIED","VERIFIED"];
  if(JSON.stringify(observed)!==JSON.stringify(expected))
    throw Error("Work governance wiring: expected "+expected+", got "+observed);
  return ["legacy Work unchanged","strict Work rejects irrelevant evidence","strict Work accepts correct evidence"];
}

module.exports={runGovernanceTests,runWorkGovernanceTests};
if (typeof require !== "undefined" && require.main === module) {
  runGovernanceTests(require("../natural_host").naturalHost,require("../legion_host").legionHost)
    .then(async r=>{
      const fs=require("node:fs"),path=require("node:path");
      const sources=Object.fromEntries(["natural_host.js","legion_host.js"].map(n=>[n,fs.readFileSync(path.join(__dirname,"..",n),"utf8")]));
      const work=await runWorkGovernanceTests(require("../work_legion").workLegion,sources);
      const all=[...r,...work];
      for(const name of all)console.log("PASS "+name);console.log(all.length+" passed");
    })
    .catch(e=>{console.error(e);process.exitCode=1;});
}
