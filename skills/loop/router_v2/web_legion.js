// Load these functions from byte-verified files at the same trusted Git revision.
function webLegion({ legionHost, naturalHost }, { tools, approvedAdapters, select, verify, capabilityInfo, readTimeoutMs }) {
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

