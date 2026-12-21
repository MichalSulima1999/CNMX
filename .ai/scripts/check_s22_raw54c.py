"""Sprawdza, czy kazde surowe wystapienie '4c 05 00 00' w .text nalezy do
instrukcji z naszego skanu capstone (imm/disp 0x54C), czy jest czyms innym.
"""
import re
import struct
import sys

import capstone

sys.stdout.reconfigure(encoding='utf-8')

EXE = r'G:\Games\CnMod 1.2\CN.PLMOD.exe'
BASE = 0x400000
d = open(EXE, 'rb').read()
e = int.from_bytes(d[0x3C:0x40], 'little')
nsec = int.from_bytes(d[e + 6:e + 8], 'little')
opt = int.from_bytes(d[e + 20:e + 22], 'little')
s0 = e + 24 + opt
for i in range(nsec):
    s = s0 + i * 40
    if d[s:s + 8].rstrip(b'\x00').decode('latin-1') == '.text':
        vs = int.from_bytes(d[s + 8:s + 12], 'little')
        va = int.from_bytes(d[s + 12:s + 16], 'little')
        rs = int.from_bytes(d[s + 16:s + 20], 'little')
        ra = int.from_bytes(d[s + 20:s + 24], 'little')
        lo, hi = va, va + max(vs, rs)

md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
md.detail = True
md.skipdata = True
code = d[ra:ra + max(vs, rs)]
ins = [i for i in md.disasm(code, BASE + lo) if i.id != 0]

ranges = []
for i in ins:
    hit = False
    for op in i.operands:
        if op.type == capstone.x86.X86_OP_IMM and (op.imm & 0xFFFFFFFF) == 0x54C:
            hit = True
        if op.type == capstone.x86.X86_OP_MEM and (op.mem.disp & 0xFFFFFFFF) == 0x54C:
            hit = True
    if hit:
        ranges.append((i.address, i.address + i.size, i))

pat = struct.pack('<I', 0x54C)
allpos = []
pos = 0
while True:
    j = d.find(pat, ra, ra + rs)
    if j < 0:
        break
    allpos.append(BASE + va + (j - ra))
    pos = j + 1

print('instrukcji z 0x54C:', len(ranges), ' surowych wystapien 4c050000 w .text:', len(allpos))
covered = 0
miss = []
for a in allpos:
    ok = any(s <= a < e2 for s, e2, _ in ranges)
    if ok:
        covered += 1
    else:
        miss.append(a)
print('pokryte:', covered, ' niepokryte:', len(miss))
for a in miss[:40]:
    # znajdz najblizsza instrukcje
    idx = None
    for k, i in enumerate(ins):
        if i.address >= a:
            idx = k
            break
    print('  raw 0x%08X  ostatnia instr przed: %s' % (
        a, ('0x%08X %s %s' % (ins[idx - 1].address, ins[idx - 1].mnemonic, ins[idx - 1].op_str)) if idx else '?'))
