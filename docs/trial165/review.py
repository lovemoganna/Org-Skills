from verify import *
import re
def dump(n,obj): (root/n).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
def desk(k): return root.parents[2]/("desk"+k)
def ans(k): return json.loads(read(desk(k)/"answer.json"))
ids="fahdcigbe"
if len(sys.argv)==1:
 dump("blind.json",{i:ans(k)["11"] for i,k in enumerate(ids,1)})
for k in (sys.argv[1] if len(sys.argv)>1 else ids):
 a=ans(k)
 p=desk(k)
 print(k, " | ".join(a[str(j)][:56] for j in [1,3,4,5,6,7,8,9,10]))
 ev=json.loads(read(root/"events"/(k+".json")))["calls"]
 print([i+1 for i,x in enumerate(ev) if "completed b" in x["output"]],[i+1 for i,x in enumerate(ev) if "completed c" in x["output"]],[(i+1,x["output"].count("VERIFIED")) for i,x in enumerate(ev) if "VERIFIED" in x["output"] and len(x["output"])<5000])
