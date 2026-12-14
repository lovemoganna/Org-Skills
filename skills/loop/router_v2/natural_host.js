// Host capabilities are injected by trusted Work code, never by the task or Skill.
function naturalHost(legion, bindings) {
  const catalog = new Map();
  for (const item of bindings.catalog) {
    if (!item?.name || !item.path || catalog.has(item.name)) throw Error("invalid Skill catalog");
    catalog.set(item.name, item);
  }
  const clone = value => JSON.parse(JSON.stringify(value));
  // Optional strict governance is configured by the trusted host, not task/Skill text.
  const governance = bindings.governance == null ? null : {
    getContract: bindings.governance.getContract,
    checkEvidence: bindings.governance.checkEvidence
  };
  if (governance && (typeof governance.getContract !== "function" ||
      typeof governance.checkEvidence !== "function"))
    throw Error("strict governance requires trusted contract and evidence callbacks");
  function normalizeContract(value, task, id) {
    if (!value || value.task !== task || value.id !== id ||
        typeof value.version !== "string" || !value.version.trim() ||
        !Array.isArray(value.criteria) || !value.criteria.length)
      throw Error("invalid governance contract");
    const ids = new Set();
    const criteria = value.criteria.map(c => {
      if (!c || typeof c.id !== "string" || !/^[\w-]{1,80}$/.test(c.id) ||
          ids.has(c.id) || typeof c.statement !== "string" || !c.statement.trim())
        throw Error("invalid governance criterion");
      ids.add(c.id);
      return {id:c.id, statement:c.statement};
    });
    // Candidate strict mode is read-only unless the separately owned contract names exact static writes.
    const writes = value.writes ?? [];
    if (!Array.isArray(writes)) throw Error("invalid governance write scope");
    const writeIds = new Set();
    const hasReference = x => x && typeof x === "object" &&
      (Object.hasOwn(x,"$from") || Object.values(x).some(hasReference));
    const approvedWrites = writes.map(w => {
      if (!w || typeof w.id !== "string" || !/^[\w-]{1,80}$/.test(w.id) ||
          writeIds.has(w.id) || typeof w.target !== "string" ||
          registry.get(w.target)?.effect !== "write" || !w.args ||
          typeof w.args !== "object" || Array.isArray(w.args) || hasReference(w.args))
        throw Error("invalid governance write scope");
      writeIds.add(w.id);
      return {id:w.id,target:w.target,args:clone(w.args)};
    });
    return {task,id,version:value.version,criteria,writes:approvedWrites};
  }
  function checkContract(plan, contract) {
    if (plan.goal !== contract.task || plan.id !== contract.id ||
        !Array.isArray(plan.acceptance) || plan.acceptance.length !== contract.criteria.length ||
        new Set(plan.acceptance.map(c => c.id)).size !== contract.criteria.length ||
        !contract.criteria.every(c => plan.acceptance.some(a => a.id === c.id)))
      throw Error("acceptance differs from trusted governance contract");
    // Match the entire effect set before dispatch, not merely the acceptance IDs.
    const effects = new Map(legion.capabilities().map(t => [t.id,t.effect]));
    const actual = plan.steps.filter(step => step.kind === "tool" && effects.get(step.target) === "write");
    if (plan.steps.some(step => step.kind === "tool" && !effects.has(step.target)))
      throw Error("unknown effect in governance plan");
    if (actual.length !== contract.writes.length ||
        !actual.every(step => contract.writes.some(w => w.id === step.id && w.target === step.target &&
          JSON.stringify(w.args) === JSON.stringify(step.args))))
      throw Error("write effects differ from trusted governance contract");
  }
  function checkCheckpoint(state, contract) {
    if (JSON.stringify(state.governance_contract) !== JSON.stringify(contract))
      throw Error("governance contract changed or missing on checkpoint");
    checkContract(state.plan, contract);
  }
  const available = legion.capabilities().filter(tool => tool.available).map(tool => {
    const info = bindings.capabilityInfo?.[tool.id];
    return info === undefined ? tool : {...tool, details:clone(info)};
  });
  const registry = new Map(available.map(tool => [tool.id, tool]));
  function compile(task, selection, id) {
    if (!Array.isArray(selection?.actions) || !selection.actions.length || selection.actions.length > 12)
      throw Error("selection must contain 1..12 actions");
    const actions = selection.actions.map(action => ({
      id: action.id, kind: action.kind, target: action.target,
      args: action.args ?? {}, depends_on: action.depends_on ?? []
    }));
    const ids = new Set(actions.map(action => action.id));
    if (ids.size !== actions.length) throw Error("duplicate action id");
    for (const action of actions) {
      if (action.kind === "skill" && !catalog.has(action.target)) throw Error("unknown Skill: " + action.target);
      if (action.kind === "tool" && !registry.has(action.target)) throw Error("unavailable tool: " + action.target);
      if (!Array.isArray(action.depends_on) || action.depends_on.some(dep => !ids.has(dep))) throw Error("unknown dependency");
      if (action.kind === "tool" && registry.get(action.target).effect === "write" && !legion.hasCheckpoint())
        throw Error("writes require a durable host checkpoint");
    }
    const steps = [];
    const emitted = new Set();
    while (steps.length < actions.length) {
      const next = actions.find(action => !emitted.has(action.id) && action.depends_on.every(dep => emitted.has(dep)));
      if (!next) throw Error("cyclic dependencies");
      steps.push(next);
      emitted.add(next.id);
    }
    const acceptance = selection.acceptance;
    const state = legion.init({id, goal: task, steps, acceptance});
    // All actions must contribute, directly or transitively, to an acceptance check.
    const covered = new Set(acceptance.flatMap(check => check.evidence_from));
    for (const action of [...steps].reverse()) {
      if (covered.has(action.id)) for (const dep of action.depends_on) covered.add(dep);
    }
    if (covered.size !== steps.length) throw Error("unaccounted action");
    const skills = steps.filter(step => step.kind === "skill");
    state.natural_entry = 1;
    state.selected_skills = Object.fromEntries(skills.map(step => [step.target,clone(catalog.get(step.target))]));
    state.route = skills.length === 0 ? "direct" : skills.length === 1 ? "single_skill"
      : skills.every((skill, i) => !i || skill.depends_on.includes(skills[i-1].id)) ? "fixed_chain" : "dynamic_chain";
    return state;
  }
  function accepted(proof, criteria) {
    if (!Array.isArray(proof?.checks) || proof.checks.length !== criteria.length) return false;
    return criteria.every(criterion => proof.checks.some(check =>
      check?.id === criterion.id && check.passed === true && check.evidence &&
      typeof check.evidence === "object" && !Array.isArray(check.evidence) && Object.keys(check.evidence).length > 0));
  }
  function transientRead(state) {
    for (const step of state.plan.steps) {
      const result = state.results[step.id];
      if (registry.get(step.target)?.effect !== "read" || result?.status !== "FAILED" ||
          state.retry_counts?.[step.id]) continue;
      const rawError = result.raw?.error ?? result.raw?.structuredContent?.error;
      const http = result.http_status ?? rawError?.status ?? rawError?.statusCode ?? result.raw?.status;
      if ([408, 429, 500, 502, 503, 504].includes(http) ||
          /\b(ETIMEDOUT|ECONNRESET|EAI_AGAIN)\b/.test(result.error)) {
        // Defer to the provider when it requests a longer backoff.
        const delay = rawError?.retry_after ?? result.raw?.headers?.["retry-after"];
        if (delay != null && (!Number.isFinite(Number(delay)) || Number(delay) < 0 || Number(delay) > 60)) continue;
        return {step, delay:Number(delay ?? 0), reason: `transient read failure: ${http ?? result.error}`};
      }
    }
  }
  async function run(task, options = {}) {
    if (typeof task !== "string" || !task.trim()) throw Error("natural-language task required");
    let state = options.state;
    const id = state?.plan?.id ?? options.id ?? "legion";
    if (state?.governance_contract && !governance)
      throw Error("strict governance cannot be removed on resume");
    const contract = governance
      ? normalizeContract(await governance.getContract({task,id}),task,id)
      : null;
    if (state) {
      if (contract) checkCheckpoint(state,contract);
      if (state.natural_entry !== 1 || state.plan.goal !== task) throw Error("task does not match checkpoint");
      // A resumed run must not lose the durable checkpoint required for pending writes.
      const writes = new Set(legion.capabilities().filter(tool => tool.effect === "write").map(tool => tool.id));
      if (!legion.hasCheckpoint() && state.plan.steps.some(step =>
        step.kind === "tool" && writes.has(step.target) && state.results[step.id]?.status !== "SUCCESS"))
        throw Error("pending writes require a durable host checkpoint on resume");
    } else {
      const selection = await bindings.select({task, skills: [...catalog.values()], tools: available,
        ...(contract ? {contract:clone(contract)} : {})});
      if (selection?.blocked) return {status:"BLOCKED", reason: String(selection.blocked)};
      state = compile(task, selection, id);
      if (contract) {
        checkContract(state.plan,contract);
        state.governance_contract = clone(contract);
      }
      await legion.save(state);
    }
    let execution = await legion.advance(state);
    const reconciled = new Set();
    for (;;) {
      state = execution.state;
      if (state.status === "BLOCKED" && state.write_in_flight && !reconciled.has(state.write_in_flight) && legion.hasWriteVerifier()) {
        reconciled.add(state.write_in_flight);
        execution = await legion.reconcileWrite(state);
        continue;
      }
      if (["BLOCKED","FAILED"].includes(state.status) && !state.write_in_flight) {
        const retry = transientRead(state);
        if (retry) {
          if (retry.delay) await new Promise(resolve => setTimeout(resolve,retry.delay * 1000));
          execution = await legion.retryRead(state,retry.step.id,{},retry.reason);
          continue;
        }
      }
      if (state.status !== "AWAITING_MODEL") break;
      const ready = state.pending_model.slice(0,3);
      const outcomes = await Promise.allSettled(ready.map(async step => {
        const skill = state.selected_skills?.[step.target] ?? catalog.get(step.target);
        if (!skill || !catalog.has(step.target)) throw Error("unavailable Skill in checkpoint");
        const instructions = await bindings.readSkill(skill);
        if (typeof instructions !== "string" || !instructions.trim()) throw Error("missing Skill instructions");
        const inputs = Object.fromEntries(step.depends_on.map(id => [id,clone(state.results[id])]));
        const answer = await bindings.analyze({task,skill,instructions,step:clone(step),inputs});
        if (answer?.blocked) return {blocked:String(answer.blocked)};
        if (typeof answer?.output !== "string" || !answer.output.trim() ||
            typeof answer.source !== "string" || !answer.source.trim() ||
            [instructions.trim(), step.target, task.trim()].includes(answer.output.trim())) throw Error("invalid native Skill result");
        const source = [skill.path,skill.source_sha256].filter(Boolean).join("@") + " | " + answer.source;
        return {id:step.id,output:answer.output,source};
      }));
      const answers = outcomes.filter(item => item.status === "fulfilled" && !item.value.blocked).map(item => item.value);
      const interrupted = outcomes.map((item,i) => item.status === "rejected" ?
        {id:ready[i].id,reason:"native Skill execution failed"} :
        item.value.blocked ? {id:ready[i].id,reason:item.value.blocked} : null).filter(Boolean);
      if (interrupted.length) {
        // Preserve completed siblings without advancing. Retain legacy thrown errors
        // when no sibling result was saved (including Skill integrity errors).
        if (answers.length) execution = await legion.recordSkills(state,answers);
        else {
          const rejected = outcomes.find(item => item.status === "rejected");
          if (rejected) throw rejected.reason;
        }
        return {status:"BLOCKED",reason:interrupted[0].reason,interrupted,route:state.route,state:execution.state,summary:execution.summary};
      }
      if (answers.length === 1) {
        const {id,output,source} = answers[0];
        execution = await legion.finishSkill(state,id,output,source);
      } else {
        execution = await legion.finishSkills(state,answers);
      }
    }
    const result = {state, route:state.route, summary:execution.summary, status:state.status};
    if (state.status !== "COMPLETED_UNVERIFIED") return result;
    if (typeof bindings.verify !== "function") return {...result, status:"NOT_VERIFIED"};
    if (contract) checkCheckpoint(state,contract);
    const verification = await bindings.verify({task,state:clone(state),acceptance:clone(state.plan.acceptance),
      ...(contract ? {contract:clone(contract)} : {})});
    if (!accepted(verification,state.plan.acceptance))
      return {...result,status:"NOT_VERIFIED",verification};
    if (!contract) return {...result,status:"VERIFIED",verification};
    const governanceChecks = [];
    for (const criterion of contract.criteria) {
      let proof;
      try {
        proof = await governance.checkEvidence({task,criterion:clone(criterion),
          check:clone(verification.checks.find(c => c.id === criterion.id)),
          state:clone(state)});
      } catch (_) {
        proof = null;
      }
      const passed = proof?.passed === true && proof.evidence &&
        typeof proof.evidence === "object" && !Array.isArray(proof.evidence) &&
        Object.keys(proof.evidence).length > 0;
      governanceChecks.push({id:criterion.id,passed:!!passed,
        ...(passed ? {evidence:clone(proof.evidence)} : {})});
    }
    return {...result,status:governanceChecks.every(c => c.passed) ? "VERIFIED" : "NOT_VERIFIED",
      verification,governanceVerification:{contract:clone(contract),checks:governanceChecks}};
  }
  return {run};
}
if (typeof module !== "undefined") module.exports = {naturalHost};
