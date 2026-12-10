const assert=require('node:assert/strict');const {caseTrace}=require('./case-trace.js');const row=(balance,balance_band,currency='CNY')=>({uid:'fixture',currency,balance,balance_band});
for(const [v,band,lines] of [[null,'UNKNOWN',[1]],['499.99','LOW',[1,2]],['500.00','MID',[1,2,3]],['1999.99','MID',[1,2,3]],['2000.00','HIGH',[1,2,3,4]],['9000.00','HIGH',[1,2,3,4]]]){const a=caseTrace(row(v,band));assert.deepEqual(a.map(x=>x.line),lines);assert(a.at(-1).matched);assert(a.slice(0,-1).every(x=>!x.matched));}
for(const r of [row('500.00','LOW'),row('500.00','MID','USD'),row('5e2','MID'),row(500,'MID'),row('500.001','MID')])assert.throws(()=>caseTrace(r));
console.log('11/11 expected trace checks passed');
