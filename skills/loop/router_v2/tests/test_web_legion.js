const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');
const vm = require('node:vm');

function loadWebCore(withTimers = false) {
  const context = vm.createContext(withTimers ? {setTimeout, clearTimeout} : Object.create(null));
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


const fileGrant = {operation:'create', repository_full_name:'owner/repo', branch:'topic',
  path:'docs/a.txt', message:'change file', content:'你好\n'};
const blob = 'b'.repeat(40), commit = 'c'.repeat(40);

function fileFixture(grant, overrides = {}, authorizeWrite = () => true) {
  const core = loadWebCore();
  const writes = [];
  let file = grant.operation === 'create' ? null : {sha:blob,content:'old'};
  const tools = {
    mcp__GitHub__fetch_file: async () => file ? {structuredContent:file} :
      {isError:true,structuredContent:{error_code:'NOT_FOUND',error_data:{status:'404'}}},
    mcp__GitHub__fetch_commit: async () => ({result:{commit:{sha:commit,
      repository_full_name:'owner/repo',files:[{filename:'docs/a.txt'}]}}}),
    ['mcp__GitHub__'+grant.operation+'_file']: async args => {
      writes.push(args);
      file = grant.operation === 'delete' ? null : {sha:'d'.repeat(40),content:args.content};
      return {structuredContent:{commit_sha:commit}};
    },
    ...overrides
  };
  return {writes, runner:core.webLegion(core,{tools,fileGrant:grant,authorizeWrite})};
}

test('web file grants dispatch exact conditional writes and verify at immutable commits', async () => {
  for (const operation of ['create','update','delete']) {
    const grant = {...fileGrant,operation};
    if (operation !== 'create') grant.sha = blob;
    if (operation === 'delete') delete grant.content;
    const {runner,writes} = fileFixture(grant);
    const result = await runner.run('authorized file task');
    assert.equal(result.status,'VERIFIED');
    assert.equal(result.verification.commit,commit);
    const {operation:_,...args} = grant;
    assert.deepEqual(JSON.parse(JSON.stringify(writes)),[args]);
    await assert.rejects(runner.run('repeat'),/consumed/);
    assert.equal(writes.length,1);
  }
});

test('unauthorized, stale and ambiguous writes fail closed', async () => {
  const denied = fileFixture(fileGrant,{},()=>false);
  assert.equal((await denied.runner.run('task')).status,'BLOCKED');
  assert.equal(denied.writes.length,0);
  const stale = fileFixture({...fileGrant,operation:'update',sha:commit});
  assert.equal((await stale.runner.run('task')).status,'CONFLICT');
  assert.equal(stale.writes.length,0);
  let calls = 0;
  const lost = fileFixture(fileGrant,{mcp__GitHub__create_file:async()=>{calls++;throw Error('timeout')}});
  assert.equal((await lost.runner.run('task')).status,'UNKNOWN');
  await assert.rejects(lost.runner.run('repeat'),/consumed/);
  assert.equal(calls,1);
  const mismatch = fileFixture(fileGrant,{mcp__GitHub__fetch_commit:async()=>({commit:{sha:commit,files:[]}})});
  assert.equal((await mismatch.runner.run('task')).status,'NOT_VERIFIED');
});

test('malformed grants and missing authority cannot dispatch', () => {
  for (const extra of [{operation:'push'},{path:'../a'},{branch:''},{operation:'update'},
                       {operation:'delete',sha:blob},{ref:'other'}])
    assert.throws(()=>fileFixture({...fileGrant,...extra}),/Invalid file grant/);
  assert.throws(()=>fileFixture(fileGrant,{},null),/missing authorizer/);
  assert.throws(()=>fileFixture(fileGrant,{mcp__GitHub__fetch_commit:null}),/Missing GitHub/);
});

test('delete requires positive commit evidence and an explicit missing-file response',async()=>{
  const {content,...grant} = {...fileGrant,operation:'delete',sha:blob};
  for (const response of [{sha:blob,content}, {isError:true,structuredContent:{error_code:'FORBIDDEN'}}, {}]) {
    const refs = [];
    const f = fileFixture(grant,{mcp__GitHub__fetch_file:async ({ref})=>{
      refs.push(ref);
      return ref === grant.branch ? {sha:blob,content} : response;
    }});
    assert.equal((await f.runner.run('delete')).status,'NOT_VERIFIED');
    assert.deepEqual(refs,[grant.branch,commit]);
    assert.equal(f.writes.length,1);
  }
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

for (const mode of ['normal', 'permanent', '503', 'reject', 'hang', 'late', 'late-reject']) {
  test('read isolation: ' + mode, async () => {
    const core = loadWebCore(true), calls = [];
    let late, rejectLate, checks = 0;
    const pending = new Promise((resolve, reject) => { late = resolve; rejectLate = reject; });
    const actions = ['a','b','c','d','e','f'].map(id => ({
      id, kind:'tool', target:'test.read', args:{id},
      depends_on: id === 'e' ? ['b'] : id === 'f' ? ['a'] : []
    }));
    const runner = core.webLegion(core, {
      readTimeoutMs:20,
      tools:{mcp__fixture_read:async ({id}) => {
        calls.push(id);
        if (id === 'a') {
          if (['hang','late','late-reject'].includes(mode)) return pending;
          if (mode === 'permanent') throw Error('permanent fixture');
          if (mode === '503' && calls.filter(x => x === 'a').length === 1) {
            const error = Error('fixture 503'); error.status = 503; throw error;
          }
        }
        return {ok:true,id};
      }},
      approvedAdapters:{'test.read':{effect:'read',names:['mcp__fixture_read'],check:x=>x.ok===true}},
      select:async()=>({actions,acceptance:actions.map(x=>({id:x.id,evidence_from:[x.id]}))}),
      verify:async()=>{checks++;return {checks:actions.map(x=>({id:x.id,passed:mode!=='reject',evidence:{fixture:true}}))};}
    });
    let watchdog;
    let out;
    try {
      out = await Promise.race([runner.run(mode),new Promise((_,reject)=>{
        watchdog=setTimeout(()=>reject(Error('outer watchdog')),1000);
      })]);
    } finally { clearTimeout(watchdog); }
    const ok = ['normal','503','reject'].includes(mode);
    assert.equal(out.status,ok?(mode==='reject'?'NOT_VERIFIED':'VERIFIED'):'FAILED');
    for (const id of ['a','b','c','d','e']) assert.ok(calls.includes(id),id+' not executed');
    assert.equal(calls.includes('f'),ok);
    assert.equal(calls.filter(id=>id==='a').length,mode==='503'?2:1);
    assert.equal(checks,ok?1:0);
    if (['hang','late','late-reject'].includes(mode)) {
      assert.equal(out.state.results.a.error,'READ_DEADLINE_EXCEEDED');
      const before=JSON.stringify(out.state);
      if(mode==='late-reject') rejectLate(Error('late provider error')); else if(mode==='late') late({ok:true});
      await Promise.resolve(); await Promise.resolve();
      assert.equal(JSON.stringify(out.state),before);
    }
  });
}
test('deadline option requires valid host timer support',()=>{
  const config={tools:{mcp__fixture_read:async()=>({ok:true})},approvedAdapters:{'test.read':{effect:'read',names:['mcp__fixture_read'],check:x=>x.ok}},select:async()=>({}),verify:async()=>({})};
  for(const value of [0,-1,1.5,600001,'20']) {
    const core=loadWebCore(true);
    assert.throws(()=>core.webLegion(core,{...config,readTimeoutMs:value}),/readTimeoutMs requires/);
  }
  const core=loadWebCore();
  assert.throws(()=>core.webLegion(core,{...config,readTimeoutMs:20}),/readTimeoutMs requires/);
});
test('mixed read/write failure still halts before write',async()=>{
  const core=loadWebCore(true),calls=[];
  const engine=core.legionHost({
    mcp__fixture_read:async()=>{calls.push('read');throw Error('fixture');},
    mcp__GitHub__create_file:async()=>{calls.push('write');return{result:{commit_sha:'fixture'}};}
  },{readTimeoutMs:20,checkpoint:async()=>{},authorizeWrite:async()=>true,
    approvedAdapters:{'test.read':{effect:'read',names:['mcp__fixture_read'],check:x=>x.ok}}});
  const state=engine.init({id:'mixed',goal:'fixture',steps:[
    {id:'a',kind:'tool',target:'test.read',args:{},depends_on:[]},
    {id:'w',kind:'tool',target:'github.create_file',args:{path:'fixture',content:'fixture'},depends_on:[]}
  ],acceptance:[{id:'all',evidence_from:['a','w']}]});
  const out=await engine.advance(state);
  assert.equal(out.state.status,'FAILED');
  assert.equal(calls.join(','),'read');
});
