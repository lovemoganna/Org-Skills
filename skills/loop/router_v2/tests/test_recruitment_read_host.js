const {test}=require("node:test");
const assert=require("node:assert/strict");
const {parseBoard,parseDetail,recruitmentReadBindings,runRecruitmentRead}=require("../recruitment_read_host");
const base="https://boards-api.greenhouse.io/v1/boards/binance/jobs";
const wrap=(url,data)=>({text:JSON.stringify({results:[{url,final_url:url,text:JSON.stringify(data).replace(/_/g,"\\_"),etag:"fixture"}],errors:[]})});
test("ATS text envelope is decoded strictly without inventing freshness",()=>{
  const board=parseBoard(wrap(base,{jobs:[{id:123,title:"Risk Analyst",first_published:"2026-11-01"}],meta:{total:1}}),"binance");
  assert.equal(board.total,1);assert.equal(board.jobs[0].firstPublished,"2026-11-01");assert.equal(board.acquiredAt,null);
  assert.throws(()=>parseBoard(wrap(base,{jobs:[{id:123,title:"Risk"},{id:123,title:"Risk"}],meta:{total:2}}),"binance"),/duplicate/);
  assert.throws(()=>parseBoard(wrap(base,{jobs:[],meta:{total:1}}),"binance"),/incomplete/);
  assert.throws(()=>parseBoard(wrap(base+"/wrong",{jobs:[],meta:{total:0}}),"binance"),/resource mismatch/);
  assert.throws(()=>parseBoard({text:"truncated {"},"binance"),SyntaxError);
});
test("ATS independent detail must bind identity, duties, location and application fields",()=>{
  const url=base+"/123?questions=true", detail={id:123,company_name:"Binance",title:"Risk Analyst",location:{name:"Hong Kong"},content:"Risk duties",questions:[{label:"Name",required:true}]};
  assert.equal(parseDetail(wrap(url,detail),"binance","123").questions,1);
  for(const delta of [{id:124},{company_name:"other"},{questions:[]},{content:""}])
    assert.throws(()=>parseDetail(wrap(url,{...detail,...delta}),"binance","123"),/identity/);
});
test("missing production connectors and unscoped writes fail closed",async()=>{
  assert.throws(()=>recruitmentReadBindings({},"fixture"),/RECRUITMENT_HOST_CAPABILITY_MISSING/);
  const tools=Object.fromEntries(["mcp__TinyFish__fetch_content","mcp__Parallel__web_search","mcp__Parallel__web_fetch","mcp__Google_Drive__get_spreadsheet_metadata","mcp__Google_Drive__get_spreadsheet_range"].map(k=>[k,async()=>{throw Error("unexpected dispatch")}]));
  const b=recruitmentReadBindings(tools,"fixture");
  assert.ok(Object.values(b.approvedAdapters).every(a=>a.effect==="read"));
  assert.equal(b.tools.mcp__Google_Drive__batch_update_spreadsheet,undefined);
  await assert.rejects(b.tools.mcp__Recruitment__baseline({tab:"other"}),/unapproved/);
  await assert.rejects(b.tools.mcp__Recruitment__board({board:"unknown"}),/unsupported/);
  await assert.rejects(runRecruitmentRead({select:async()=>{},verify:async()=>{},authorizeWrite:()=>true},{}),/read-only/);
});

test("Linux persistent recruitment wrapper resumes checkpointed reads and repeats only independent verification",{skip:process.platform!=="linux"},async t=>{
  const fs=require("node:fs"),os=require("node:os"),path=require("node:path");
  const directory=fs.mkdtempSync(path.join(os.tmpdir(),"legion-recruit-"));
  fs.chmodSync(directory,0o700);t.after(()=>fs.rmSync(directory,{recursive:true,force:true}));
  let boardCalls=0,baselineCalls=0,checks=0,selects=0;
  const tools={
    mcp__TinyFish__fetch_content:async()=>{boardCalls++;return wrap(base,{jobs:[{id:123,title:"Risk Analyst"}],meta:{total:1}});},
    mcp__Parallel__web_search:async()=>{throw Error("unused");},
    mcp__Parallel__web_fetch:async()=>{throw Error("unused");},
    mcp__Google_Drive__get_spreadsheet_metadata:async()=>{throw Error("unused");},
    mcp__Google_Drive__get_spreadsheet_range:async args=>{
      baselineCalls++;assert.equal(args.spreadsheet_id,"fixture");assert.equal(args.sheet_name,"核验快照");
      return {result:{values:[["ID"],["123"]]}};
    }
  };
  const config={tools,spreadsheetId:"fixture",
    select:async()=>{selects++;return {actions:[{kind:"tool",id:"board",target:"recruitment.board",args:{board:"binance"}},
      {kind:"tool",id:"ledger",target:"recruitment.baseline",args:{tab:"核验快照"}}],
      acceptance:[{id:"compare",evidence_from:["board","ledger"]}]};},
    verify:async ({state})=>{checks++;return {checks:[{id:"compare",passed:state.results.board.raw.jobs[0].id===Number(state.results.ledger.raw.values[1][0]),evidence:{fixture:123}}]};}
  };
  const session={directory,task:"Verify an isolated recruitment fixture",id:"cycle"};
  assert.equal((await runRecruitmentRead(config,session)).status,"VERIFIED");
  assert.equal((await runRecruitmentRead(config,session)).status,"VERIFIED");
  assert.deepEqual([boardCalls,baselineCalls,selects,checks],[1,1,1,2]);
});
