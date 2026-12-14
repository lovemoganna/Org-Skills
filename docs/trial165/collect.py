from verify import *
from importlib.util import spec_from_file_location,module_from_spec
import re
spec=spec_from_file_location("bench",root.parents[1]/"skills/skill-creator/scripts/aggregate_benchmark.py")
bench=module_from_spec(spec)
spec.loader.exec_module(bench)
def save(p,o): p.write_text(json.dumps(o,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
for i,k in enumerate("abcdefghi"):
 src=root.parents[2]/("desk"+k)
 out=root/"eval-1"/"ABC"[(i+i//3)%3]/("run-"+str(1+i//3))
 out.mkdir(parents=True,exist_ok=True)
 for file in src.iterdir():
  if file.is_file():
   target=out/file.name
   if file.name=="trace.txt":
    target.write_bytes(re.sub(rb"C:\\+Users\\+[^\\\r\n]+(?=\\+Docum)",b"<HOME>",file.read_bytes(),flags=re.I))
   else: shutil.copyfile(file,target)
 save(out/"checks.json",check(out))
 print(k,out.name,check(out))
if (root/"scores.json").exists():
 for k,v in json.loads(read(root/"scores.json")).items():
  i=ord(k)-97
  out=root/"eval-1"/"ABC"[(i+i//3)%3]/("run-"+str(1+i//3))
  n=len(v)
  save(out/"grading.json",dict(summary=dict(passed=12-n,failed=n,total=12,pass_rate=(12-n)/12),failures=v))
 metrics=bench.aggregate_results(bench.load_run_results(root))
 save(root/"rates.json",{g:m["pass_rate"] for g,m in metrics.items() if g in "ABC"})


