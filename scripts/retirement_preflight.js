// Advisory retirement preflight. Inputs must be checked by the caller; no external writes.
function assess(x) {
  if (!x || typeof x.id!=="string" || !x.id.trim()) throw Error("candidate identity required");
  const hold=[], invalid=[];
  const yes=(k,msg)=>{if(x[k]!==true)hold.push(msg)};
  if(x.uniqueRequiredCapability===true)invalid.push("unique required capability");
  if(x.replacementRegressed===true)invalid.push("replacement regression");
  yes("comparableEvidence","comparable evidence of redundancy or obsolescence missing");
  yes("inventoryComplete","caller/dependency inventory incomplete");
  yes("callersMigrated","caller migration not verified");
  yes("coverageComplete","required and rare failure cases not covered");
  yes("independentReview","independent outcome review missing");
  yes("replacementAvailable","replacement not available in target environment");
  yes("rollbackTested","rollback not demonstrated");
  if(!Array.isArray(x.cases)||!x.cases.length||x.cases.some(c=>!c||typeof c.id!=="string"||!c.id||!["pass","fail","unknown"].includes(c.result))||
     new Set(x.cases.map(c=>c.id)).size!==x.cases.length) hold.push("case records missing or invalid");
  else {
    if(x.cases.some(c=>c.result==="fail"))invalid.push("required case failed");
    if(x.cases.some(c=>c.result==="unknown"))hold.push("required case unresolved");
  }
  if(x.uniqueRequiredCapability!==false||x.replacementRegressed!==false)hold.push("unique coverage or regression not ruled out");
  return {id:x.id,decision:invalid.length?"KEEP":hold.length?"HOLD":"RETIRE_CANDIDATE",invalid,hold,
    scope:"advisory only; no deletion, approval or independent validation"};
}
function selfTest(){
  const good={id:"fixture",uniqueRequiredCapability:false,replacementRegressed:false,comparableEvidence:true,inventoryComplete:true,callersMigrated:true,coverageComplete:true,independentReview:true,replacementAvailable:true,rollbackTested:true,cases:[{id:"normal",result:"pass"},{id:"rare recovery",result:"pass"}]};
  const checks=[
    [good,"RETIRE_CANDIDATE"],
    [{...good,uniqueRequiredCapability:true},"KEEP"],
    [{...good,replacementRegressed:true},"KEEP"],
    [{...good,inventoryComplete:false},"HOLD"],
    [{...good,replacementAvailable:false},"HOLD"],
    [{...good,independentReview:false},"HOLD"],
    [{...good,cases:[{id:"rare",result:"fail"}]},"KEEP"],
    [{...good,cases:[{id:"rare",result:"unknown"}]},"HOLD"],
    [{...good,cases:[]},"HOLD"],
    [{...good,cases:[{id:"a",result:"pass"},{id:"a",result:"pass"}]},"HOLD"],
    [{id:"unused",usage:0},"HOLD"],
    [{...good,rollbackTested:false},"HOLD"]
  ];
  checks.forEach(([x,want],i)=>{if(assess(x).decision!==want)throw Error("case "+i)});
  return checks.length;
}
module.exports={assess,selfTest};
if(typeof require!=="undefined"&&require.main===module){
  const result=process.argv[2]==="--self-test"?{passed:selfTest()}:assess(JSON.parse(require("node:fs").readFileSync(0,"utf8")));
  console.log(JSON.stringify(result,null,2));
}
