"""Triage: wszystkie odwolania do stalej rozmiaru rekordu, z kontekstem.

Uzycie: python .ai\\scripts\\phase2_triage.py 624
        python .ai\\scripts\\phase2_triage.py 1DC
        python .ai\\scripts\\phase2_triage.py 30BDC
"""
import re
import sys

import capstone

sys.stdout.reconfigure(encoding='utf-8')

EXE = r'G:\Games\CnMod 1.2\CN.PLMOD.exe'
PATCHES = r'G:\Games\CnMod 1.2\etapa_gen\patches_ext.h'
BASE = 0x400000

VAL = int(sys.argv[1], 16)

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

n = 0
for k, i in enumerate(ins):
    hit_imm = any(op.type == capstone.x86.X86_OP_IMM and (op.imm & 0xFFFFFFFF) == VAL
                  for op in i.operands)
    hit_mem = any(op.type == capstone.x86.X86_OP_MEM and (op.mem.disp & 0xFFFFFFFF) == VAL
                  for op in i.operands)
    if not (hit_imm or hit_mem):
        continue
    n += 1
    kind = 'IMM' if hit_imm else 'DISP'
    ctx = ' ; '.join(f'{q.mnemonic} {q.op_str}' for q in ins[max(0, k - 3):k])
    nxt = ' ; '.join(f'{q.mnemonic} {q.op_str}' for q in ins[k + 1:k + 3])
    print(f'{n:3d}. 0x{i.address:08X} [{kind}] {i.bytes.hex():<20s} {i.mnemonic} {i.op_str}')
    print(f'      przed: {ctx}')
    print(f'      po:    {nxt}')
print(f'\nrazem: {n}')
