// Read-only preflight: compare authoritative branch rules with pinned PR head checks.
// This does not decide GitHub mergeability, approve changes or trigger workflows.
function inspectRequiredChecks(rules, prs) {
  if (!Array.isArray(rules) || !Array.isArray(prs)) throw Error("explicit rule and PR arrays required");
  const required = new Map();
  for (const rule of rules.filter(r=>r?.type==="required_status_checks")) {
    if (!Array.isArray(rule.parameters?.required_status_checks)) throw Error("unreadable required checks");
    for (const c of rule.parameters.required_status_checks) {
      if (typeof c?.context!=="string" || !c.context || !Number.isSafeInteger(c.integration_id) || c.integration_id<=0)
        throw Error("this adapter requires a pinned check provider");
      required.set(c.context+"@"+c.integration_id,{name:c.context,app:c.integration_id});
    }
  }
  const rows=[], groups=new Map(), seen=new Set();
  for (const p of prs) {
    if (!Number.isSafeInteger(p?.number) || p.number<=0 || !/^[a-f0-9]{40}$/.test(p.head||"") || seen.has(p.number))
      throw Error("invalid or duplicate PR identity");
    seen.add(p.number);
    const data=p.checks;
    const row={number:p.number,head:p.head,missing:[],failed:[],pending:[],unknown:[]};
    if (!data || !Number.isSafeInteger(data.total_count) || !Array.isArray(data.check_runs) ||
        data.total_count!==data.check_runs.length || data.check_runs.some(c=>c.head_sha!==p.head)) {
      row.unknown.push("incomplete or wrong-revision check data");
    } else {
      for (const c of required.values()) {
        const matches=data.check_runs.filter(x=>x.name===c.name && x.app?.id===c.app);
        // Duplicates can represent retries; do not guess which is authoritative.
        if (matches.length>1) row.unknown.push(c.name);
        else if (!matches.length) row.missing.push(c.name);
        else if (matches[0].status!=="completed") row.pending.push(c.name);
        else if (["success","neutral","skipped"].includes(matches[0].conclusion)) {}
        else if (["failure","cancelled","timed_out","action_required","startup_failure","stale"].includes(matches[0].conclusion)) row.failed.push(c.name);
        else row.unknown.push(c.name);
      }
    }
    rows.push(row);
    if (row.missing.length) {
      const key=JSON.stringify([...row.missing].sort());
      if (!groups.has(key)) groups.set(key,{missing:[...row.missing].sort(),prs:[]});
      groups.get(key).prs.push(p.number);
    }
  }
  return {scope:"pinned PR heads only; not mergeability",required:[...required.values()],rows,
    missingGroups:[...groups.values()].sort((a,b)=>b.prs.length-a.prs.length),
    next:groups.size?"Check shared workflow/rules drift and current merge-commit checks before individual repairs":
      rows.some(r=>r.unknown.length||r.failed.length||r.pending.length)?"Inspect unresolved evidence or checks":"No required-head-check gap observed"};
}
function selfTest() {
  const h="a".repeat(40), required=[{type:"required_status_checks",parameters:{required_status_checks:[{context:"gate",integration_id:42}]}}];
  const check=(patch={})=>({name:"gate",app:{id:42},head_sha:h,status:"completed",conclusion:"success",...patch});
  const p=(number,arr,total=arr.length)=>({number,head:h,checks:{total_count:total,check_runs:arr}});
  const assert=(ok,msg)=>{if(!ok)throw Error(msg)};
  const r=inspectRequiredChecks(required,[p(1,[check()]),p(2,[]),p(3,[check({app:{id:1}})]),
    p(4,[check({conclusion:"failure"})]),p(5,[check({status:"in_progress",conclusion:null})]),
    p(6,[],1),p(7,[check({head_sha:"b".repeat(40)})]),p(8,[check(),check()]),p(9,[check({conclusion:"skipped"})])]);
  assert(!r.rows[0].missing.length&&!r.rows[0].unknown.length,"healthy");
  assert(r.missingGroups.length===1&&r.missingGroups[0].prs.join(",")==="2,3","group common missing and wrong provider");
  assert(r.rows[3].failed[0]==="gate","failure is not missing");
  assert(r.rows[4].pending[0]==="gate","pending is not failure");
  assert(r.rows[5].unknown.length&&r.rows[6].unknown.length&&r.rows[7].unknown.length,"partial wrong revision and duplicates unknown");
  assert(!r.rows[8].failed.length&&!r.rows[8].unknown.length,"GitHub accepted skipped");
  assert(inspectRequiredChecks([], [p(1,[])]).missingGroups.length===0,"no required check no alert");
  let bad=false;try{inspectRequiredChecks(required,[p(1,[]),p(1,[])])}catch{bad=true}assert(bad,"duplicate PR rejected");
  return "PASS: 8 assertions, 9 distinct PR fixtures";
}
module.exports={inspectRequiredChecks,selfTest};
if(typeof require!=="undefined" && require.main===module){
  if(process.argv[2]==="--self-test") console.log(selfTest());
  else {const data=JSON.parse(require("node:fs").readFileSync(0,"utf8"));console.log(JSON.stringify(inspectRequiredChecks(data.rules,data.prs),null,2));}
}
