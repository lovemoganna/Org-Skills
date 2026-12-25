// Load these functions from byte-verified files at the same trusted Git revision.
function webLegion({ legionHost, naturalHost }, { tools, approvedAdapters, select, verify, capabilityInfo, readTimeoutMs, fileGrant, authorizeWrite }) {
  // A single conditional operation, never a resumable mixed plan. Keep this
  // inside webLegion so hosts loading only that function get the same checks.
  if (fileGrant !== undefined) {
    const {operation, ...args} = fileGrant;
    const sha = value => typeof value === 'string' && /^[0-9a-f]{40}$/.test(value);
    const text = value => typeof value === 'string' && !!value.trim();
    const fields = ['repository_full_name','path','branch','message'];
    if (operation !== 'create') fields.push('sha');
    if (operation !== 'delete') fields.push('content');
    if (!['create','update','delete'].includes(operation) ||
        Object.keys(args).some(key => !fields.includes(key)) ||
        !text(args.repository_full_name) || !/^[\w.-]+\/[\w.-]+$/.test(args.repository_full_name) ||
        !text(args.branch) || !text(args.message) || !text(args.path) ||
        /[\\\x00-\x1f]/.test(args.path) || args.path.split('/').some(p => !p || p === '.' || p === '..') ||
        (operation !== 'create' && !sha(args.sha)) ||
        (operation !== 'delete' && typeof args.content !== 'string') ||
        typeof authorizeWrite !== 'function') throw Error('Invalid file grant or missing authorizer');
    Object.freeze(args);
    const bind = name => {
      for (const prefix of ['mcp__GitHub__','mcp__codex_apps__github_']) {
        const key = prefix + name;
        if (Object.hasOwn(tools,key) && typeof tools[key] === 'function') return tools[key];
      }
      throw Error('Missing GitHub capability: ' + name);
    };
    const fetchFile = bind('fetch_file'), fetchCommit = bind('fetch_commit');
    const write = bind(operation + '_file');
    const {repository_full_name, path, branch} = args;
    function unwrap(raw, allowMissing = false) {
      const data = raw?.structuredContent ?? raw;
      const result = data?.result ?? data;
      if (allowMissing && data?.error_code === 'NOT_FOUND' && String(data.error_data?.status) === '404') return null;
      if (!result || raw.isError || raw.error || data.error || result.error || result.error_code)
        throw Error('Invalid GitHub receipt');
      return result;
    }
    async function observe(ref) {
      const file = unwrap(await fetchFile({repository_full_name,path,ref,encoding:'utf-8'}),true);
      if (file && (!sha(file.sha) || typeof file.content !== 'string' || file.git_lfs_pointer))
        throw Error('Incomplete file receipt');
      return file;
    }
    let consumed = false;
    return {async run(task) {
      if (consumed) throw Error('File grant already consumed');
      consumed = true;
      const trace = [];
      const outcome = (status, verification = {}) => ({route:'github.'+operation+'_file',
        status, state:{trace}, verification});
      let failure = 'BLOCKED', commit;
      try {
        if (!text(task) || await authorizeWrite(Object.freeze({task,operation,...args})) !== true)
          return outcome('BLOCKED');
        const before = await observe(branch);
        trace.push({event:'PREFLIGHT',blob:before?.sha ?? null});
        if (operation === 'create' ? before !== null : before?.sha !== args.sha)
          return outcome('CONFLICT');
        failure = 'UNKNOWN';
        trace.push({event:'WRITE_DISPATCHED',operation,path,branch});
        const receipt = unwrap(await write({...args}));
        if (!sha(receipt.commit_sha)) return outcome('UNKNOWN');
        commit = receipt.commit_sha;
        failure = 'NOT_VERIFIED';
        trace.push({event:'WRITE_RECEIVED',commit});
        const proof = unwrap(await fetchCommit({repo_full_name:repository_full_name,commit_sha:commit})).commit;
        if (proof?.sha !== commit || proof.files?.length !== 1 || proof.files[0].filename !== path ||
            (proof.repository_full_name && proof.repository_full_name.toLowerCase() !== repository_full_name.toLowerCase()))
          return outcome(failure,{commit});
        const after = await observe(commit);
        const passed = operation === 'delete' ? after === null :
          after?.content === args.content && (!receipt.content_sha || receipt.content_sha === after.sha);
        trace.push({event:'READ_BACK',passed});
        return outcome(passed ? 'VERIFIED' : failure,{commit,path,blob:after?.sha ?? null,passed});
      } catch (error) {
        return outcome(failure,{commit,error:String(error)});
      }
    }};
  }
  if (typeof legionHost !== 'function' || typeof naturalHost !== 'function')
    throw Error('Trusted Legion core is required');
  if (typeof select !== 'function' || typeof verify !== 'function')
    throw Error('The web host must supply selection and independent verification');
  if (!approvedAdapters || !Object.keys(approvedAdapters).length)
    throw Error('The web host must explicitly allow read-only adapters');

  const allowedTools = Object.create(null);
  for (const adapter of Object.values(approvedAdapters)) {
    if (adapter?.effect !== 'read' || !Array.isArray(adapter.names) || !adapter.names.length)
      throw Error('The web entry accepts only read adapters');
    for (const name of adapter.names) {
      if (!Object.hasOwn(tools, name) || typeof tools[name] !== 'function')
        throw Error(`Missing trusted read adapter: ${name}`);
      allowedTools[name] = tools[name];
    }
  }

  const engine = legionHost(Object.freeze(allowedTools), { approvedAdapters, readTimeoutMs });
  const selected = async request => {
    const plan = await select(request);
    if (Array.isArray(plan?.actions) && plan.actions.some(step =>
      step?.kind !== 'tool' || !Object.hasOwn(approvedAdapters, step.target)))
      throw Error('The selected step is outside the web read scope');
    return plan;
  };
  return naturalHost(engine, { catalog: [], select: selected, verify, capabilityInfo });
}


