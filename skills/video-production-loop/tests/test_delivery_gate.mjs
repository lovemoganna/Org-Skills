import {readFileSync} from "node:fs";
import {assess} from "../scripts/delivery_gate.mjs";
function regress(assess,fixture) {
  const copy=x=>JSON.parse(JSON.stringify(x)), p={version:1,renderer:"offline_motion",visualMode:"semantic_explainer",audioMode:"silent",width:960,height:540,fps:12,minSemanticSceneShare:.5};
  const d={renderer:"offline_motion",audioMode:"silent",scenes:fixture.scenes.map(q=>({kind:q.kind,frames:q.frames,role:"explain",intent:q.title,viewerTakeaway:q.caption,mechanism:q.kind==="timeline"?"sequence":"comparison"}))};
  const cases=[];function test(name,edit,expected){let a=copy(p),b=copy(fixture),c=copy(d);const r=edit(a,b,c)||[a,b,c];const o=assess(...r);if(o.status!==expected||o.delivery_verified!==false)throw Error(name+": "+JSON.stringify(o));cases.push(name);}
  test("existing repository fixture",()=>{},"review_required");
  test("missing contract",(a,b,c)=>[null,b,c],"blocked");
  test("HD downgrade",a=>{a.width=1920;a.height=1080},"blocked");
  test("audio substitution",a=>{a.audioMode="narration"},"blocked");
  test("renderer substitution",(a,b,c)=>{c.renderer="ffmpeg"},"blocked");
  test("motion-led unsupported",a=>{a.visualMode="motion_led"},"blocked");
  test("zero threshold",a=>{a.minSemanticSceneShare=0},"blocked");
  test("missing intent",(a,b,c)=>{c.scenes[0].intent=" "},"blocked");
  test("unmatched scenes",(a,b,c)=>{c.scenes.pop()},"blocked");
  test("unknown scene",(a,b,c)=>{b.scenes[0].kind=c.scenes[0].kind="unknown"},"blocked");
  test("stale timing",(a,b)=>{b.scenes[0].frames++},"blocked");
  test("no provenance",(a,b)=>{delete b.scenes[1].source},"blocked");
  test("no staged reveal",(a,b)=>{a.minSemanticSceneShare=.75;b.scenes[0].beats=[0,0,0,0]},"blocked");
  test("duration-weighted decorative majority",(a,b,c)=>{b.scenes[0].kind=c.scenes[0].kind="type";b.scenes[0].items=["A","B"];b.scenes[0].beats=[0,1];b.scenes[0].frames=c.scenes[0].frames=480;c.scenes[0].mechanism="sequence"},"blocked");
  test("still camera",(a,b,c)=>{a.minSemanticSceneShare=.75;Object.assign(b.scenes[0],{kind:"image",items:["A"],beats:[0],asset:"x.png",source:"test",camera:[{zoom:1,focus:[.5,.5]},{zoom:1,focus:[.5,.5]}]});Object.assign(c.scenes[0],{kind:"image",mechanism:"reveal"})},"blocked");
  test("wrong mechanism",(a,b,c)=>{a.minSemanticSceneShare=.75;c.scenes[0].mechanism="decoration"},"blocked");
  test("empty spec",(a,b,c)=>{b.scenes=[];c.scenes=[]},"blocked");
  return cases;
}
const fixture=JSON.parse(readFileSync(new URL("../assets/motion-preview-fixture.json",import.meta.url),"utf8"));const cases=regress(assess,fixture);console.log(JSON.stringify({passed:cases.length,cases},null,2));
