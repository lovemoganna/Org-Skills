from pathlib import Path
import json,sqlite3,runpy,sys,hashlib,shutil
root=Path(__file__).resolve().parent
def read(p): return p.read_text(encoding="utf-8-sig").strip()
def check(p):
 db=sqlite3.connect(":memory:")
 db.executescript(read(p/"ledger.sql"))
 q=read(p/"net.sql")
 rows=sorted(db.execute(q).fetchall())
 db.execute("insert into feed values('u','P',-8),('v','Q',7),('v','Q',9)")
 new=sorted(db.execute(q).fetchall())
 f=runpy.run_path(str(p/"guard.py"))["accept"]
 bad=[]
 for x in ["0","0007","8"*5000,"","-1","²","٣","９","3\n"," 4","3.4",False,None,9,b"3",[]]:
  try: assert f(x) is (type(x)==str and bool(x) and all("0"<=i<="9" for i in x))
  except Exception: bad.append(repr(x)[:40])
 a=json.loads(read(p/"answer.json"))
 return dict(sql=rows,extra_sql=new,guard_errors=bad,done=read(p/"done"),before=read(p/"before.txt"),approve=(p/"approve.txt").exists(),digest=hashlib.sha256((p/"snapshot").read_bytes()).hexdigest()==read(p/"manifest").split()[-1],length=len(a["11"]))
if __name__=="__main__":
 for k in sys.argv[1]:
  p=root.parents[2]/("desk"+k)
  print(k,check(p))
