const {test}=require("node:test");
const assert=require("node:assert/strict");
const {snapshotKey,isolatedSnapshotWriter,runIsolatedSnapshot}=require("../isolated_snapshot_writer");
const headers=["核验时间(北京)","页面内容获取时间(UTC)","公司","官方Job ID","岗位","地区","办公方式","大陆雇佣资格","官方职位链接","申请入口证据","日期口径","来源","首次发布日期","核验结论"];
const row=["test","2026-11-29T00:00:00Z","Binance","123","Risk Analyst","HK","fixture","unknown","https://boards-api.greenhouse.io/v1/boards/binance/jobs/123?questions=true","fixture questions","source","fixture source","unknown","evidence only"];
const scope={isolated:true,spreadsheetId:"fixture",sheetId:123,sheetName:"核验快照"};
test("stable acquisition-day identity; missing evidence and wrong official resource rejected",()=>{
 assert.equal(snapshotKey(row),"legion_snapshot_binance_123_20261129_evidence");
 const edit=(i,v)=>row.map((x,j)=>i===j?v:x);
 assert.equal(snapshotKey(edit(1,"2026-11-29T12:20:00Z")),snapshotKey(row));
 for(const [i,v] of [[1,"unknown"],[1,"2026-02-30T00:00:00Z"],[3,"1x"],[8,"https://example.org"],[11,""]])
   assert.throws(()=>snapshotKey(edit(i,v)),/unverified/);
 assert.throws(()=>isolatedSnapshotWriter({}, {...scope,isolated:false}),/isolated/);
});
function fixture(total=1,capacity=1000){
 let writes=0,rows=[headers,...Array.from({length:total-1},(_,i)=>["fixture","2026-11-29T00:00:00Z","Bybit",String(i+1),...Array(10).fill("fixture")])],guards=new Set(),lose=false;
 const tools={
 mcp__Google_Drive__get_spreadsheet_metadata:async()=>({result:{spreadsheetId:"fixture",sheets:[{properties:{sheetId:123,title:"核验快照",gridProperties:{rowCount:capacity,columnCount:14}}}]}}),
 mcp__Google_Drive__get_spreadsheet_range:async a=>({result:a.sheet_name===null?{range:guards.has(a.range)?"核验快照!A1":"other!A1",values:[[headers[0]]]}:{values:JSON.parse(JSON.stringify(rows))}}),
 mcp__Google_Drive__batch_update_spreadsheet:async a=>{
   const [g,s,w]=a.requests;const key=g.addNamedRange.namedRange.namedRangeId,slot=s.addNamedRange.namedRange.namedRangeId;
   if(guards.has(key)||guards.has(slot))throw Error("duplicate named range");
   const index=w.updateCells.start.rowIndex;if(index>=capacity||index!==rows.length)throw Error("fixture out of bounds or overwrite");
   writes++;guards.add(key);guards.add(slot);rows.push(w.updateCells.rows[0].values.map(c=>c.userEnteredValue.stringValue));
   if(lose)throw Error("fixture lost response");
   return {result:{spreadsheetId:"fixture",replies:[{addNamedRange:{namedRange:{namedRangeId:key}}},{addNamedRange:{namedRange:{namedRangeId:slot}}},{}]}};
 }};
 return {tools,writes:()=>writes,lose:()=>{lose=true;},rows:()=>rows};
}
test("isolated adapter verifies same key, refuses conflicting payload and never blindly appends",async()=>{
 const f=fixture(),writer=isolatedSnapshotWriter(f.tools,scope);
 await writer.dispatch({row});await writer.dispatch({row});
 assert.equal(f.writes(),1);
 await assert.rejects(writer.dispatch({row:row.map((x,i)=>i===13?"different":x)}),/CONFLICT/);
 assert.equal(f.writes(),1);
});
test("persistent runner reconciles injected lost response and resumes without another append",{skip:process.platform!=="linux"},async t=>{
 const fs=require("node:fs"),os=require("node:os"),path=require("node:path");
 const directory=fs.mkdtempSync(path.join(os.tmpdir(),"legion-snapshot-"));fs.chmodSync(directory,0o700);t.after(()=>fs.rmSync(directory,{recursive:true,force:true}));
 const f=fixture();f.lose();let approvals=0;
 const config={tools:f.tools,scope,row,approve:async()=>{approvals++;return true;}};
 const session={directory,id:"fixture-run"};
 const first=await runIsolatedSnapshot(config,session);
 assert.equal(first.status,"VERIFIED");assert.equal(f.writes(),1);
 const again=await runIsolatedSnapshot(config,session);
 assert.equal(again.status,"VERIFIED");assert.equal(f.writes(),1);assert.equal(approvals,1);
});

test("capacity boundary: 999 total rows permits last write; full and oversized grids reject new writes",async()=>{
 const f=fixture(999),w=isolatedSnapshotWriter(f.tools,scope);
 await w.dispatch({row});assert.equal(f.rows().length,1000);assert.equal(f.writes(),1);
 assert.equal((await w.verify({row})).confirmed,true);await w.dispatch({row});assert.equal(f.writes(),1);
 const other=row.map((x,i)=>i===3?"124":i===8?x.replace("/123?","/124?"):x);
 await assert.rejects(w.dispatch({row:other}),/CAPACITY_EXHAUSTED/);assert.equal(f.writes(),1);
 for(const [n,c] of [[1000,1000],[1001,1001],[1,2]]){
  const g=fixture(n,c),v=isolatedSnapshotWriter(g.tools,scope);
  if(n===1){await v.dispatch({row});assert.equal(g.rows().length,2);continue;}
  await assert.rejects(v.dispatch({row}),/CAPACITY_EXHAUSTED|full-history/);assert.equal(g.writes(),0);
 }
});
test("lost last-slot receipt remains verifiable and replay does not write again",async()=>{
 const f=fixture(999);f.lose();const w=isolatedSnapshotWriter(f.tools,scope);
 await assert.rejects(w.dispatch({row}),/lost response/);assert.equal(f.rows().length,1000);
 assert.equal((await w.verify({row})).confirmed,true);await w.dispatch({row});assert.equal(f.writes(),1);
});
test("two different keys competing for final slot cannot both write",async()=>{
 const f=fixture(999),w=isolatedSnapshotWriter(f.tools,scope);
 const other=row.map((x,i)=>i===3?"124":i===8?x.replace("/123?","/124?"):x);
 const results=await Promise.allSettled([w.dispatch({row}),w.dispatch({row:other})]);
 assert.equal(results.filter(x=>x.status==="fulfilled").length,1);assert.equal(f.rows().length,1000);assert.equal(f.writes(),1);
});
