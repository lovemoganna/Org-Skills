const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const {spawn, spawnSync} = require('node:child_process');
const {once} = require('node:events');
const {test} = require('node:test');
const assert = require('node:assert/strict');
const {withCheckpoint,runPersistentLegion} = require('../persistent_legion');
const task = 'Read isolated source and create one sink record';
const id = 'recovery-fixture';
const statePath = dir => path.join(dir,'checkpoint.json');
const getRecord = dir => JSON.parse(JSON.parse(fs.readFileSync(statePath(dir),'utf8')).payload);
const audit = (dir, name) => fs.readFileSync(path.join(dir,name),'utf8').trim().split('\n');
const persist = (file, text, flag) => {
  const fd = fs.openSync(file, flag, 0o600);
  try {fs.writeFileSync(fd,text);fs.fsyncSync(fd);} finally {fs.closeSync(fd);}
  const dir = fs.openSync(path.dirname(file),'r');
  try {fs.fsyncSync(dir);} finally {fs.closeSync(dir);}
};
async function worker(mode, dir) {
  const sink = path.join(dir,'sink.txt');
  if (mode === 'hold' || mode === 'atomic-crash') {
    return withCheckpoint(dir,task,id,async ({save}) => {
      if (mode === 'hold') {
        await save({plan:{goal:task,id},marker:'old'});
        console.log('OWNER_READY');
        await new Promise(() => setInterval(() => {}, 1000));
      } else {
        const original = fs.renameSync;
        fs.renameSync = (src,dst) => {
          if (dst === statePath(dir)) process.kill(process.pid,'SIGKILL');
          return original(src,dst);
        };
        await save({plan:{goal:task,id},marker:'new'});
      }
    });
  }
  if (mode === 'inspect') return withCheckpoint(dir,task,id,async ({state}) => {
    assert.equal(state.marker,'old'); console.log('OLD_INTACT');
  });
  const runnerConfig = {
    tools:{
      mcp__Fixture__read:async () => {
        persist(path.join(dir,'reads.log'),'read\n','a');
        return {value:fs.readFileSync(path.join(dir,'source.txt'),'utf8')};
      },
      mcp__Fixture__write:async args => {
        persist(path.join(dir,'writes.log'),'write\n','a');
        persist(sink,args.content,'wx');
        if (mode === 'after-write') process.kill(process.pid,'SIGKILL');
        return {ok:true};
      }
    },
    approvedAdapters:{
      'fixture.read':{names:['mcp__Fixture__read'],effect:'read',check:d=>typeof d.value==='string'},
      'fixture.write':{names:['mcp__Fixture__write'],effect:'write',sinkAtomic:true,check:d=>d.ok===true}
    },
    select:async () => ({actions:[
      {kind:'tool',id:'read',target:'fixture.read'},
      {kind:'tool',id:'write',target:'fixture.write',args:{content:{$from:'read',path:['raw','value']}},depends_on:['read']}
    ],acceptance:[{id:'sink',evidence_from:['write']}]}),
    authorizeWrite:async () => {
      if (mode === 'before-write') process.kill(process.pid,'SIGKILL');
      return true;
    },
    verifyWrite:async request => {
      const value=fs.readFileSync(sink,'utf8');
      return {confirmed:value===request.args.content,receipt:{ok:true},evidence:{value}};
    },
    verify:async () => ({checks:[{id:'sink',passed:fs.readFileSync(sink,'utf8')==='original-data',
      evidence:{sink:fs.readFileSync(sink,'utf8')}}]})
  };
  const result = await runPersistentLegion(runnerConfig,{directory:dir,task,id});
  assert.equal(result.status,'VERIFIED');
  console.log(result.status);
}
if (process.argv[2] === 'worker') {
  worker(process.argv[3],process.argv[4]).catch(err => {console.error(err.message);process.exitCode=1;});
} else {
  const linux = {skip:process.platform!=='linux'};
  const run = (mode,dir) => spawnSync(process.execPath,[__filename,'worker',mode,dir],
    {encoding:'utf8',timeout:10000});
  const fixture = t => {
    const dir=fs.mkdtempSync(path.join(os.tmpdir(),'legion-persist-'));
    fs.chmodSync(dir,0o700);
    t.after(()=>fs.rmSync(dir,{recursive:true,force:true}));
    return dir;
  };
  test('real processes: exclusive lock, SIGKILL release and interrupted atomic rename',linux,async t=>{
    const dir=fixture(t);
    const owner=spawn(process.execPath,[__filename,'worker','hold',dir],{stdio:['ignore','pipe','pipe']});
    const exited=once(owner,'exit');
    try {
      const ready=await Promise.race([once(owner.stdout,'data'),exited.then(()=>{throw Error('owner exited early');})]);
      assert.match(String(ready[0]),/OWNER_READY/);
      const contender=run('inspect',dir);
      assert.equal(contender.status,1);
      assert.match(contender.stderr,/SESSION_LOCK_UNAVAILABLE/);
    } finally {
      owner.kill('SIGKILL');
      await exited;
    }
    const old=fs.readFileSync(statePath(dir),'utf8');
    const crash=run('atomic-crash',dir);
    assert.equal(crash.signal,'SIGKILL');
    assert.equal(fs.readFileSync(statePath(dir),'utf8'),old);
    const check=run('inspect',dir);
    assert.equal(check.status,0,check.stderr);
    assert.match(check.stdout,/OLD_INTACT/);
  });
  test('real processes: completed read survives, committed write reconciles without replay',linux,t=>{
    const dir=fixture(t);
    persist(path.join(dir,'source.txt'),'original-data','wx');
    assert.equal(run('before-write',dir).signal,'SIGKILL');
    let state=getRecord(dir).state;
    assert.equal(state.results.read.status,'SUCCESS');
    assert.equal(state.results.read.raw.value,'original-data');
    assert.equal(fs.existsSync(path.join(dir,'sink.txt')),false);
    assert.deepEqual(audit(dir,'reads.log'),['read']);
    assert.equal(run('after-write',dir).signal,'SIGKILL');
    state=getRecord(dir).state;
    assert.equal(state.write_in_flight,'write');
    assert.equal(fs.readFileSync(path.join(dir,'sink.txt'),'utf8'),'original-data');
    assert.deepEqual(audit(dir,'writes.log'),['write']);
    const final=run('resume',dir);
    assert.equal(final.status,0,final.stderr);
    assert.match(final.stdout,/VERIFIED/);
    state=getRecord(dir).state;
    assert.equal(state.results.write.status,'SUCCESS');
    assert.ok(state.results.write.reconciliation);
    assert.equal(state.write_in_flight,undefined);
    assert.deepEqual(audit(dir,'reads.log'),['read']);
    assert.deepEqual(audit(dir,'writes.log'),['write']);
    const repeat=run('resume',dir);
    assert.equal(repeat.status,0,repeat.stderr);
    assert.deepEqual(audit(dir,'writes.log'),['write']);
    assert.deepEqual(audit(dir,'reads.log'),['read']);
  });
  test('corrupt checkpoint and wrong task fail closed; released save callback cannot write',linux,async t=>{
    const dir=fixture(t);
    let stale;
    await withCheckpoint(dir,task,id,async ({save})=>{
      stale=save; await save({plan:{goal:task,id},marker:'old'});
    });
    await assert.rejects(stale({plan:{goal:task,id}}),/owner released/);
    await assert.rejects(withCheckpoint(dir,'wrong',id,async()=>{}),/identity mismatch/);
    const envelope=JSON.parse(fs.readFileSync(statePath(dir),'utf8'));
    envelope.payload=envelope.payload.replace('old','bad');
    fs.writeFileSync(statePath(dir),JSON.stringify(envelope));
    await assert.rejects(withCheckpoint(dir,task,id,async()=>{}),/integrity mismatch/);
  });
}
