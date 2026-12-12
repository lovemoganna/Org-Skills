const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');
const vm = require('node:vm');

function loadWebCore() {
  const context = vm.createContext(Object.create(null));
  for (const name of ['legion_host', 'natural_host', 'web_legion']) {
    const file = path.resolve(__dirname, '..', `${name}.js`);
    vm.runInContext(fs.readFileSync(file, 'utf8'), context, { filename: file });
  }
  assert.equal(vm.runInContext('typeof require', context), 'undefined');
  return context;
}

test('executes and verifies a dependent read plan without Node modules', async () => {
  const core = loadWebCore();
  const approvedAdapters = {
    'audit.pr': { effect: 'read', names: ['mcp__audit_pr'], check: x => x?.sha === 'result' },
    'audit.file': { effect: 'read', names: ['mcp__audit_file'], check: x => x?.sha === 'result' }
  };
  const runner = core.webLegion(core, {
    tools: { mcp__audit_pr: async () => ({ sha: 'result' }), mcp__audit_file: async ({ sha }) => ({ sha }) },
    approvedAdapters,
    select: async () => ({
      actions: [
        { id: 'pr', kind: 'tool', target: 'audit.pr', args: {} },
        { id: 'file', kind: 'tool', target: 'audit.file', args: { sha: { $from: 'pr', path: ['raw','sha'] } }, depends_on: ['pr'] }
      ], acceptance: [{ id: 'result', evidence_from: ['file'] }]
    }),
    verify: async ({ state }) => ({ checks: [{ id: 'result', passed: state.results.file.raw.sha === 'result', evidence: { checked: true } }] })
  });
  const outcome = await runner.run('Verify one fixture using its PR receipt');
  assert.equal(outcome.status, 'VERIFIED');
  assert.equal(outcome.state.trace.length, 2);
});

test('rejects write adapters and steps beyond the approved read scope', async () => {
  const core = loadWebCore();
  const config = {
    tools: { mcp__audit_pr: async () => assert.fail('Unexpected dispatch') },
    approvedAdapters: { 'audit.pr': { effect: 'read', names: ['mcp__audit_pr'], check: () => true } },
    select: async () => ({ actions: [{ id: 'write', kind: 'tool', target: 'github.create_file' }] }),
    verify: async () => assert.fail('Unexpected verification')
  };
  assert.throws(() => core.webLegion(core, { ...config,
    approvedAdapters: { 'audit.write': { effect: 'write', names: ['mcp__audit_pr'], check: () => true } }
  }), /only read adapters/);
  await assert.rejects(core.webLegion(core, config).run('Try a write'), /outside the web read scope/);
});


function taskFixture(core, mode='normal') {
  const grant={repository_full_name:'owner/repo',branch:'main',prefix:'requests/',id:'web-test-001',skill:'voiceover-engineering',content:'{"text":"public"}\n',publicApproved:true};
  const sha='a'.repeat(40), path='requests/web-test-001.json';
  let stored=null, writes=0;
  const tools={
    mcp__GitHub__fetch_file:async a=>{if(!stored)throw Error('404 NOT_FOUND');return {result:{content:stored,sha:'blob'}}},
    mcp__GitHub__create_file:async a=>{writes++;if(mode==='before')throw Error('timeout');stored=a.content;if(mode==='after')throw Error('timeout');return {result:{commit_sha:sha}}},
    mcp__GitHub__fetch_commit:async()=>({result:{commit:{sha,message:'web-task: web-test-001',files:[{filename:path}]}}}),
    mcp__GitHub__search_commits:async()=>({result:{commits:mode==='index-lag'?[]:[{sha}]}})
  };
  const make=(g=grant,auth=true,override={})=>core.webTaskLegion({tools,grant:g,select:async()=>({skill:g.skill,id:g.id,content:g.content,...override}),authorize:async()=>auth});
  return {grant,make,writes:()=>writes,sha};
}

test('scoped create, repeat, and conflicting payload never produce second write',async()=>{
  const f=taskFixture(loadWebCore());
  const a=await f.make().run('task');
  assert.equal(a.status,'SUBMITTED');
  assert.equal(a.commit,f.sha);
  const b=await f.make().run('recover without receipt');
  assert.equal(b.commit,a.commit);
  assert.equal((await f.make({...f.grant,content:'different'}).run('conflict')).status,'CONFLICT');
  assert.equal(f.writes(),1);
});
test('uncertain response after successful create is reconciled without replay',async()=>{
  const f=taskFixture(loadWebCore(),'after');
  assert.equal((await f.make().run('task')).status,'SUBMITTED');
  assert.equal(f.writes(),1);
});
test('uncertain response before create remains unknown without replay',async()=>{
  const f=taskFixture(loadWebCore(),'before');
  assert.equal((await f.make().run('task')).status,'UNKNOWN');
  assert.equal(f.writes(),1);
});
test('authorization, public consent and selection mismatch block writes',async()=>{
  const core=loadWebCore(), f=taskFixture(core);
  await assert.rejects(f.make(f.grant,false).run('task'),/not authorized/);
  await assert.rejects(f.make(f.grant,true,{id:'wrong-id'}).run('task'),/outside exact task grant/);
  assert.throws(()=>f.make({...f.grant,publicApproved:false}),/invalid scoped public task grant/);
  assert.equal(f.writes(),0);
});

test('recover exact branch HEAD while commit search index is empty',async()=>{
  const f=taskFixture(loadWebCore(),'index-lag');
  const original=await f.make().run('submit');
  assert.equal(original.status,'SUBMITTED');
  const resumed=await f.make().run('recover',{recoverOnly:true});
  assert.equal(resumed.commit,f.sha);
  assert.equal(resumed.status,'SUBMITTED');
  assert.equal(f.writes(),1);
});
test('recoverOnly never creates an absent task',async()=>{
  const f=taskFixture(loadWebCore());
  const result=await f.make().run('recover missing',{recoverOnly:true});
  assert.equal(result.status,'UNKNOWN');
  assert.equal(f.writes(),0);
});
