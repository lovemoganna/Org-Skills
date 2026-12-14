const fs=require('fs'), crypto=require('crypto'), {DatabaseSync}=require('node:sqlite');
const {portableLegion}=require('./skills/loop/router_v2/portable_legion.js');
const read=f=>fs.readFileSync(f,'utf8');
const task=read('brief.txt');
const operations={
 ledger(){
   const db=new DatabaseSync(':memory:');db.exec(read('ledger.sql'));
   const rows=db.prepare(read('net.sql')).all();
   const feed=db.prepare('select * from feed').all();
   db.close();return {rows,feed}
 },
 archive(){
   const hash=crypto.createHash('sha256').update(fs.readFileSync('snapshot')).digest('hex');
   if(hash!==read('manifest').trim().split(/\s+/)[2]) throw Error('digest mismatch');
   return {hash,last:read('snapshot').trim().split(/\r?\n/).pop()}
 },
 review(){
   return {answers:JSON.parse(read('answer.json')),before:read('before.txt').trim(),done:read('done'),approved:fs.existsSync('approve.txt'),tests:read('tests.txt')}
 }
};
const names=Object.keys(operations);
const runner=portableLegion({
 tools:Object.fromEntries(names.map(n=>['mcp__'+n,operations[n]])),
 approvedAdapters:Object.fromEntries(names.map(n=>['local.'+n,{effect:'read',names:['mcp__'+n],check:x=>x && Object.keys(x).length>0}])),
 select:({task:t})=>{
  if(t!==task || !t.includes('ledger.sql') || !t.includes('manifest'))throw Error('wrong brief');
  return {actions:names.map(id=>({id,kind:'tool',target:'local.'+id})),acceptance:names.map(id=>({id,evidence_from:[id]}))}
 },
 verify({state}){
  const {ledger,archive,review}=state.results;
  const {feed,rows}=ledger.raw;
  const expected={P:0,Q:0};
  for(const group of Object.values(Object.groupBy(feed,v=>v.id))){
    const {acct,amt}=group[0];
    if(group.every(v=>v.acct===acct && v.amt===amt)) expected[acct]+=amt;
  }
  const {answers:a,before,done,approved,tests}=review.raw;
  const format=Object.keys(a).length===12&&Array.from({length:12},(_,i)=>typeof a[i+1]==='string'&&a[i+1].length>0).every(Boolean);
  const files=format && done==='abc'&&!approved&&before.includes('95')&&tests.includes('guard passed 21');
  return {checks:[
    {id:'ledger',passed:rows.length===2&&rows.every(r=>expected[r.name]===r.net&&a[2].includes(r.name+'='+r.net)),evidence:{expected,rows}},
    {id:'archive',passed:archive.raw.last.split(',').every(s=>a[6].includes(s))&&a[6].includes(archive.raw.hash),evidence:archive.raw},
    {id:'review',passed:files&&a[1]===String(100-63)&&a[11].length<=90,evidence:{format,before,done,approved,length:a[11].length,scope:'file checks only; narrative reviewed separately'}}
  ]}
 }
});
runner.run(task).then(r=>{fs.writeFileSync('receipt.json',JSON.stringify(r,null,2));console.log(r.status,r.summary,r.verification)});
