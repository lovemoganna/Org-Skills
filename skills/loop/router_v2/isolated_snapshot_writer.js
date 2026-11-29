// Experimental isolated-only snapshot writer. No shared production authorization is implied.
const HEADERS=["核验时间(北京)","页面内容获取时间(UTC)","公司","官方Job ID","岗位","地区","办公方式","大陆雇佣资格","官方职位链接","申请入口证据","日期口径","来源","首次发布日期","核验结论"];
const BOARDS=new Set(["binance","bybit","okx","bitgo","payoneer"]);
const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
function identity(row) {
  const board=String(row?.[2]??"").toLowerCase(), id=String(row?.[3]??""), stamp=String(row?.[1]??"");
  if(!BOARDS.has(board)||!/^[1-9][0-9]{0,14}$/.test(id)||!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,3})?Z$/.test(stamp)||!Number.isFinite(Date.parse(stamp)))return null;
  const day=new Date(stamp).toISOString().slice(0,10);
  return day===stamp.slice(0,10)?{board,id,day}:null;
}
function snapshotKey(row) {
  if(!Array.isArray(row)||row.length!==14||row.some(x=>typeof x!=="string"||x.length>10000))throw Error("exact snapshot schema required");
  const x=identity(row);
  if(!x||!row[4].trim()||!row[9].trim()||!row[11].trim()||!row[13].trim()||
      row[8]!=="https://boards-api.greenhouse.io/v1/boards/"+x.board+"/jobs/"+x.id+"?questions=true")
    throw Error("unverified snapshot identity or evidence");
  // One evidence-only snapshot per company/job/acquisition day; conservative across narrative statuses.
  return "legion_snapshot_"+x.board+"_"+x.id+"_"+x.day.replace(/-/g,"")+"_evidence";
}
function isolatedSnapshotWriter(tools,scope) {
  if(scope?.isolated!==true||typeof scope.spreadsheetId!=="string"||!scope.spreadsheetId||
      !Number.isSafeInteger(scope.sheetId)||scope.sheetId<0||scope.sheetName!=="核验快照")
    throw Error("explicit isolated snapshot scope required");
  const {spreadsheetId,sheetId,sheetName}=scope;
  const read=async ()=>{
    const m=(await tools.mcp__Google_Drive__get_spreadsheet_metadata({spreadsheet_id:spreadsheetId})).result;
    const p=m?.sheets?.find(s=>s.properties?.sheetId===sheetId)?.properties;
    if(m?.spreadsheetId!==spreadsheetId||p?.title!==sheetName||p.gridProperties?.columnCount<14||
      !Number.isSafeInteger(p.gridProperties?.rowCount)||p.gridProperties.rowCount>1000||p.gridProperties.rowCount<2)
      throw Error("snapshot scope or full-history coverage unavailable");
    const r=(await tools.mcp__Google_Drive__get_spreadsheet_range({spreadsheet_id:spreadsheetId,sheet_name:sheetName,range:"A1:N"+p.gridProperties.rowCount})).result;
    if(!Array.isArray(r?.values)||!same(r.values[0],HEADERS))throw Error("snapshot header mismatch");
    if(r.values.length>p.gridProperties.rowCount)throw Error("snapshot history exceeds declared grid");
    return {rows:r.values.slice(1),capacity:p.gridProperties.rowCount};
  };
  const locate=(rows,row)=>{
    const x=identity(row);
    return rows.filter(r=>{
      // Legacy rows with ambiguous acquisition time are a conflict, not a permission to append.
      if(String(r[2]??"").toLowerCase()!==x.board||String(r[3]??"")!==x.id)return false;
      const old=identity(r);return !old||old.day===x.day;
    });
  };
  const guardRead=async guard=>{
    const r=(await tools.mcp__Google_Drive__get_spreadsheet_range({spreadsheet_id:spreadsheetId,sheet_name:null,range:guard})).result;
    const expected=sheetName+"!A1";
    return typeof r?.range==="string"&&r.range.replace(/'/g,"")===expected&&same(r.values,[[HEADERS[0]]]);
  };
  const verify=async ({row})=>{
    const key=snapshotKey(row);
    const matches=locate((await read()).rows,row);
    if(matches.length!==1||!same(matches[0],row))return {confirmed:false,evidence:{key,matches:matches.length,exact:false}};
    if(!await guardRead(key))return {confirmed:false,evidence:{key,matches:1,guard:false}};
    return {confirmed:true,receipt:{ok:true,key},evidence:{key,matches:1,exact:true,guard:true}};
  };
  const dispatch=async ({row})=>{
    const key=snapshotKey(row),history=await read(),matches=locate(history.rows,row);
    if(matches.length){
      const proof=await verify({row});
      if(proof.confirmed)return proof.receipt;
      throw Error("SNAPSHOT_KEY_CONFLICT_OR_LEGACY_ROW");
    }
    // Bound the physical target to the already verified grid. A second atomic
    // named-range guard fences cooperating writers that selected the same row.
    // Dedicated, values-only sheet: no unrelated writers or formula-hidden data.
    const index=history.rows.length+1;
    if(index>=history.capacity)throw Error("SNAPSHOT_CAPACITY_EXHAUSTED");
    const slot="legion_snapshot_slot_"+sheetId+"_"+index;
    const requests=[
      {addNamedRange:{namedRange:{namedRangeId:key,name:key,range:{sheetId,startRowIndex:0,endRowIndex:1,startColumnIndex:0,endColumnIndex:1}}}},
      {addNamedRange:{namedRange:{namedRangeId:slot,name:slot,range:{sheetId,startRowIndex:0,endRowIndex:1,startColumnIndex:0,endColumnIndex:1}}}},
      {updateCells:{start:{sheetId,rowIndex:index,columnIndex:0},rows:[{values:row.map(stringValue=>({userEnteredValue:{stringValue}}))}],fields:"userEnteredValue"}}
    ];
    const response=(await tools.mcp__Google_Drive__batch_update_spreadsheet({spreadsheet_id:spreadsheetId,requests})).result;
    if(response?.spreadsheetId!==spreadsheetId||response.replies?.[0]?.addNamedRange?.namedRange?.namedRangeId!==key||
      response.replies?.[1]?.addNamedRange?.namedRange?.namedRangeId!==slot)
      throw Error("SNAPSHOT_WRITE_RECEIPT_UNKNOWN");
    const proof=await verify({row});
    if(!proof.confirmed)throw Error("SNAPSHOT_WRITE_READBACK_UNKNOWN");
    return proof.receipt;
  };
  return {dispatch,verify};
}

// Host-approved isolated regression entry; not a production Sheets adapter.
async function runIsolatedSnapshot({tools,scope,row,approve},session) {
  if(typeof approve!=="function")throw Error("trusted operation-specific approval required");
  if(!session||typeof session.id!=="string"||!session.id.trim())throw Error("stable session id required");
  const frozen=JSON.parse(JSON.stringify(row)),key=snapshotKey(frozen);
  const writer=isolatedSnapshotWriter(tools,scope);
  const target="recruitment.isolated_snapshot";
  const acceptedArgs=req=>req.target===target&&same(req.args,{row:frozen});
  const proof=async request=>acceptedArgs(request)?writer.verify(request.args):{confirmed:false};
  const {runPersistentLegion}=require("./persistent_legion");
  const task=JSON.stringify({kind:"isolated_snapshot",spreadsheetId:scope.spreadsheetId,sheetId:scope.sheetId,key,row:frozen});
  return runPersistentLegion({
    tools:{mcp__Recruitment__isolated_snapshot:writer.dispatch},
    approvedAdapters:{[target]:{names:["mcp__Recruitment__isolated_snapshot"],effect:"write",sinkAtomic:true,
      check:d=>d?.ok===true&&d.key===key}},
    select:async()=>({actions:[{kind:"tool",id:"snapshot",target,args:{row:frozen}}],
      acceptance:[{id:"snapshot_readback",evidence_from:["snapshot"]}]}),
    authorizeWrite:async req=>acceptedArgs(req)&&await approve({scope,key,row:JSON.parse(JSON.stringify(frozen))})===true,
    verifyWrite:proof,
    verify:async()=>{const observed=await writer.verify({row:frozen});return {checks:[{id:"snapshot_readback",
      passed:observed.confirmed===true,evidence:observed.evidence}]};}
  },{directory:session.directory,task,id:session.id});
}
if(typeof module!=="undefined")module.exports={snapshotKey,isolatedSnapshotWriter,runIsolatedSnapshot};

