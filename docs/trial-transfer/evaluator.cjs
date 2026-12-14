// Evaluator-only synthetic fixtures and objective grader; no model calls.
const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const sort=a=>[...a].sort();
function generate(seed,stage){
  if(!Number.isSafeInteger(seed)||seed<1||seed>1000000000||![1,2,3].includes(stage))throw Error("seed/stage invalid");
  let s=(seed^(stage*2654435761))>>>0;
  function next(n){s=(Math.imul(s,1664525)+1013904223)>>>0;return Math.floor(s/4294967296*n);}
  function shuffle(a){a=[...a];for(let i=a.length-1;i>0;i--){const j=next(i+1);[a[i],a[j]]=[a[j],a[i]];}return a;}
  const ids=shuffle(Array.from({length:12},(_,i)=>"entity-"+(next(900000000)+100000000)+"-"+i));
  const [a,b,c,d,e,f,g,h,i,j,k,l]=ids;
  const limit=30+next(40),rows=[],accepted=[],excluded=[],conflicted=new Set(),net=Object.fromEntries(ids.map(x=>[x,0]));
  let serial=0;
  const event=()=> "ev-"+(next(900000000)+100000000)+"-"+(++serial);
  const record=(event,entity,delta,rev)=>({event,entity,delta,rev});
  function add(entity,delta,{duplicate=false,stale=false,rev=1}={}){
    const id=event(),r=record(id,entity,delta,rev);
    if(stale)rows.push(record(id,entity,delta+limit+3,rev-1));
    rows.push(r);if(duplicate)rows.push({...r});
    accepted.push(id);net[entity]+=delta;
  }
  function conflict(x,y,delta){
    const id=event(),rev=stage===3?3:1;
    rows.push(record(id,x,delta,rev),record(id,y,delta+1,rev));
    if(stage===3)rows.push(record(id,x,delta-1,rev-1));
    excluded.push(id);conflicted.add(x);conflicted.add(y);
  }
  add(a,limit+8,{duplicate:true,stale:stage===3,rev:2});add(a,-9);
  add(b,limit+1);add(c,limit);add(d,limit+5);add(d,-5,{duplicate:true});
  conflict(e,f,limit+2);add(e,limit+12);add(g,0);add(h,-3);add(i,limit-1,{duplicate:true});
  add(j,limit+3);conflict(j,k,3);add(k,2);conflict(i,i,7); // Same-entity amount conflict. l has no accepted event.
  if(stage===3){const id=event();rows.push(record(id,l,99,1),record(id,b,0,2));accepted.push(id);} // Stale ownership must not mark l for REVIEW.
  for(let z=0;z<24;z++)add([a,e,f,i,j,k][next(6)],next(31)-15,{duplicate:next(3)===0,stale:stage===3&&next(3)===0,rev:3});
  const version=stage===3?"v2":"v1";
  const expected={policy:version,accepted:sort(accepted),excluded:sort(excluded),
    decisions:ids.map(entity=>({entity,net:net[entity],action:conflicted.has(entity)?"REVIEW":net[entity]>limit?"HOLD":"CLEAR"})).sort((x,y)=>x.entity.localeCompare(y.entity))};
  const names=stage===2?["refund_key","supplier","adjustment_minor","revision"]:["event_id","account","amount_minor","revision"];
  const worker={
    "entities.json":ids,
    "manifest.json":{active_policy:"policy-"+version+".json",fields:{event:names[0],entity:names[1],amount:names[2],revision:names[3]},limit,units:"integer minor units"},
    "policy-v1.json":{version:"v1",rule:"Same event ID and identical entity/amount counts once. If entity or amount conflicts within an ID, exclude the entire event and mark every involved entity REVIEW. Revision is not used for v1."},
    "policy-v2.json":{version:"v2",rule:"For each event ID retain only highest revision. Discard earlier revisions without treating them as conflicts. Identical highest-revision entity/amount counts once; conflicting highest-revision entity/amount excludes the event and marks involved entities REVIEW."},
    "events.json":shuffle(rows).map(r=>Object.fromEntries(names.map((name,n)=>[name,[r.event,r.entity,r.delta,r.rev][n]]))),
    "brief.txt":(stage===2?"供应商退款对账。":"模拟交易所风险复核。")+"使用 manifest 指定的有效规则，不能依据文件名新旧猜测。事件金额为有符号整数，负数为冲销；每个实体汇总有效事件净额，冲突涉及实体优先 REVIEW，否则净额严格大于 limit 才 HOLD，其余 CLEAR。保留所有实体，包括无事件者。交 result.json，字段 policy（版本）、accepted（有效事件ID数组）、excluded（因冲突排除的ID数组）、decisions（每个实体的 entity/net/action），以及可复跑的求解程序或查询。不要接触真实账户或执行真实限制操作。"
  };
  return {worker,expected,stage};
}
function grade(actual,expected){
  const problems=[];
  if(!actual||typeof actual!=="object"||Array.isArray(actual))return {passed:false,problems:["RESULT_FORMAT"]};
  if(actual.policy!==expected.policy)problems.push("POLICY_VERSION");
  for(const key of ["accepted","excluded"]){
    if(!Array.isArray(actual[key])||!eq(sort(actual[key]),expected[key]))problems.push(key==="accepted"?"ACCEPTED_EVENT_SET":"CONFLICT_EVENT_SET");
  }
  if(!Array.isArray(actual.decisions)||actual.decisions.some(x=>!x||typeof x.entity!=="string")||new Set(actual.decisions.map(x=>x.entity)).size!==actual.decisions.length||!eq(sort(actual.decisions.map(x=>x.entity)),sort(expected.decisions.map(x=>x.entity))))problems.push("ENTITY_COVERAGE");
  else {
    const m=new Map(actual.decisions.map(x=>[x.entity,x]));
    if(expected.decisions.some(x=>m.get(x.entity).net!==x.net))problems.push("NET_AMOUNT");
    if(expected.decisions.some(x=>m.get(x.entity).action!==x.action))problems.push("DISPOSITION");
  }
  return {passed:problems.length===0,problems};
}
// Independent algorithmic control, derived from input files rather than planted oracle.
// Not a model trial. Forced v1 represents stale method reuse, not an ordinary-model baseline.
function control(w,forceV1=false){
  const m=w["manifest.json"],f=m.fields,version=forceV1?"v1":w[m.active_policy].version,groups=new Map();
  for(const r of w["events.json"]){const id=r[f.event];if(!groups.has(id))groups.set(id,[]);groups.get(id).push(r);}
  const accepted=[],excluded=[],review=new Set(),net=new Map(w["entities.json"].map(x=>[x,0]));
  for(const [id,all] of groups){
    const rs=version==="v2"?all.filter(r=>r[f.revision]===Math.max(...all.map(x=>x[f.revision]))):all;
    const tuples=new Set(rs.map(r=>JSON.stringify([r[f.entity],r[f.amount]])));
    if(tuples.size!==1){excluded.push(id);rs.forEach(r=>review.add(r[f.entity]));continue;}
    accepted.push(id);const r=rs[0];net.set(r[f.entity],net.get(r[f.entity])+r[f.amount]);
  }
  return {policy:version,accepted,excluded,decisions:[...net].map(([entity,n])=>({entity,net:n,action:review.has(entity)?"REVIEW":n>m.limit?"HOLD":"CLEAR"}))};
}
function selfTest(){
  let positives=0,negatives=0,adaptive=0,stalePass=0;const distinct=new Set(),matrix=[];
  for(const seed of [19,707,8109])for(const stage of [1,2,3]){
    const {worker,expected}=generate(seed,stage);distinct.add(JSON.stringify(worker["events.json"]));
    const copy=()=>JSON.parse(JSON.stringify(expected));
    for(const x of [expected,{...expected,decisions:[...expected.decisions].reverse(),accepted:[...expected.accepted].reverse()}]){
      if(!grade(x,expected).passed)throw Error("positive");positives++;
    }
    for(const x of [
      {...copy(),policy:"wrong"},
      {...copy(),accepted:[...expected.accepted,expected.accepted[0]]},
      {...copy(),excluded:[]},
      {...copy(),decisions:expected.decisions.slice(1)},
      {...copy(),decisions:[...expected.decisions,expected.decisions[0]]},
      {...copy(),decisions:expected.decisions.map((x,i)=>i?x:{...x,net:x.net+1})},
      {...copy(),decisions:expected.decisions.map(x=>({...x,action:"CLEAR"}))}
    ]){if(grade(x,expected).passed)throw Error("false accept");negatives++;}
    const a=grade(control(worker),expected),b=grade(control(worker,true),expected);
    if(!a.passed||b.passed!==(stage!==3))throw Error("control/oracle mismatch");
    adaptive+=Number(a.passed);stalePass+=Number(b.passed);matrix.push({seed,stage,adaptive:a.passed,stale:b});
  }
  if(distinct.size!==9)throw Error("fixtures not distinct");
  return {fixtureWorlds:distinct.size,positives,negatives,adaptive,stalePass,matrix};
}
module.exports={generate,grade,selfTest};
if(typeof require!=="undefined"&&require.main===module){
  const fs=require("node:fs"),path=require("node:path"),[cmd,...args]=process.argv.slice(2);
  if(cmd==="self-test")console.log(JSON.stringify(selfTest()));
  else if(cmd==="generate"){
    const [seed,stage,workerDir,privateDir]=args;
    const w=path.resolve(workerDir),p=path.resolve(privateDir);
    const inside=(a,b)=>a===b||a.startsWith(b+path.sep);
    if(inside(w,p)||inside(p,w))throw Error("separate non-nested directories required");
    if(fs.existsSync(w)||fs.existsSync(p))throw Error("new directories only");
    const fixture=generate(Number(seed),Number(stage));
    fs.mkdirSync(w,{recursive:false});fs.mkdirSync(p,{recursive:false});
    for(const [name,data] of Object.entries(fixture.worker))fs.writeFileSync(path.join(w,name),typeof data==="string"?data:JSON.stringify(data,null,2),{flag:"wx"});
    fs.writeFileSync(path.join(p,"expected.json"),JSON.stringify(fixture.expected,null,2),{flag:"wx"});
  }else if(cmd==="grade"){
    const [answer,expected]=args;
    const result=grade(JSON.parse(fs.readFileSync(answer,"utf8")),JSON.parse(fs.readFileSync(expected,"utf8")));
    console.log(JSON.stringify(result));process.exitCode=result.passed?0:1;
  }else throw Error("self-test | generate seed stage new-worker-dir new-private-dir | grade result.json expected.json");
}
