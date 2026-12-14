// Pure, read-only impact analysis. Caller must establish comparable, authoritative facts.
// A changed prerequisite invalidates reuse, not necessarily the truth of the conclusion.
function reassess(previous,current,claims){
  const own=(o,k)=>Object.prototype.hasOwnProperty.call(o,k);
  const validMap=o=>o&&typeof o==="object"&&!Array.isArray(o)&&Object.values(o).every(v=>typeof v==="string"&&v.length>0);
  if(!validMap(previous)||!validMap(current)||!Array.isArray(claims))throw Error("invalid observations or claims");
  const ids=new Map();
  for(const c of claims){
    if(!c||typeof c.id!=="string"||!c.id||ids.has(c.id)||!Array.isArray(c.facts)||!Array.isArray(c.parents)||!(c.facts.length+c.parents.length)||
       c.facts.some(k=>typeof k!=="string"||!own(previous,k))||c.parents.some(k=>typeof k!=="string"))throw Error("invalid claim");
    ids.set(c.id,c);
  }
  const facts=Object.fromEntries(Object.keys(previous).map(k=>[k,!own(current,k)?"UNKNOWN":current[k]===previous[k]?"UNCHANGED":"CHANGED"]));
  const done=new Map(),visiting=new Set();
  function visit(id){
    if(done.has(id))return done.get(id);
    if(!ids.has(id)||visiting.has(id))throw Error("unknown or cyclic claim dependency");
    visiting.add(id);
    const c=ids.get(id);
    const reasons=c.facts.filter(k=>facts[k]!=="UNCHANGED").map(k=>({fact:k,state:facts[k]}));
    const parents=c.parents.map(visit);
    const changed=reasons.some(r=>r.state==="CHANGED")||parents.some(p=>p.state==="RECHECK");
    const unknown=reasons.some(r=>r.state==="UNKNOWN")||parents.some(p=>p.state==="UNKNOWN"||p.unknown);
    const result={id,state:changed?"RECHECK":unknown?"UNKNOWN":"NO_OBSERVED_CHANGE",unknown,reasons,parents:parents.filter(p=>p.state!=="NO_OBSERVED_CHANGE").map(p=>p.id)};
    visiting.delete(id);done.set(id,result);return result;
  }
  return {facts,claims:claims.map(c=>visit(c.id)),scope:"declared comparable facts only; no truth or authorization certification"};
}
function selfTest(){
  const p={a:"1",b:"2",c:"3"},claims=[{id:"a",facts:["a"],parents:[]},{id:"b",facts:["b"],parents:[]},{id:"downstream",facts:[],parents:["a"]},{id:"mixed",facts:["c"],parents:["a"]}];
  const assert=(b,msg)=>{if(!b)throw Error(msg)};
  const r=reassess(p,{a:"4",b:"2"},claims);
  assert(r.claims[0].state==="RECHECK","changed");
  assert(r.claims[1].state==="NO_OBSERVED_CHANGE","unaffected");
  assert(r.claims[2].state==="RECHECK","transitive");
  assert(r.claims[3].unknown&&r.claims[3].state==="RECHECK","mixed changed and unknown");
  assert(reassess(p,{a:"1",b:"2"},claims).claims[3].state==="UNKNOWN","missing not false");
  assert(reassess(p,p,claims).claims.every(c=>c.state==="NO_OBSERVED_CHANGE"),"no change");
  assert(reassess(p,{...p,extra:"x"},claims).claims.every(c=>c.state==="NO_OBSERVED_CHANGE"),"irrelevant new fact");
  for(const bad of [[{id:"x",facts:[],parents:["x"]}],[{id:"x",facts:[],parents:["missing"]}],[{id:"x",facts:["missing"],parents:[]}],[claims[0],claims[0]]]){
    let rejected=false;try{reassess(p,p,bad)}catch{rejected=true}assert(rejected,"invalid graph rejected");
  }
  return "11 assertions passed";
}
module.exports={reassess,selfTest};
if(typeof require!=="undefined"&&require.main===module){
  const result=process.argv[2]==="--self-test"?selfTest():(()=>{const d=JSON.parse(require("node:fs").readFileSync(0,"utf8"));return reassess(d.previous,d.current,d.claims)})();
  console.log(JSON.stringify(result,null,2));
}
