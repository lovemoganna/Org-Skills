import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {validateShotPlan} from '../scripts/shot-plan.mjs';
const fixture=JSON.parse(readFileSync(new URL('../assets/shot-plan-example.json',import.meta.url),'utf8'));
function cases(fixture){
 return [
 ["valid",p=>{},true],["missing cue",p=>p.shots[1].cues=[],false],["gap",p=>p.shots[1].start=61,false],["overlap",p=>p.shots[1].start=59,false],["wrong cue frame",p=>p.shots[1].cues[0].frame=59,false],["duplicate beat",p=>p.shots[0].cues.push({...p.shots[0].cues[0]}),false],["missing evidence",p=>p.beats[0].evidence="",false],["invalid camera",p=>p.shots[1].camera.movement="shake",false],["static conflict",p=>p.shots[0].camera.speed="linear",false],["no alignment",p=>delete p.alignmentRef,false],["missing last shot",p=>p.shots.pop(),false],["invalid input",p=>p.beats[0]=null,false]
 ].map(([name,mutate,expected])=>{const p=JSON.parse(JSON.stringify(fixture));mutate(p);return {name,plan:p,expected};});
}
for(const c of cases(fixture))test(c.name,()=>assert.equal(validateShotPlan(c.plan).ok,c.expected));
test('spec mismatch',()=>assert.equal(validateShotPlan(fixture,{fps:24,scenes:[{seconds:4}]}).ok,false));
test('preview anchors',()=>assert.deepEqual(validateShotPlan(fixture).previewFrames,[0,12,29,59,60,72,89,119]));
