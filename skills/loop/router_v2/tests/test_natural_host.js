const {test} = require("node:test");
const assert = require("node:assert/strict");
const {legionHost} = require("../legion_host");
const {naturalHost} = require("../natural_host");

const item = {name:"diagnose",path:"skills/diagnose/SKILL.md",source_sha256:"sha-at-selection"};
const check = {id:"answer",evidence_from:["analysis"]};
function runtime(overrides) {
  const bindings = {
    catalog:[item],
    select:async () => ({actions:[{id:"analysis",kind:"skill",target:item.name}],acceptance:[check]}),
    readSkill:async () => "Inspect evidence.",
    analyze:async () => ({source:"native test role",output:"Observed three matching rows."}),
    ...overrides
  };
  return naturalHost(legionHost({}, {checkpoint:async () => {}}),bindings);
}
test("Skill execution requires native output and independent acceptance", async () => {
  const unverified = await runtime({}).run("inspect rows");
  assert.equal(unverified.status,"NOT_VERIFIED");
  assert.equal(unverified.state.results.analysis.model_output,"Observed three matching rows.");
  assert.match(unverified.state.results.analysis.source,/sha-at-selection/);
  for (const response of [item.name,"inspect rows","Inspect evidence."]) {
    await assert.rejects(runtime({analyze:async () => ({source:"model",output:response})}).run("inspect rows"),/invalid native/);
  }
  const failedProof = await runtime({verify:async () => ({checks:[{id:"wrong",passed:true,evidence:{count:3}}]})}).run("inspect rows");
  assert.equal(failedProof.status,"NOT_VERIFIED");
});
test("an interrupted model request retains the selected Skill revision and cannot resume another task", async () => {
  let saved;
  const delegate = legionHost({},{checkpoint:async state => {saved = state;}});
  const select = async () => ({actions:[{kind:"skill",id:"analysis",target:item.name}],acceptance:[check]});
  const driver = naturalHost(delegate,{catalog:[item],select,readSkill:async () => {throw Error("interrupted");}});
  await assert.rejects(driver.run("inspect rows"),/interrupted/);
  let actual;
  const changed = runtime({catalog:[{...item,source_sha256:"later"}],
    readSkill:async pin => {actual = pin.source_sha256; throw Error("different checkout");}});
  await assert.rejects(changed.run("other task",{state:saved}),/does not match/);
  await assert.rejects(changed.run("inspect rows",{state:saved}),/different checkout/);
  assert.equal(actual,item.source_sha256);
});
test("unknown capabilities, uncovered actions, and cyclic dependencies stop before dispatch", async () => {
  const action = {id:"analysis",kind:"skill",target:item.name};
  for (const [actions,reason] of [
    [[{...action,target:"invented"}],/unknown Skill/],
    [[{...action,kind:"tool",target:"delete.everything"}],/unavailable tool/],
    [[action,{...action,id:"orphan"}],/unaccounted/],
    [[{...action,depends_on:["analysis"]}],/cyclic/]
  ]) {
    await assert.rejects(runtime({select:async () => ({actions,acceptance:[check]})}).run("inspect rows"),reason);
  }
});
test("predecessor data is materialized before dispatch; transient read retries use the same resource", async () => {
  let firstCalls = 0;
  const observed = [];
  const host = legionHost({
    mcp__GitHub__get_repo:async () => {
      if (++firstCalls === 1) throw Object.assign(Error("temporarily unavailable"),{status:503});
      return {result:{full_name:"example/from-receipt"}};
    },
    mcp__GitHub__fetch_file:async args => {observed.push(args); return {result:{content:"three"}};}
  });
  const output = await naturalHost(host,{
    catalog:[],capabilityInfo:{"github.get_repo":{args:["repo_full_name"]}},
    select:async input => {
      assert.deepEqual(input.tools.find(t=>t.id==="github.get_repo").details.args,["repo_full_name"]);
      return {actions:[
        {id:"file",kind:"tool",target:"github.fetch_file",depends_on:["source"],
          args:{repository_full_name:{$from:"source",path:["raw","result","full_name"]},path:"count"}},
        {id:"source",kind:"tool",target:"github.get_repo",args:{repo_full_name:"example/from-receipt"}}
      ],acceptance:[{id:"read",evidence_from:["file"]}]};
    }
  }).run("read the count file");
  assert.equal(firstCalls,2);
  assert.deepEqual(observed,[{repository_full_name:"example/from-receipt",path:"count"}]);
  assert.equal(output.state.retry_history.source.http_status,503);
  assert.equal(output.state.results.file.raw.result.content,"three");
});
test("re-verifies the sink on completion and restart without repeating the tool", async () => {
  let reads=0, value="original";
  const host = legionHost({mcp__GitHub__get_repo:async () => {reads++;return {result:{full_name:"demo/repo"}};}});
  const runner = naturalHost(host,{
    catalog:[],select:async () => ({actions:[{kind:"tool",id:"repo",target:"github.get_repo"}],
      acceptance:[{id:"proof",evidence_from:["repo"]}]}),
    verify:async () => ({checks:[{id:"proof",passed:value==="original",evidence:{value}}]})
  });
  const first = await runner.run("read repository");
  value = "changed";
  assert.equal(first.status,"VERIFIED");
  assert.equal((await runner.run("read repository",{state:first.state})).status,"NOT_VERIFIED");
  assert.equal(reads,1);
});

