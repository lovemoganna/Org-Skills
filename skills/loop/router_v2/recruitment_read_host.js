// Reviewed read-only recruitment bindings for a trusted portable host.
// No production write adapter: existing shared Sheets append has no proven sink fencing.
const BOARDS = new Set(["binance","bybit","okx","bitgo","payoneer"]);
const URL = (board,id) => {
  if (!BOARDS.has(board) || (id !== undefined && !/^[0-9]{1,15}$/.test(String(id)))) throw Error("unsupported ATS resource");
  return "https://boards-api.greenhouse.io/v1/boards/" + board + "/jobs" + (id === undefined ? "" : "/" + id + "?questions=true");
};
function decodeTinyFish(response, url) {
  let data = response?.structuredContent ?? response?.result ?? response;
  if (!Array.isArray(data?.results) && typeof data?.text === "string") data = JSON.parse(data.text);
  if (!Array.isArray(data?.results) || data.errors?.length || data.results.length !== 1) throw Error("incomplete ATS response");
  const item = data.results[0];
  if (item.url !== url || (item.final_url && item.final_url !== url) || typeof item.text !== "string")
    throw Error("ATS resource mismatch");
  return {body:JSON.parse(item.text.replace(/\\_/g,"_")),etag:item.etag ?? null};
}
function parseBoard(response,board) {
  const url=URL(board);
  const {body,etag}=decodeTinyFish(response,url);
  if (!Array.isArray(body.jobs) || !Number.isSafeInteger(body.meta?.total) || body.meta.total !== body.jobs.length ||
      body.jobs.some(j=>!Number.isSafeInteger(j.id)||j.id<=0||typeof j.title!=="string"||!j.title.trim()) ||
      new Set(body.jobs.map(j=>j.id)).size !== body.jobs.length) throw Error("incomplete or duplicate ATS board");
  return {url,total:body.meta.total,etag,acquiredAt:null,jobs:body.jobs.map(j=>({id:j.id,title:j.title,location:j.location?.name??null,
    requisition:j.requisition_id??null,firstPublished:j.first_published??null,absoluteUrl:j.absolute_url??null}))};
}
function parseDetail(response,board,id) {
  const url=URL(board,id);
  const {body,etag}=decodeTinyFish(response,url);
  if (String(body.id)!==String(id)||String(body.company_name??"").toLowerCase()!==board||
      typeof body.title!=="string"||!body.title.trim()||typeof body.location?.name!=="string"||!body.location.name.trim()||
      typeof body.content!=="string"||!body.content.trim()||!Array.isArray(body.questions)||
      !body.questions.length||!body.questions.some(q=>q?.required===true&&typeof q.label==="string"&&q.label.trim()))
    throw Error("ATS identity, duties or application fields missing");
  return {url,id:body.id,company:body.company_name,title:body.title,location:body.location.name,content:body.content,
    requisition:body.requisition_id??null,firstPublished:body.first_published??null,
    questions:body.questions.length,required:body.questions.filter(q=>q.required).length,etag,acquiredAt:null};
}
function recruitmentReadBindings(tools,spreadsheetId) {
  const required=["mcp__TinyFish__fetch_content","mcp__Parallel__web_search","mcp__Parallel__web_fetch",
    "mcp__Google_Drive__get_spreadsheet_metadata","mcp__Google_Drive__get_spreadsheet_range"];
  const missing=required.filter(k=>typeof tools[k]!=="function");
  if (missing.length) throw Error("RECRUITMENT_HOST_CAPABILITY_MISSING: "+missing.join(","));
  if (typeof spreadsheetId!=="string"||!spreadsheetId.trim()) throw Error("trusted spreadsheet scope required");
  const tabs={"岗位主表":"A1:U1000","核验快照":"A1:N1000","变更日志":"A1:K1000"};
  const fetch=async url=>tools.mcp__TinyFish__fetch_content({urls:[url],ttl:0,include_etag_and_last_modified:true,
    purpose:"Read public official ATS JSON for recruitment evidence"});
  const scoped={
    mcp__Recruitment__board:async ({board})=>parseBoard(await fetch(URL(board)),board),
    mcp__Recruitment__detail:async ({board,id})=>parseDetail(await fetch(URL(board,id)),board,id),
    mcp__Recruitment__baseline:async ({tab})=>{
      if (!Object.hasOwn(tabs,tab)) throw Error("unapproved ledger tab");
      const r=await tools.mcp__Google_Drive__get_spreadsheet_range({spreadsheet_id:spreadsheetId,sheet_name:tab,range:tabs[tab]});
      if (!Array.isArray(r?.result?.values)||!r.result.values.length) throw Error("ledger baseline missing");
      return {tab,values:r.result.values};
    },
    mcp__Recruitment__metadata:async ()=>{
      const r=await tools.mcp__Google_Drive__get_spreadsheet_metadata({spreadsheet_id:spreadsheetId});
      if (r?.result?.spreadsheetId!==spreadsheetId || !Object.keys(tabs).every(t=>r.result.sheets?.some(s=>s.properties?.title===t)))
        throw Error("ledger scope mismatch");
      return {spreadsheetId,tabs:Object.keys(tabs)};
    },
    mcp__Parallel__web_search:args=>tools.mcp__Parallel__web_search(args),
    mcp__Recruitment__parallel_fetch:async args=>{
      const r=await tools.mcp__Parallel__web_fetch(args);
      if (!Array.isArray(r?.results)||!Array.isArray(r?.errors)) throw Error("invalid extraction envelope");
      return r;
    }
  };
  const approvedAdapters={
    "recruitment.board":{names:["mcp__Recruitment__board"],effect:"read",check:d=>Array.isArray(d?.jobs)&&d.jobs.length===d.total},
    "recruitment.detail":{names:["mcp__Recruitment__detail"],effect:"read",check:d=>Number.isSafeInteger(d?.id)&&d.questions>0},
    "recruitment.baseline":{names:["mcp__Recruitment__baseline"],effect:"read",check:d=>Array.isArray(d?.values)&&d.values.length>0},
    "recruitment.metadata":{names:["mcp__Recruitment__metadata"],effect:"read",check:d=>d?.spreadsheetId===spreadsheetId},
    "recruitment.parallel_fetch":{names:["mcp__Recruitment__parallel_fetch"],effect:"read",check:d=>Array.isArray(d?.results)&&Array.isArray(d?.errors)}
  };
  return {tools:scoped,approvedAdapters};
}
async function runRecruitmentRead(config, session) {
  if (typeof config.select!=="function"||typeof config.verify!=="function") throw Error("trusted selection and independent verifier required");
  if (config.checkpoint!==undefined||config.authorizeWrite!==undefined||config.approvedAdapters!==undefined)
    throw Error("read-only recruitment host owns checkpoint and adapters");
  const {runPersistentLegion}=require("./persistent_legion");
  const {tools,spreadsheetId,...bindings}=config;
  return runPersistentLegion({...bindings,...recruitmentReadBindings(tools,spreadsheetId)},session);
}
if (typeof module!=="undefined") module.exports={decodeTinyFish,parseBoard,parseDetail,recruitmentReadBindings,runRecruitmentRead};
