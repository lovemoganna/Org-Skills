/* Fixed CNY teaching fixture. Illustrative predicate evaluation, not DuckDB's physical execution plan. */
function caseTrace(row) {
  if (!row || row.currency !== 'CNY') throw Error('CNY fixture only');
  let cents=null;
  if(row.balance!==null){if(typeof row.balance!=='string'||!/^\d+\.\d{2}$/.test(row.balance))throw Error('expected decimal string');const [whole,frac]=row.balance.split('.');cents=BigInt(whole)*100n+BigInt(frac);}
  const predicates=[{line:1,label:'balance IS NULL',matched:cents===null,band:'UNKNOWN'},{line:2,label:'balance < 500',matched:cents!==null&&cents<50000n,band:'LOW'},{line:3,label:'balance < 2000',matched:cents!==null&&cents<200000n,band:'MID'},{line:4,label:'ELSE',matched:true,band:'HIGH'}];
  const end=predicates.findIndex(x=>x.matched);const steps=predicates.slice(0,end+1);
  if(row.balance_band!==steps.at(-1).band)throw Error('trace differs from executed query for '+row.uid);
  return steps;
}
if(typeof module!=='undefined')module.exports={caseTrace};
