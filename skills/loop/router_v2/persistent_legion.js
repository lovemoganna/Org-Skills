// Linux single-host durable session adapter. The directory and host bindings are trusted.
const fs = require('node:fs');
const path = require('node:path');
const {spawnSync} = require('node:child_process');
const {createHash, randomUUID} = require('node:crypto');
const C = fs.constants;
const digest = text => createHash('sha256').update(text, 'utf8').digest('hex');

function privateFile(fd) {
  const s = fs.fstatSync(fd);
  if (!s.isFile() || s.nlink !== 1 || s.uid !== process.getuid() || (s.mode & 0o077))
    throw Error('unsafe session file');
}

async function withCheckpoint(directory, task, id, run) {
  if (process.platform !== 'linux') throw Error('persistent adapter requires Linux flock');
  if (typeof task !== 'string' || !task.trim() || typeof id !== 'string' || !id.trim())
    throw Error('task and run id required');
  if (!path.isAbsolute(directory) || fs.realpathSync(directory) !== path.resolve(directory))
    throw Error('session directory must be canonical and pre-provisioned');
  const dir = fs.openSync(directory, C.O_RDONLY | C.O_DIRECTORY | C.O_NOFOLLOW);
  let lock, active = false;
  try {
    const s = fs.fstatSync(dir);
    if (s.uid !== process.getuid() || (s.mode & 0o077)) throw Error('private session directory required');
    const lockPath = path.join(directory, 'owner.lock');
    lock = fs.openSync(lockPath, C.O_RDWR | C.O_CREAT | C.O_NOFOLLOW, 0o600);
    privateFile(lock);
    // flock on the inherited open file description; the Node process retains it.
    const acquired = spawnSync('flock', ['-n', '3'], {stdio:['ignore','ignore','pipe',lock]});
    if (acquired.error || acquired.status !== 0) throw Error('SESSION_LOCK_UNAVAILABLE');
    active = true;
    const target = path.join(directory, 'checkpoint.json');
    const taskHash = digest(task);
    let generation = 0, state;
    let fd;
    try { fd = fs.openSync(target, C.O_RDONLY | C.O_NOFOLLOW); }
    catch (e) { if (e.code !== 'ENOENT') throw e; }
    if (fd !== undefined) {
      try {
        privateFile(fd);
        const envelope = JSON.parse(fs.readFileSync(fd, 'utf8'));
        if (typeof envelope.payload !== 'string' || digest(envelope.payload) !== envelope.sha256)
          throw Error('checkpoint integrity mismatch');
        const record = JSON.parse(envelope.payload);
        if (record.version !== 1 || record.taskHash !== taskHash || record.id !== id ||
            !Number.isSafeInteger(record.generation) || record.generation < 1 ||
            record.state?.plan?.goal !== task || record.state.plan.id !== id)
          throw Error('checkpoint identity mismatch');
        generation = record.generation;
        state = record.state;
      } finally { fs.closeSync(fd); }
    }
    const save = async next => {
      if (!active) throw Error('session owner released');
      if (next?.plan?.goal !== task || next.plan.id !== id) throw Error('checkpoint identity mismatch');
      const payload = JSON.stringify({version:1,taskHash,id,generation:generation+1,state:next});
      const temp = path.join(directory, `.checkpoint-${randomUUID()}.tmp`);
      let tmp;
      try {
        tmp = fs.openSync(temp, C.O_WRONLY | C.O_CREAT | C.O_EXCL | C.O_NOFOLLOW, 0o600);
        fs.writeFileSync(tmp, JSON.stringify({payload,sha256:digest(payload)}), 'utf8');
        fs.fsyncSync(tmp);
        fs.closeSync(tmp); tmp = undefined;
        fs.renameSync(temp, target);
        fs.fsyncSync(dir);
        generation++;
      } finally {
        if (tmp !== undefined) fs.closeSync(tmp);
        try { fs.unlinkSync(temp); } catch (e) { if (e.code !== 'ENOENT') throw e; }
      }
    };
    return await run({state, save});
  } finally {
    active = false;
    if (lock !== undefined) fs.closeSync(lock);
    fs.closeSync(dir);
  }
}

async function runPersistentLegion(config, {directory, task, id = 'legion'}) {
  if (config.checkpoint !== undefined) throw Error('persistent adapter owns checkpoint');
  const {portableLegion} = require('./portable_legion');
  return withCheckpoint(directory, task, id, ({state,save}) =>
    portableLegion({...config,checkpoint:save}).run(task,{id,state}));
}
module.exports = {withCheckpoint, runPersistentLegion};
