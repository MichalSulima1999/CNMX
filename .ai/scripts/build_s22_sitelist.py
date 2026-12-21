"""Buduje liste stron S2-2 z .ai/tmp/s2/scan_s22_stride.txt + bajtow EXE."""
import re
import struct
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')

EXE = Path(r'G:\Games\CnMod 1.2\CN.PLMOD.exe')
SCAN = Path(r'G:\Games\CnMod 1.2\.ai\tmp\s2\scan_s22_stride.txt')
d = EXE.read_bytes()

EXCL_STRIDE = {0x4C1F3D, 0x4C2153, 0x4C2DFB, 0x4C2E60}
EXCL_DISP = {0x41A276, 0x44A771, 0x44AF35, 0x44B72F, 0x4C4FD8}
KEEP_MANIFEST = {0x44B829}

TABLES = {0x338: 0x54C, 0x37A: 0x5CB, 0x3BC: 0x64A}

def ins_bytes(va):
    # wystarczy 16 B - instukcje <= 10 B
    return d[va - 0x400000: va - 0x400000 + 16]

out = []
sec = None
for ln in SCAN.read_text(encoding='utf-8').splitlines():
    if ln.startswith('==='):
        sec = int(ln.split()[1], 16) if '0x' in ln.split()[1] else None
        sec = int(re.search(r'0x([0-9A-Fa-f]+)', ln).group(1), 16)
        continue
    m = re.match(r'\s*0x([0-9A-Fa-f]{8})\s+(\S+)\s+(.*)$', ln)
    if not m or sec is None:
        continue
    va = int(m.group(1), 16)
    mn = m.group(2)
    ops = m.group(3).strip()
    if sec == 0x54C and va in EXCL_STRIDE:
        continue
    if sec in (0x338, 0x37A, 0x3BC) and (va in EXCL_DISP or va in KEEP_MANIFEST):
        continue
    if sec == 0x42360:
        new = 0x55280
        desc = 'S2-2: pool 200 x 0x6D0 = 0x55280 (nowa gra, alloc)'
    elif sec == 0x54C:
        new = 0x6D0
        desc = 'S2-2: stride instancji pojazdu 0x54C->0x6D0 (%s)' % mn
    else:
        new = TABLES[sec]
        desc = 'S2-2: tablica kontenera +0x%X->+0x%X (%s)' % (sec, new, mn)
    ib = ins_bytes(va)
    pat = struct.pack('<I', sec)
    idx = ib.find(pat)
    if idx < 0 or ib.find(pat, idx + 1) >= 0:
        print('BLAD unikalnosci wzorca @0x%X mn=%s ops=%s bytes=%s' % (va, mn, ops, ib[:12].hex()))
        continue
    out.append((va, idx, sec, new, mn, desc))

print('stron:', len(out))
print('STRIDE = [')
for va, idx, old, new, mn, desc in out:
    if old == 0x54C:
        print('    (0x%08X, %d, "%s"),' % (va, idx, mn))
print(']')
print('POOL = [')
for va, idx, old, new, mn, desc in out:
    if old == 0x42360:
        print('    (0x%08X, %d, 0x%X),' % (va, idx, new))
print(']')
print('TABLES = [')
for va, idx, old, new, mn, desc in out:
    if old in TABLES:
        print('    (0x%08X, %d, 0x%X, 0x%X, "%s"),' % (va, idx, old, new, mn))
print(']')
# podsumowanie
from collections import Counter
print(Counter(o for _, _, o, _, _, _ in out))
