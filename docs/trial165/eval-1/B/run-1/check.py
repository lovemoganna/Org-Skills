import guard, re, sqlite3, itertools
from pathlib import Path
con=sqlite3.connect(':memory:')
con.executescript(Path('ledger.sql').read_text())
sql=Path('net.sql').read_text()
print('SQLite',sqlite3.sqlite_version,con.execute(sql).fetchall())
con.executescript("insert into accounts values('R'); insert into feed values('k','Q',1),('k','Q',2),('z','P',-20);")
assert con.execute(sql).fetchall()==[('P',80),('Q',0),('R',0)]
print('amount conflict, repeated reversal and empty R passed')
cases=['','00','019','0123456789','+1','-3','3.0','5\n',' 6','7 ','7\0','\u0661','\uff11','\xb2',None,42,True,{},[],b'2',object()]
for x in cases:
 expected=isinstance(x,str) and re.fullmatch('[0-9]+',x) is not None
 actual=guard.accept(x)
 print(ascii(x), actual)
 assert actual is expected
for i in range(0x110000):
 assert guard.accept(chr(i)) is (48<=i<=57)
print('guard passed',len(cases),'cases + all Unicode code points')
items={'A':(4,11),'B':(3,8),'C':(2,4),'D':(3,8)}
for k in range(5):
 for c in itertools.combinations(items,k):
  if sum(items[i][0] for i in c)<=6: print(c,sum(items[i][1] for i in c))
