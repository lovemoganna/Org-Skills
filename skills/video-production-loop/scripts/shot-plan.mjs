// Pure frame-domain validation; does not inspect media or implement camera motion.
export function validateShotPlan(plan,spec){
 const errors=[],frames=new Set(),seen=new Set(),assigned=new Map();
 const int=x=>Number.isSafeInteger(x), str=x=>typeof x==="string"&&x.trim().length>0;
 const fail=(where,msg)=>errors.push(`${where}: ${msg}`);
 if(!plan||typeof plan!=="object"||Array.isArray(plan))return {ok:false,errors:["plan: expected object"],previewFrames:[]};
 const {fps,totalFrames,audioMode,beats,shots}=plan;
 if(plan.version!==1)fail("version","expected 1");
 if(!int(fps)||fps<1||fps>120)fail("fps","expected integer 1–120");
 if(!int(totalFrames)||totalFrames<1)fail("totalFrames","expected positive integer");
 if(!["narration","bgm-only","silent"].includes(audioMode))fail("audioMode","unsupported mode");
 if(audioMode==="narration"&&(!str(plan.audioRef)||!str(plan.alignmentRef)))fail("audio","narration requires audioRef and alignmentRef");
 if(spec!==undefined){
  if(!spec||typeof spec!=="object"||Array.isArray(spec))fail("spec","expected object");
  else{
   if(spec.fps!==fps)fail("spec","fps mismatch");
   if(!Array.isArray(spec.scenes)||!spec.scenes.length)fail("spec","expected nonempty scenes");
   else{
    const counts=spec.scenes.map(s=>Number.isFinite(s?.seconds)&&s.seconds>0?Math.round(s.seconds*spec.fps):NaN);
    if(counts.some(n=>!int(n)||n<1))fail("spec","each scene must have a positive safe integer frame count");
    else if(counts.reduce((n,c)=>n+c,0)!==totalFrames)fail("spec","duration mismatch");
   }
  }
 }
 if(!Array.isArray(beats)||!beats.length)fail("beats","expected nonempty array");
 if(!Array.isArray(shots)||!shots.length)fail("shots","expected nonempty array");
 const byId=new Map();
 const range=(x,where)=>{if(!int(x.start)||!int(x.end)||x.start<0||x.end<=x.start||x.end>totalFrames){fail(where,"invalid half-open frame range");return false;}return true;};
 let lastBeatEnd=0;
 for(const [i,b] of (Array.isArray(beats)?beats:[]).entries()){
  const where=`beats[${i}]`;
  if(!b||typeof b!=="object"){fail(where,"expected object");continue;}
  if(!str(b.id)||byId.has(b.id)){fail(where,"missing or duplicate id");continue;}
  byId.set(b.id,b);
  if(!str(b.message)||!str(b.evidence))fail(where,"message and evidence required (mark conceptual illustrations explicitly)");
  if(range(b,where)){if(b.start<lastBeatEnd)fail(where,"overlapping or unordered beats");lastBeatEnd=b.end;frames.add(b.start);frames.add(b.end-1);}
 }
 let cursor=0;
 const moves=["static","dolly-in","dolly-out","truck-left","truck-right","pan-left","pan-right","tilt-up","tilt-down","orbit","tracking","pedestal-up","pedestal-down","crane","zoom-in","zoom-out","dolly-zoom"];
 for(const [i,s] of (Array.isArray(shots)?shots:[]).entries()){
  const where=`shots[${i}]`;
  if(!s||typeof s!=="object"){fail(where,"expected object");continue;}
  if(!str(s.id)||seen.has(s.id))fail(where,"missing or duplicate id");seen.add(s.id);
  if(range(s,where)){if(s.start!==cursor)fail(where,"shot gap or overlap");cursor=s.end;frames.add(s.start);frames.add(Math.floor((s.start+s.end-1)/2));frames.add(s.end-1);}
  for(const k of ["purpose","visual","renderer","recipe"])if(!str(s[k]))fail(where,`${k} required`);
  const c=s.camera;
  if(!c||!moves.includes(c.movement)||!str(c.subject)||!str(c.startFraming)||!str(c.endFraming)||!["hold","linear","ease-in-out"].includes(c.speed))fail(where,"invalid explicit camera contract");
  else if(c.movement==="static"&&(c.speed!=="hold"||c.startFraming!==c.endFraming))fail(where,"static camera must hold framing");
  else if(c.movement!=="static"&&c.speed==="hold")fail(where,"moving camera cannot hold");
  if(!Array.isArray(s.cues)||!s.cues.length){fail(where,"at least one semantic cue required");continue;}
  for(const cue of s.cues){
   if(!cue||!str(cue.beatId)||!str(cue.action)||!int(cue.frame)){fail(where,"invalid cue");continue;}
   const b=byId.get(cue.beatId);
   if(!b){fail(where,`unknown beat ${cue.beatId}`);continue;}
   if(assigned.has(cue.beatId))fail(where,`duplicate beat ${cue.beatId}`);
   assigned.set(cue.beatId,s.id);
   if(b.start<s.start||b.end>s.end||cue.frame<b.start||cue.frame>=b.end)fail(where,`cue/beat outside shot or beat: ${cue.beatId}`);
   if(cue.frame>=s.start&&cue.frame<s.end)frames.add(cue.frame);
  }
 }
 if(cursor!==totalFrames)fail("shots","must cover full timeline");
 for(const id of byId.keys())if(!assigned.has(id))fail("beats",`uncovered beat ${id}`);
 return {ok:errors.length===0,errors,previewFrames:errors.length?[]:[...frames].sort((a,b)=>a-b)};
}
