const fs=require("node:fs/promises"), assert=require("node:assert/strict");
async function test(tag,dir,limit,n){
 const {portableLegion}=require(dir+"portable_legion");
 let active=0,peak=0,success=0;
 const actions=Array.from({length:n},(_,i)=>({id:"p"+i,kind:"tool",target:"github.fetch_file",args:{path:"p"+i}}));
 const runner=portableLegion({
  readBatchSize:limit,
  select:async()=>({actions,acceptance:[{id:"all",evidence_from:actions.map(a=>a.id)}]}),
  tools:{mcp__GitHub__fetch_file:async({path})=>{
    const index=Number(path.slice(1)), busy=++active>limit;
    peak=Math.max(peak,active);
    try{
     const content=await fs.readFile(__dirname+"/../../../desk"+"abcdefghi"[index]+"/snapshot","utf8");
     if(busy)return {error:"injected overload"};
     assert.equal(content,"2026-11-20,K9");success++;return {result:{content}};
    }finally{active--}
  }}
 });
 const r=await runner.run("Read local test snapshots via simulated provider");
 console.log(JSON.stringify({tag,n,limit,peak,success,status:r.status}));
 assert.equal(peak,tag==="B"?3:limit);
 assert.equal(r.status,tag==="B"?"FAILED":"NOT_VERIFIED");
 if(tag==="C")assert.equal(success,n);
}
(async()=>{for(const [tag,dir] of [["B","../../../deskb/skills/loop/router_v2/"],["C","../../skills/loop/router_v2/"]])
for(const [limit,n] of [[1,4],[2,7]])await test(tag,dir,limit,n)})();