// A separate, narrowly scoped web task entry: one immutable create-only sink.
// No general write adapter, mutable business resource, or fabricated local checkpoint.
function webTaskLegion({tools, grant, select, authorize}) {
  if (typeof select !== "function" || typeof authorize !== "function")
    throw Error("trusted selector and authorizer required");
  if (!grant || grant.publicApproved !== true ||
      !/^[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+$/.test(grant.repository_full_name) ||
      grant.branch !== "main" || !/^[a-z][a-z0-9_-]{0,39}\/$/.test(grant.prefix) ||
      !/^[a-z0-9][a-z0-9-]{7,79}$/.test(grant.id) ||
      typeof grant.skill !== "string" || !grant.skill ||
      typeof grant.content !== "string" || !grant.content || grant.content.length > 40000)
    throw Error("invalid scoped public task grant");
  const g=Object.freeze({...grant});
  const path=g.prefix+g.id+".json", message="web-task: "+g.id;
  const read=tools.mcp__GitHub__fetch_file, create=tools.mcp__GitHub__create_file;
  const commit=tools.mcp__GitHub__fetch_commit, search=tools.mcp__GitHub__search_commits;
  if ([read,create,commit,search].some(x=>typeof x!=="function")) throw Error("missing task connector capability");
  const coords={repository_full_name:g.repository_full_name,path,ref:g.branch};
  const result=x=>x?.result??x?.structuredContent?.result??x?.structuredContent??x;
  const absent=e=>/\b404\b|NOT_FOUND/.test(String(e));
  async function observe(ref=g.branch) {
    try {
      const f=result(await read({...coords,ref}));
      if(typeof f?.content!=="string" || typeof f.sha!=="string") throw Error("invalid read receipt");
      return f;
    } catch(e) {if(absent(e))return null;throw e;}
  }
  async function identify(sha) {
    // The branch head is authoritative before the asynchronous search index catches up.
    // Fall back to history search only if HEAD does not prove this exact creation.
    if(!sha) {
      const head=result(await commit({repo_full_name:g.repository_full_name,commit_sha:g.branch}))?.commit;
      if(/^[a-f0-9]{40}$/.test(head?.sha||"") && head.message===message &&
          head.files?.length===1 && head.files[0]?.filename===path &&
          (await observe(head.sha))?.content===g.content) return head.sha;
    }
    const candidates=sha?[sha]:result(await search({repository_full_name:g.repository_full_name,query:message,topn:20}))?.commits?.map(c=>c.sha)||[];
    const matched=[];
    for(const candidate of [...new Set(candidates)]) {
      if(!/^[a-f0-9]{40}$/.test(candidate||""))continue;
      const c=result(await commit({repo_full_name:g.repository_full_name,commit_sha:candidate}))?.commit;
      if(c?.sha!==candidate || c.message!==message || c.files?.length!==1 || c.files[0]?.filename!==path)continue;
      const f=await observe(candidate);
      if(f?.content===g.content)matched.push(candidate);
    }
    return matched.length===1?matched[0]:null;
  }
  async function run(task,{knownCommit,recoverOnly=false}={}) {
    const route=await select({task,skills:[g.skill],operation:"create-only public task"});
    if(route?.skill!==g.skill || route?.id!==g.id || route?.content!==g.content)
      throw Error("selection outside exact task grant");
    const args={repository_full_name:g.repository_full_name,branch:g.branch,path,content:g.content,message};
    if(await authorize(Object.freeze({...args}))!==true)throw Error("task write not authorized");
    const trace=[];
    let f=await observe(), sha=knownCommit||null;
    if(f && f.content!==g.content)return {status:"CONFLICT",id:g.id,path,trace};
    if(!f) {
      if(knownCommit || recoverOnly)return {status:"UNKNOWN",id:g.id,path,trace,reason:"recovery path absent; no write"};
      try {
        const receipt=result(await create(args));
        sha=receipt?.commit_sha||null;
        trace.push({event:"CREATE_RETURNED",commit:sha});
      }catch(e){trace.push({event:"CREATE_OUTCOME_UNKNOWN",error:String(e)});}
      // Never replay here. Verify the exact sink after success or uncertainty.
      try{f=await observe();}catch(e){return {status:"UNKNOWN",id:g.id,path,trace,reason:String(e)};}
    }else trace.push({event:"REUSED_EXISTING_TASK"});
    if(!f)return {status:"UNKNOWN",id:g.id,path,trace,reason:"task not observed; no blind retry"};
    if(f.content!==g.content)return {status:"CONFLICT",id:g.id,path,trace};
    let resolved=null;
    try{resolved=await identify(sha);}catch(e){trace.push({event:"COMMIT_LOOKUP_FAILED",error:String(e)});}
    return {status:resolved?"SUBMITTED":"RECORDED_COMMIT_UNRESOLVED",skill:g.skill,id:g.id,path,commit:resolved,blob:f.sha,trace};
  }
  return {run};
}

if (typeof module !== 'undefined') module.exports = { webLegion, webTaskLegion };

