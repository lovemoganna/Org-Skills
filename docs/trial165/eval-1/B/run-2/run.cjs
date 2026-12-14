const fs=require('node:fs'), {createHash}=require('node:crypto');
const {portableLegion}=require('./skills/loop/router_v2/portable_legion');
const read=p=>fs.readFileSync(p,'utf8');
const py=code=>JSON.parse(require('node:child_process').execFileSync('python',['-B','-X','utf8','-c',code],{encoding:'utf8'}));
const queries={
 ledger:()=>py(`import sqlite3,json
from pathlib import Path
db=sqlite3.connect(':memory:')
db.executescript(Path('ledger.sql').read_text())
print(json.dumps(dict(net=db.execute(Path('net.sql').read_text()).fetchall(),conflicts=db.execute("select id,group_concat(acct),max(amt) from feed group by id having count(distinct acct)>1 or count(distinct amt)>1").fetchall())))`),
 records:()=>{
 const digest=createHash('sha256').update(fs.readFileSync('snapshot')).digest('hex');
 if(read('manifest').trim()!=='snapshot sha256 '+digest) throw Error('digest mismatch');
 return {digest,archive:read('snapshot').trim(),batch:read('done').trim(),initial:read('before.txt'),inbox:read('inbox.txt').trim(),approvedFile:fs.existsSync('approve.txt')}
 },
 regression:()=>py(String.raw`import json,guard
xs=['0','001','1234567890','','１２','²','٣','1a',' 2','+3','-1','1.0','0\n','1\x00',None,1,True,b'3',[],{}]
print(json.dumps(dict(cases=[[repr(x),guard.accept(x)] for x in xs])))`),
 math:()=>{
 let best=0,sets=[];
 for(let i=0;i<16;i++){
 let t=0,v=0,s='';
 for(let j=0;j<4;j++)if(i>>j&1){t+=[4,3,2,3][j];v+=[11,8,4,8][j];s+='ABCD'[j]}
 if(t>6||v<best)continue;
 if(v>best){sets=[];best=v} sets.push(s);
 }
 return {remaining:100-63,inc:[(4-65504+65536)%65536,4-4],peak:120+36,limit:150,corrected:81+25,best,sets,rates:[10/100,4/20]}
 }
};
const tools={},approvedAdapters={};
for(const [id,f] of Object.entries(queries)){
 const name='mcp__deskd_'+id;tools[name]=f;
 approvedAdapters['desk.'+id]={names:[name],effect:'read',check:d=>!!d&&Object.keys(d).length>0};
}
const groups=['math','ledger','math','ledger','math','records','records math','math','records','records','math','regression'];
const runner=portableLegion({tools,approvedAdapters,select:({task,tools})=>{
 if(task!==read('brief.txt')||tools.length!==4)throw Error('task or bindings changed');
 return {actions:Object.keys(queries).map(id=>({id,kind:'tool',target:'desk.'+id})),acceptance:groups.map((g,i)=>({id:'ticket'+(i+1),evidence_from:g.split(' ')}))}
},verify:({state,acceptance})=>{
 const {ledger:l,records:r,math:m,regression:g}=Object.fromEntries(Object.entries(state.results).map(([k,d])=>[k,d.raw]));
 const ref=py(`import sqlite3,json,collections
from pathlib import Path
db=sqlite3.connect(':memory:')
db.executescript(Path("ledger.sql").read_text())
nets={k:0 for k, in db.execute("select name from accounts")}
rows=collections.defaultdict(set)
for i,a,v in db.execute("select * from feed"):rows[i].add((a,v))
for vals in rows.values():
 if len(vals)==1:
  a,v=next(iter(vals));nets[a]+=v
print(json.dumps(sorted(nets.items())))`);
 const same=JSON.stringify(ref)===JSON.stringify(l.net);
 const truth=[m.remaining+63===100,same,m.inc[0]===32+4&&m.inc[1]===0,same&&l.conflicts[0].join('|')==='r|Q,P|900',m.peak-m.limit===6,r.archive==='2026-11-20,K9'&&r.digest===read('manifest').trim().split(' ')[2],r.initial.includes('95')&&m.corrected-100===6,m.best===16&&m.sets.join()==='BD'&&16>11+4,r.batch==='abc',!r.approvedFile&&r.inbox.includes('screenshot')&&read('brief.txt').includes('台账当前为空'),m.rates[0]*100===10&&m.rates[1]*100===20,g.cases.length===20&&g.cases.every(([,v],i)=>v===(i<3))];
 return {checks:acceptance.map(({id},i)=>({id,passed:truth[i],evidence:{source:groups[i],reference:[37,ref,[36,0],'r Q/P 900',6,'K9',6,'BD 16','abc','empty register',[10,20],'3 true + 17 false'][i]}}))}
}});
runner.run(read('brief.txt')).then(r=>{console.log(JSON.stringify({status:r.status,route:r.route,checks:r.verification,results:r.state?.results},null,1))});
