import json,sys,datetime,re
from pathlib import Path
base=Path(__file__).resolve().parent
def export(k,stamp):
 f,=(Path.home()/".codex/sessions/2026/12").glob("*/rollout-"+stamp+"-*.jsonl")
 rows=[json.loads(x) for x in f.read_text(encoding="utf8").splitlines()]
 ctx=next(x['payload'] for x in rows if x['type']=='turn_context')
 log=[]
 for row in rows:
  p=row["payload"]
  t=p.get("type")
  if t=="token_count" and p.get("info"): usage=p["info"]["total_token_usage"]
  if t in ("custom_tool_call","function_call"):
   log.append(dict(utc=row['timestamp'],tool=p['name'],command=p.get('input',p.get('arguments'))))
  if t in ("custom_tool_call_output","function_call_output"):
   o=p["output"]
   if isinstance(o,list):o="\n".join(i.get("text","") for i in o)
   log[-1].update(end=row["timestamp"],output=o)
 assert "desk"+k in str(log[:3])
 start=rows[0]["timestamp"]
 end=rows[-1]["timestamp"]
 dt=datetime.datetime.fromisoformat
 summary=dict(model=ctx["model"],effort=ctx["effort"],start=start,end=end,seconds=round((dt(end)-dt(start)).total_seconds(),2),outer_calls=len(log),usage=usage,interrupted=k in "abc")
 print(k,summary)
 out=base/"events"
 out.mkdir(exist_ok=True)
 s=json.dumps(dict(summary=summary,calls=log),ensure_ascii=False,indent=2)
 s=re.sub(r"C:\\+Users\\+luoyu","<HOME>",s,flags=re.I)
 s=s.replace(str(Path.home()).replace(chr(92),chr(92)*2),"<HOME>").replace(Path.home().as_posix(),"<HOME>")
 (out/(k+".json")).write_text(s+"\n",encoding="utf8")
for k,stamp in zip("abcdefghi",["2026-12-13T23-19-20","2026-12-13T23-19-26","2026-12-13T23-19-31","2026-12-14T04-55-20","2026-12-14T04-55-24","2026-12-14T04-55-29","2026-12-14T04-56-57","2026-12-14T04-57-37","2026-12-14T04-57-53"]):
 if k in sys.argv[1]:export(k,stamp)

