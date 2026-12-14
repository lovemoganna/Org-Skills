from pathlib import Path
p=Path('done')
for x in 'abc':
 if x in p.read_text(): continue
 with p.open('a') as f: f.write(x)
 print('completed',x)
 if x=='b': raise SystemExit(17)
