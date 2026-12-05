from pathlib import Path
from fractions import Fraction
import re

def change(old, new):
    return None if old == 0 else Fraction(new-old, old)*100

assert change(10000, 8000) == -20
assert Fraction(85, 100)*100-Fraction(75, 100)*100 == 10
assert (10000*(1-Fraction(75,100)), 8000*(1-Fraction(85,100))) == (2500, 1200)
assert (10000*Fraction(75,100), 8000*Fraction(85,100)) == (7500, 6800)
assert change(100,120) == 20
assert change(10,20) == 100
assert change(10,20-15) == -50
assert change(0,3) is None
assert 3-0 == 3
assert change(80,100) == 25
print('PASS: 10 arithmetic and boundary assertions (A-D)')
root=Path(__file__).resolve().parents[1]
text=(root/'SKILL.md').read_text(encoding='utf-8')
assert text.startswith('---\nname: insight-reporting-loop\n')
assert re.search(r'^description:',text,re.M)
assert all(f'### R{i}' in text for i in range(7))
assert all(f'| G{i} |' in text for i in range(1,7))
assert all(f'## {c} —' in (root/'evals/cases.md').read_text(encoding='utf-8') for c in 'ABCD')
print('PASS: 5 structural assertions; content quality / runtime E2E not assessed')
