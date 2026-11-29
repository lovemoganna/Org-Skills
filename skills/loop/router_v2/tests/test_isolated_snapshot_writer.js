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
function fixture(){
 let writes=0,rows=[headers],guard=null,lose=false;
 const tools={
 mcp__Google_Drive__get_spreadsheet_metadata:async()=>({result:{spreadsheetId:"fixture",sheets:[{properties:{sheetId:123,title:"核验快照",gridProperties:{rowCount:1000,columnCount:14}}}]}}),
 mcp__Google_Drive__get_spreadsheet_range:async a=>({result:a.sheet_name===null?{range:guard===a.range?"核验快照!A1":"other!A1",values:[[headers[0]]]}:{values:JSON.parse(JSON.stringify(rows))}}),
 mcp__Google_Drive__batch_update_spreadsheet:async a=>{
   writes++;const [g,w]=a.requests;guard=g.addNamedRange.namedRange.namedRangeId;rows.push(w.appendCells.rows[0].values.map(c=>c.userEnteredValue.stringValue));
   if(lose)throw Error("fixture lost response");
   return {result:{spreadsheetId:"fixture",replies:[{addNamedRange:{namedRange:{namedRangeId:guard}}},{}]}};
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
