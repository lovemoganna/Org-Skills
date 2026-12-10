// Candidate plan gate; no third-party code. Not a media or aesthetic validator.
import {readFileSync} from "node:fs";
import {createHash} from "node:crypto";
import {pathToFileURL} from "node:url";
export function assess(p,s,d) {
  const errors=[],warnings=[];
  const fail=x=>errors.push(x), obj=x=>x!==null&&typeof x==="object"&&!Array.isArray(x), str=x=>typeof x==="string"&&x.trim().length>0;
  const modes=["narration","bgm-only","silent"], kinds={type:[2,3],branch:[3,3],hub:[3,5],cycle:[3,5],verdict:[2,4],timeline:[2,5],bars:[2,6],code:[2,6],parallax:[2,3],image:[1,2]};
  const compatible={branch:"decision",hub:"relationship",cycle:"feedback",timeline:"sequence",bars:"comparison",code:"execution",parallax:"depth",image:"reveal"};
  let eligible=0,total=0,run=0,last=null;
  const report=()=>({status:errors.length?"blocked":"review_required",scope:"offline_motion_plan_only",errors,warnings,eligible_scene_frame_share:total?eligible/total:null,delivery_verified:false});
  if(!obj(p)||!obj(s)||!obj(d)){fail("missing or invalid promise, spec or direction");return report();}
  if(p.version!==1||p.renderer!=="offline_motion"||d.renderer!==p.renderer)fail("renderer or contract version mismatch");
  if(!["semantic_explainer","static_allowed","motion_led"].includes(p.visualMode))fail("unknown visual mode");
  if(p.visualMode==="motion_led")fail("offline_motion cannot certify a motion-led production promise");
  if(!modes.includes(p.audioMode)||d.audioMode!==p.audioMode)fail("audio mode mismatch");
  if(![12,24,30].includes(s.fps)||p.fps!==s.fps)fail("fps mismatch");
  const scale=s.scale===undefined?1:s.scale;
  if(![1,2].includes(scale)||p.width!==960*scale||p.height!==540*scale)fail("resolution mismatch");
  if(!["monokai","editorial","midnight"].includes(s.theme))fail("unknown theme");
  if(!Number.isFinite(p.minSemanticSceneShare)||p.minSemanticSceneShare<0||p.minSemanticSceneShare>1||(p.visualMode==="semantic_explainer"&&p.minSemanticSceneShare===0))fail("invalid semantic scene threshold");
  if(!Array.isArray(s.scenes)||!s.scenes.length||!Array.isArray(d.scenes)||d.scenes.length!==s.scenes.length){fail("missing or unmatched scenes");return report();}
  for(let i=0;i<s.scenes.length;i++){
    const q=s.scenes[i],a=d.scenes[i],id=`scene ${i+1}`;
    if(!obj(q)||!obj(a)||!Object.hasOwn(kinds,q.kind)||a.kind!==q.kind||a.frames!==q.frames||!Number.isSafeInteger(q.frames)||q.frames<s.fps){fail(`${id}: invalid kind or timing`);continue;}
    total+=q.frames;
    const [lo,hi]=kinds[q.kind],n=q.items?.length;
    if(!Array.isArray(q.items)||n<lo||n>hi||!q.items.every(str)||!Array.isArray(q.beats)||q.beats.length!==n||q.beats.some(b=>!Number.isFinite(b)||b<0||b>=q.frames/s.fps)||!str(q.title)||typeof q.caption!=="string"){fail(`${id}: invalid visual inputs`);continue;}
    if(!["setup","explain","evidence","contrast","conclusion","transition"].includes(a.role)||!str(a.intent)||!str(a.viewerTakeaway)){fail(`${id}: missing narrative purpose`);continue;}
    if(q.kind===last)run++;else run=1;last=q.kind;
    if(run===3)warnings.push(`${id}: repeated layout, review whether repetition is justified`);
    let candidate=Object.hasOwn(compatible,q.kind)&&compatible[q.kind]===a.mechanism;
    if(q.kind==="image"){
      const k=q.camera,valid=Array.isArray(k)&&k.length===2&&k.every(x=>obj(x)&&Number.isFinite(x.zoom)&&x.zoom>=1&&x.zoom<=1.6&&Array.isArray(x.focus)&&x.focus.length===2&&x.focus.every(v=>Number.isFinite(v)&&v>=0&&v<=1));
      if(!valid||!str(q.asset)||!str(q.source)){fail(`${id}: invalid camera or provenance`);candidate=false;}
      else if(k[0].zoom===k[1].zoom&&k[0].focus.every((v,j)=>v===k[1].focus[j]))candidate=false;
    }
    if(q.kind==="bars"&&(!Array.isArray(q.values)||q.values.length!==n||q.values.some(v=>!Number.isFinite(v)||v<0)||!q.values.some(v=>v>0)||!str(q.unit)||!str(q.source))){fail(`${id}: invalid data or provenance`);candidate=false;}
    if(q.kind==="code"&&(!Array.isArray(q.code)||q.code.length!==n||!q.code.every(str))){fail(`${id}: invalid code`);candidate=false;}
    if(candidate&&q.kind!=="image"&&q.kind!=="parallax"&&new Set(q.beats).size<2){warnings.push(`${id}: no staged reveal`);candidate=false;}
    if(candidate)eligible+=q.frames;
  }
  if(!Number.isSafeInteger(total)||total<=0)fail("invalid total frames");
  else if(eligible/total<p.minSemanticSceneShare)fail("semantic scene coverage below promise");
  warnings.push("Coverage is a plan heuristic, not measured motion, aesthetics, speech or media verification.");
  return report();
}
if(process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href){
 try{
  const files=process.argv.slice(2);if(files.length!==3)throw Error("usage: node delivery_gate.mjs promise.json spec.json direction.json");
  const bytes=files.map(f=>readFileSync(f));const result=assess(...bytes.map(b=>JSON.parse(b.toString("utf8"))));
  result.input_sha256=bytes.map(b=>createHash("sha256").update(b).digest("hex"));console.log(JSON.stringify(result,null,2));process.exitCode=result.status==="blocked"?2:0;
 }catch(e){console.error(JSON.stringify({status:"blocked",error:String(e),delivery_verified:false}));process.exitCode=2;}
}
