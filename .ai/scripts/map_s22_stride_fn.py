"""Mapuje adresy z scan_s22_stride.txt na funkcje (z naglowkow pseudo plikow REA)."""
import bisect
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')

PSEUDO = Path(r'C:\Users\Michael1099\AppData\Local\Temp\opencode\game_pseudo_all\functions')
SCAN = Path(r'G:\Games\CnMod 1.2\.ai\tmp\s2\scan_s22_stride.txt')

ranges = []
for f in PSEUDO.glob('*.c'):
    head = f.read_text(encoding='utf-8', errors='replace')[:1200]
    m = re.search(r'// address: 0x([0-9a-f]+)', head)
    r = re.search(r'// range: 0x([0-9a-f]+)-0x([0-9a-f]+)', head)
    if m:
        a = int(m.group(1), 16)
        b = int(r.group(2), 16) if r else a
        ranges.append((a, b, f.stem))
ranges.sort()
starts = [r[0] for r in ranges]

def owner(addr):
    i = bisect.bisect_right(starts, addr) - 1
    if i >= 0 and ranges[i][0] <= addr <= ranges[i][1]:
        return ranges[i][2]
    # funkcja nie ma wlasnego pliku - podaj najblizsza ponizej z '?'
    if i >= 0:
        return ranges[i][2] + '+0x%X?' % (addr - ranges[i][0])
    return '?'

lines = SCAN.read_text(encoding='utf-8').splitlines()
out = []
for ln in lines:
    m = re.match(r'\s*0x([0-9A-Fa-f]{8})\s+(.*)$', ln)
    if m:
        addr = int(m.group(1), 16)
        out.append(f'{ln.strip():52s} {owner(addr)}')
    else:
        out.append(ln)

p = SCAN.with_name('scan_s22_stride_fn.txt')
p.write_text('\n'.join(out) + '\n', encoding='utf-8')
print('zapisano', p, 'funkcji w mapie:', len(ranges))
