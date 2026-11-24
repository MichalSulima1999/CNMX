"""Klasyfikacja odwolan do stalych rozmiaru rekordu (stride).

Dla kazdej stalej podaje instrukcje i forme uzycia (imul/add/push/cmp/mov),
zeby ocenic, czy podmiana immediate jest mechaniczna i czy nie ma falszywych trafien.
"""
import re
import sys
from collections import Counter

import capstone

sys.stdout.reconfigure(encoding='utf-8')

EXE = r'G:\Games\CnMod 1.2\CN.PLMOD.exe'
PATCHES = r'G:\Games\CnMod 1.2\etapa_gen\patches_ext.h'
BASE = 0x400000

CONSTS = {
    'unit 0xC58': 0xC58,
    'house 0x624': 0x624,
    'veh 0x1DC': 0x1DC,
    'house-alloc 0x30BDC (127*0x624)': 0x30BDC,
}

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

for name, val in CONSTS.items():
    forms = Counter()
    sites = []
    for i in ins:
        hit = False
        for op in i.operands:
            if op.type == capstone.x86.X86_OP_IMM and (op.imm & 0xFFFFFFFF) == val:
                hit = True
        # disp pamieciowy (np. [esi+0xC58]) tez sie liczy
        for op in i.operands:
            if op.type == capstone.x86.X86_OP_MEM and (op.mem.disp & 0xFFFFFFFF) == val:
                hit = True
        if not hit:
            continue
        forms[i.mnemonic] += 1
        sites.append(i)
    print(f'=== 0x{val:X}  {name}  razem {len(sites)}')
    print('    formy:', dict(forms))
    # pokaz nietypowe (nie imul/add/push/cmp/mov)
    odd = [i for i in sites if i.mnemonic not in ('imul', 'add', 'push', 'cmp', 'mov', 'lea', 'sub', 'dec', 'inc')]
    for i in odd[:10]:
        print(f'    nietypowe: 0x{i.address:08X}  {i.mnemonic} {i.op_str}')
    print()
