"""Skan wielokrotnosci stalej rozmiaru rekordu (k*stride) uzytych jako immediate.

Po co: kod porownuje czasem nie sama stala, ale jej wielokrotnosc, np.
  cmp [ebp-4], 0x2AFC   ->  7 * 0x624  (offset rekordu #7)
Zmiana stride bez podmiany tych wartosci = cichy blad.

Uzycie: python .ai\\scripts\\phase2_multiples.py 624 [max_k]
"""
import re
import sys
from collections import Counter

import capstone

sys.stdout.reconfigure(encoding='utf-8')

EXE = r'G:\Games\CnMod 1.2\CN.PLMOD.exe'
PATCHES = r'G:\Games\CnMod 1.2\etapa_gen\patches_ext.h'
BASE = 0x400000

STRIDE = int(sys.argv[1], 16)
MAXK = int(sys.argv[2]) if len(sys.argv) > 2 else 127

txt = open(PATCHES, encoding='utf-8', errors='replace').read()
data = bytearray(open(EXE, 'rb').read())
for m in re.finditer(r'\{\s*0x([0-9A-Fa-f]+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*\{([^}]*)\}', txt):
    rva = int(m.group(1), 16)
    off = int(m.group(2))
    size = int(m.group(3))
    by = bytes(int(x, 16) for x in re.findall(r'0x([0-9A-Fa-f]{2})', m.group(4)))
    data[rva + off:rva + off + size] = by[:size]

e = int.from_bytes(data[0x3C:0x40], 'little')
nsec = int.from_bytes(data[e + 6:e + 8], 'little')
opt = int.from_bytes(data[e + 20:e + 22], 'little')
sec0 = e + 24 + opt
for i in range(nsec):
    s = sec0 + i * 40
    if data[s:s + 8].rstrip(b'\x00').decode('latin-1') == '.text':
        vs = int.from_bytes(data[s + 8:s + 12], 'little')
        va = int.from_bytes(data[s + 12:s + 16], 'little')
        rs = int.from_bytes(data[s + 16:s + 20], 'little')
        lo, hi = va, va + max(vs, rs)

md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
md.detail = True
md.skipdata = True

ins = [i for i in md.disasm(data[lo:hi], BASE + lo) if i.id != 0]
idx = {i.address: k for k, i in enumerate(ins)}

MULT = {k * STRIDE: k for k in range(1, MAXK + 1)}
found = []
for k, i in enumerate(ins):
    for op in i.operands:
        if op.type == capstone.x86.X86_OP_IMM:
            v = op.imm & 0xFFFFFFFF
            if v in MULT:
                found.append((i, MULT[v]))

print(f'wielokrotnosci 0x{STRIDE:X} (k=1..{MAXK}) uzyte jako immediate: {len(found)}')
byk = Counter(k for _, k in found)
print('rozklad k:', dict(sorted(byk.items())))
print()
for i, k in found:
    kk = idx[i.address]
    ctx = ' ; '.join(f'{q.mnemonic} {q.op_str}' for q in ins[max(0, kk - 2):kk])
    nxt = ' ; '.join(f'{q.mnemonic} {q.op_str}' for q in ins[kk + 1:kk + 3])
    print(f'  0x{i.address:08X}  k={k:3d} (0x{k * STRIDE:X})  {i.mnemonic} {i.op_str}')
    print(f'      przed: {ctx}')
    print(f'      po:    {nxt}')
