"""S2-2 inwentarz: odwolania do stalej rekordu instancji pojazdu 0x54C
oraz offsetow tablic kontenera (+0x338, +0x37A, +0x3BC), + 0x42360 (200*0x54C).

Skanuje .text po nalozeniu patchy z etapa_gen/patches_ext.h (stan po S2-1),
wyciaga wszystkie instrukcje z immediate/disp == CONST, grupuje po formie
i wypisuje liste z kontekstem (mnemonic + operandy). Wynik do pliku.
"""
import re
import sys
from collections import Counter, defaultdict

import capstone

sys.stdout.reconfigure(encoding='utf-8')

EXE = r'G:\Games\CnMod 1.2\CN.PLMOD.exe'
PATCHES = r'G:\Games\CnMod 1.2\etapa_gen\patches_ext.h'
BASE = 0x400000

CONSTS = {
    '0x54C': 0x54C,
    '0x42360': 0x42360,
    '0x338': 0x338,
    '0x37A': 0x37A,
    '0x3BC': 0x3BC,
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

out = []
for name, val in CONSTS.items():
    forms = Counter()
    sites = []
    for i in ins:
        hit = False
        for op in i.operands:
            if op.type == capstone.x86.X86_OP_IMM and (op.imm & 0xFFFFFFFF) == val:
                hit = True
            if op.type == capstone.x86.X86_OP_MEM and (op.mem.disp & 0xFFFFFFFF) == val:
                hit = True
        if hit:
            forms[i.mnemonic] += 1
            sites.append(i)
    out.append(f'=== {name}  razem {len(sites)}  formy: {dict(forms)}')
    for i in sites:
        out.append(f'  0x{i.address:08X}  {i.mnemonic:8s} {i.op_str}')

p = r'G:\Games\CnMod 1.2\.ai\tmp\s2\scan_s22_stride.txt'
open(p, 'w', encoding='utf-8').write('\n'.join(out) + '\n')
print('\n'.join(out[:4]))
print('zapisano', p, 'linii', len(out))
