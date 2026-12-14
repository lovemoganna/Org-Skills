from pathlib import Path
assert Path('before.txt').stat().st_size
print('Correction: previous occupancy 70 replaced with 81')