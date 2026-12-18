import {readFileSync} from 'node:fs';
import {validateShotPlan} from './shot-plan.mjs';
try {
 const [planPath,specPath,...extra]=process.argv.slice(2);
 if(!planPath||extra.length)throw Error('Usage: node scripts/check-shot-plan.mjs PLAN.json [VideoSpec.json]');
 const read=p=>JSON.parse(readFileSync(p,'utf8'));
 const result=validateShotPlan(read(planPath),specPath?read(specPath):undefined);
 console.log(JSON.stringify(result,null,2));
 if(!result.ok)process.exitCode=1;
}catch(e){console.error(e.message);process.exitCode=1;}
