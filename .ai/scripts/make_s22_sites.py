"""Tworzy .ai/scripts/gen_phase2_s2_2_sites.py z s22_sitelist.txt."""
import re
import sys
from collections import defaultdict
from pathlib import Path

t = Path(r'G:\Games\CnMod 1.2\.ai\tmp\s2\s22_sitelist.txt').read_bytes().decode('utf-16')
stride = re.findall(r'\(0x([0-9A-F]{8}), \d+, "(\w+)"\),', t)
tables = re.findall(r'\(0x([0-9A-F]{8}), \d+, 0x([0-9A-F]+), 0x([0-9A-F]+), "(\w+)"\),', t)
pool = re.findall(r'\(0x([0-9A-F]{8}), \d+, 0x([0-9A-F]+)\),', t)

out = ['"""S2-2: strony patchy (VA) - skan capstone .text (20.12.2026)."""', '']
by = defaultdict(list)
for va, mn in stride:
    by[mn].append('0x' + va)
for mn in sorted(by):
    out.append('STRIDE_%s = [' % mn.upper())
    row = by[mn]
    for i in range(0, len(row), 6):
        out.append('    ' + ', '.join(row[i:i + 6]) + ',')
    out.append(']')
out.append('POOL = [%s]' % ', '.join('0x' + p[0] for p in pool))
tb = defaultdict(list)
for va, old, new, mn in tables:
    tb[(old, new)].append('0x' + va)
for (old, new), vas in sorted(tb.items()):
    out.append('TAB_%s_%s = [%s]' % (old, new, ', '.join(vas)))

p = Path(r'G:\Games\CnMod 1.2\.ai\scripts\gen_phase2_s2_2_sites.py')
p.write_text('\n'.join(out) + '\n', encoding='utf-8')
print('zapisano', p, 'linii', len(out), 'stride', {k: len(v) for k, v in by.items()}, 'tab', {k: len(v) for k, v in tb.items()})
