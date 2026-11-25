"""Mapa zajetosci dowolnego chunk'a tablicy (ahax) w save.

Uzycie: python .ai\\tmp\\ahax_density.py STRIDE_HEX [tag]
"""
import struct
import sys

sys.stdout.reconfigure(encoding='utf-8')

SAV = r'G:\Games\CnMod 1.2\Saves\singleplayer\savegames\user_003.sav'
d = open(SAV, 'rb').read()
want = int(sys.argv[1], 16)

pos = 0
found = None
while True:
    a = d.find(b'hoixahax', pos)
    if a < 0:
        break
    cnt, stride, nxt, wr, mn, mx = struct.unpack_from('<6I', d, a + 32)
    if stride == want:
        found = (a, cnt, stride, wr, mn, mx)
        break
    pos = a + 1
if not found:
    print('brak chunka o stride 0x%X' % want)
    sys.exit(1)

a, cnt, stride, wr, mn, mx = found
print('chunk @0x%X: count=%d stride=0x%X written=%d min=%d max=%d' % (a, cnt, stride, wr, mn, mx))
q = a + 56
recs = []
for k in range(wr):
    idx = struct.unpack_from('<I', d, q)[0]
    recs.append((idx, d[q + 4:q + 4 + stride]))
    q += 4 + stride
print('rekordow: %d\n' % len(recs))

nw = stride // 4
nz = [0] * nw
for idx, r in recs:
    for w in range(nw):
        if struct.unpack_from('<I', r, w * 4)[0]:
            nz[w] += 1

blocks = []
cur = None
for w in range(nw):
    empty = (nz[w] == 0)
    if cur and cur[2] == empty:
        cur[1] = w
    else:
        if cur:
            blocks.append(cur)
        cur = [w, w, empty]
blocks.append(cur)

print('=== bloki ZERO >= 32 B ===')
for lo, hi, empty in blocks:
    if empty and (hi - lo + 1) * 4 >= 32:
        print('  +0x%03X..+0x%03X  (%d B)' % (lo * 4, hi * 4 + 3, (hi - lo + 1) * 4))
print()
print('=== mapa skrocona ===')
for lo, hi, empty in blocks:
    print('  +0x%03X..+0x%03X  %-5s %4d B  %s' % (
        lo * 4, hi * 4 + 3, 'ZERO' if empty else 'dane', (hi - lo + 1) * 4,
        '' if empty else 'max nz=%d' % max(nz[lo:hi + 1])))
