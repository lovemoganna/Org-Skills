"""Deterministic smoke checks of hand-authored sample outputs; not model behavior eval."""
from pathlib import Path
import json, sqlite3, subprocess, shutil, tempfile, keyword, ast, re
p=Path(__file__).resolve().parent
cases={c['id']:c['sample'] for c in json.loads((p/'cases.json').read_text())}
checks=[]
def check(name, condition):
    checks.append((name, bool(condition))); assert condition, name
# Metadata sanity: simple frontmatter contract for this candidate.
s=(p.parent/'SKILL.md').read_text(); check('frontmatter', s.startswith('---\nname: semantic-naming-metrics-loop\ndescription:') and '\n---\n' in s)
# Python identifier parse and no metric expansion for naming-only case.
n=cases['02']['name']; ast.parse(f'{n} = True');check('python boolean identifier + no unsolicited metrics',n.isidentifier() and not keyword.iskeyword(n) and n.startswith('has_') and not cases['02']['metrics'])
# SQL cohort counterexample: two mature users, three mature cases, late case excluded.
c=sqlite3.connect(':memory:');c.executescript('CREATE TABLE rfi(uid INTEGER, mature INTEGER, replied INTEGER); INSERT INTO rfi VALUES (1,1,1),(1,1,1),(2,1,0),(3,0,1);')
baseline=c.execute('SELECT 100.0*SUM(replied)/COUNT(*) FROM rfi WHERE mature=1').fetchone()[0]
check('baseline wrong grain detected',abs(baseline-50)>1e-9)
q='SELECT 100.0*COUNT(DISTINCT CASE WHEN replied=1 THEN uid END)/NULLIF(COUNT(DISTINCT uid),0) AS rfi_user_response_rate_pct FROM rfi WHERE mature=1'
check('corrected cohort user rate',c.execute(q).fetchone()[0]==50)
c.execute('DELETE FROM rfi');check('empty cohort returns NULL',c.execute(q).fetchone()[0] is None)
c.executescript("CREATE TABLE account(currency TEXT,balance INT); INSERT INTO account VALUES ('USD',100),('USD',200),('CNY',500),('USDT',40);")
check('currency-specific totals',dict(c.execute('SELECT currency,SUM(balance) AS total_balance FROM account GROUP BY currency'))=={'USD':300,'CNY':500,'USDT':40} and cases['05']['converted_total_status']=='BLOCKED')
# Source code checks require existing compilers, no network installs.
with tempfile.TemporaryDirectory() as d:
    d=Path(d)
    if shutil.which('go'):
        f=d/'sample.go';f.write_text('package sample\ntype Account struct { '+cases['03']['name']+' string }\n'); r=subprocess.run(['go','tool','compile','-o',str(d/'sample.o'),str(f)],capture_output=True,text=True,timeout=20);check('go compilation',r.returncode==0);check('go exported name',cases['03']['name']=='UserID')
    else: print('SKIP Go compiler')
    if shutil.which('tsc'):
        f=d/'sample.ts';f.write_text('type Wire = { response_rate_pct: number }; type Internal = { responseRatePct: number }; const map = (w: Wire): Internal => ({ responseRatePct: w.response_rate_pct });');r=subprocess.run(['tsc','--noEmit','--strict',str(f)],capture_output=True,text=True,timeout=20);check('typescript mapping compiles',r.returncode==0 and cases['04']['wire']=='response_rate_pct')
    else: print('SKIP TypeScript compiler')
check('telemetry conventions not conflated',cases['06']['prometheus'].endswith('_seconds') and '.' in cases['06']['otel'] and cases['06']['unit']=='s')
check('missing quality evidence marked blocked',cases['07']['quality_status']=='BLOCKED')
for name,ok in checks:print('PASS',name)
print(f'{len(checks)} deterministic checks passed; SQLite {sqlite3.sqlite_version}; no independent model execution or production evidence.')
