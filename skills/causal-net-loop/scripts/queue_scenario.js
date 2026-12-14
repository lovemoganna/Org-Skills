// Deterministic finite-horizon queue stress test, not a demand forecast.
// Each period: arrivals, then service. No drop, retry, feedback or within-period SLA model.
function simulate({initial,arrivals,capacity,limit}) {
  const count=x=>Number.isSafeInteger(x)&&x>=0;
  if(!count(initial)||!count(limit)||!Array.isArray(arrivals)||!arrivals.length||
     arrivals.length>366||!Array.isArray(capacity)||arrivals.length!==capacity.length||
     !arrivals.every(count)||!capacity.every(count)) throw Error("invalid explicit scenario");
  let pending=initial, peak=initial, firstBreach=initial>limit?0:null;
  const periods=[];
  for(let i=0;i<arrivals.length;i++){
    const available=pending+arrivals[i];
    if(!count(available)) throw Error("unsafe count");
    const completed=Math.min(available,capacity[i]);
    pending=available-completed;
    peak=Math.max(peak,pending);
    if(firstBreach===null&&pending>limit)firstBreach=i+1;
    periods.push({period:i+1,arrivals:arrivals[i],completed,pending});
  }
  return {end:pending,peak,firstBreach,periods};
}
function selfTest(){
  const seq=n=>Array(5).fill(n), run=(a,c)=>simulate({initial:20,arrivals:seq(a),capacity:seq(c),limit:100});
  const expect=(ok,name)=>{if(!ok)throw Error(name)};
  const cases=[["baseline",80,100,0,null],["full rollout",130,100,170,3],
    ["limited pilot",95,100,0,null],["pilot under stress",95,80,95,null],
    ["stress breach",100,80,120,5]];
  for(const [name,a,c,end,breach] of cases){
    const r=run(a,c);
    // Independent closed form for constant rates; not the step-by-step implementation.
    expect(r.end===Math.max(0,20+5*(a-c))&&r.end===end&&r.firstBreach===breach,name);
    expect(20+5*a===r.periods.reduce((n,x)=>n+x.completed,0)+r.end,name+" conservation");
  }
  expect(simulate({initial:101,arrivals:[0],capacity:[101],limit:100}).firstBreach===0,"existing breach");
  expect(simulate({initial:0,arrivals:[0,100,0],capacity:[100,0,100],limit:99}).firstBreach===2,"unused capacity does not carry over");
  for(const bad of [{initial:0,arrivals:[-1],capacity:[2],limit:1},{initial:0,arrivals:[1],capacity:[],limit:1},
    {initial:0,arrivals:[1],capacity:[1],limit:NaN},{initial:Number.MAX_SAFE_INTEGER,arrivals:[1],capacity:[1],limit:1}]){
    let rejected=false;try{simulate(bad)}catch{rejected=true}expect(rejected,"reject invalid input");
  }
  return cases.map(([name,a,c])=>({name,...run(a,c)}));
}
module.exports={simulate,selfTest};
if(typeof require!=="undefined"&&require.main===module){
  const result=process.argv[2]==="--self-test"?selfTest():simulate(JSON.parse(require("node:fs").readFileSync(0,"utf8")));
  console.log(JSON.stringify(result,null,2));
}
