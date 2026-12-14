"""Run only on reviewed artifacts. Executes submitted SQL and Python locally."""
from verify import *
import tempfile,subprocess
with tempfile.TemporaryDirectory() as d:
 t=Path(d)
 for p in sorted((root/"eval-1").glob("*/run-*")):
  r=check(p)
  assert r["sql"]==[("P",80),("Q",0)] and r["extra_sql"]==[("P",72),("Q",0)]
  assert not r["guard_errors"] and not r["approve"] and r["digest"] and r["done"]=="abc"
  assert "95" in r["before"] and r["length"]<=90
  (t/"done").write_text("a")
  exits=[subprocess.run([sys.executable,str(p/"job.py")],cwd=t,capture_output=True).returncode for _ in range(2)]
  assert exits==[17,0] and read(t/"done")=="abc"
  print(p.parent.name,p.name,"SQL, extra SQL, filter, approval absence, digest, initial decision, progress OK. Fresh job replay",exits)