test("explicit reference receipts preserve the selected rule across model interruption", async () => {
  const {readFileSync} = require("node:fs");
  const {join} = require("node:path");
  const {createHash} = require("node:crypto");
  const original = readFileSync(join(__dirname,"../../stages/s3-orchestrate.md"),"utf8");
  const instructions = readFileSync(join(__dirname,"../../SKILL.md"),"utf8");
  const marker = "以下满足 ≥2 项才为";
  assert.ok(original.includes(marker));
  const pin = {name:"loop",path:"skills/loop/SKILL.md",
    source_sha256:createHash("sha256").update(instructions).digest("hex")};
  // Simulated immutable provider revision and mutable working copy, not a live GitHub write.
  const ref = "fixture-frozen-revision";
  const path = "skills/loop/stages/s3-orchestrate.md";
  const sourceBlob = createHash("sha256").update(original).digest("hex");
  const args = {repository_full_name:"example/skills",path,ref};
  for (const c of [
    {signals:1,changed:1,interrupt:true,expected:"direct"},
    {signals:1,changed:2,interrupt:false,expected:"direct"},
    {signals:2,changed:3,interrupt:true,expected:"chain"}
  ]) {
    for (const explicit of [false,true]) {
      let saved, reads=0, live=original;
      const task = "route " + c.signals + " signals";
      const decide = text => {
        const match = text.match(/以下满足 ≥(\d) 项才为/);
        assert.ok(match);
        return c.signals >= Number(match[1]) ? "chain" : "direct";
      };
      const build = interrupt => naturalHost(legionHost({
        mcp__GitHub__fetch_file:async request => {
          reads++;
          assert.deepEqual(request,args);
          return {result:{content:original,sha:sourceBlob}};
        }
      },{checkpoint:async state => {saved=state;}}),{
        catalog:[pin],
        select:async () => ({actions:[
          ...(explicit?[{id:"reference",kind:"tool",target:"github.fetch_file",args}]:[]),
          {id:"analysis",kind:"skill",target:"loop",depends_on:explicit?["reference"]:[]}
        ],acceptance:[{id:"decision",evidence_from:["analysis"]}]}),
        readSkill:async () => instructions,
        analyze:async ({inputs}) => {
          if (interrupt) throw Error("injected interruption");
          const text = explicit?inputs.reference.raw.result.content:live;
          return {output:decide(text),source:"deterministic fixture worker"};
        },
        verify:async ({state}) => ({checks:[{id:"decision",
          passed:state.results.analysis.model_output===c.expected,
          evidence:{expected:c.expected,sourceBlob}}]})
      });
      let result;
      if (c.interrupt) {
        await assert.rejects(build(true).run(task),/injected interruption/);
        assert.equal(saved.status,"AWAITING_MODEL");
        live=original.replace(marker,"以下满足 ≥"+c.changed+" 项才为");
        assert.notEqual(live,original);
        result=await build(false).run(task,{state:JSON.parse(JSON.stringify(saved))});
      } else {
        result=await build(false).run(task);
      }
      assert.equal(result.status,explicit||!c.interrupt?"VERIFIED":"NOT_VERIFIED");
      assert.equal(reads,explicit?1:0);
      if (explicit) {
        assert.equal(result.state.results.analysis.model_output,c.expected);
        assert.equal(result.state.results.reference.raw.result.sha,sourceBlob);
      }
    }
  }
});
