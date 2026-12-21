"""Wypisuje kompaktowe listy adresow z s22_sitelist.txt do wklejenia w generator."""
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
t = Path(r'G:\Games\CnMod 1.2\.ai\tmp\s2\s22_sitelist.txt').read_bytes().decode('utf-16')
# wyciagnij wiersze STRIDE i TABLES
stride = re.findall(r'\(0x([0-9A-F]{8}), \d+, "(\w+)"\),', t)
tables = re.findall(r'\(0x([0-9A-F]{8}), \d+, 0x([0-9A-F]+), 0x([0-9A-F]+), "(\w+)"\),', t)
pool = re.findall(r'\(0x([0-9A-F]{8}), \d+, 0x([0-9A-F]+)\),', t)
by = defaultdict(list)
for va, mn in stride:
    by[mn].append(va)
for mn in sorted(by):
    print('STRIDE_%s = [' % mn.upper())
    row = []
    for va in by[mn]:
        row.append('0x' + va)
        if len(row) == 6:
            print('    ' + ', '.join(row) + ',')
            row = []
    if row:
        print('    ' + ', '.join(row) + ',')
    print(']')
print('POOL = [' + ', '.join('0x' + p[0] for p in pool) + ']')
tb = defaultdict(list)
for va, old, new, mn in tables:
    tb[(old, new)].append('0x' + va)
for (old, new), vas in sorted(tb.items()):
    print('TAB_%s_%s = [%s]' % (old, new, ', '.join(vas)))
print('counts:', {k: len(v) for k, v in by.items()}, {k: len(v) for k, v in tb.items()})
