"""Skan 'wypelniaczy' tablic (push N + rep stosd) oraz odczytow map good->index.

Szuka w .text (po nalozeniu patchy):
  1. sekwencji: push <imm>; pop ecx; ... ; rep stosd  -> wypelnienie N dwordow
     (imm = liczba wpisow tablicy, raportowane z adresem i kontekstem),
  2. operandow pamieciowych z displacementem z listy DISPS (mapy dobra).
"""
import re
import sys
from collections import defaultdict

import capstone

sys.stdout.reconfigure(encoding='utf-8')

EXE = r'G:\Games\CnMod 1.2\CN.PLMOD.exe'
PATCHES = r'G:\Games\CnMod 1.2\etapa_gen\patches_ext.h'
BASE = 0x400000

DISPS = {
    'house +0x37C revmap': 0x37C,
    'house +0x4D8 prodmap': 0x4D8,
    'house +0x484 prod count': 0x484,
    'unit  +0x21C stan': 0x21C,
    'unit  +0x328 prod': 0x328,
    'unit  +0x430 cons': 0x430,
    'veh   +0x78  revmap': 0x78,
    'veh   +0x180 (po revmap)': 0x180,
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
lo = hi = 0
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

ins = []
for i in md.disasm(data[lo:hi], BASE + lo):
    if i.id == 0:
        continue
    ins.append(i)

print(f'instrukcji: {len(ins)}')
print()
print('=== 1. wypelniacze tablic: push <imm> ... rep stosd (imm <= 0x80) ===')
for k, i in enumerate(ins):
    if i.mnemonic != 'rep stosd':
        continue
    # cofnij sie max 8 instrukcji szukajac push imm8/imm32
    for j in range(k - 1, max(-1, k - 9), -1):
        p = ins[j]
        if p.mnemonic == 'push' and p.operands and p.operands[0].type == capstone.x86.X86_OP_IMM:
            v = p.operands[0].imm & 0xFFFFFFFF
            if v <= 0x80:
                ctx = ' | '.join(f'{q.mnemonic} {q.op_str}' for q in ins[max(0, j - 2):k + 1])
                print(f'  0x{i.address:08X}  N=0x{v:02X} ({v})   {ctx}')
            break
        if p.mnemonic in ('call', 'ret', 'jmp', 'rep stosd'):
            break

print()
print('=== 2. odczyty/zapisy map good->index (displacementy) ===')
hits = defaultdict(list)
for i in ins:
    for op in i.operands:
        if op.type == capstone.x86.X86_OP_MEM:
            d = op.mem.disp & 0xFFFFFFFF
            if d in DISPS.values():
                hits[d].append((i.address, i.mnemonic, i.op_str,
                                op.mem.base, op.mem.index, op.mem.scale))
for name, d in DISPS.items():
    lst = hits[d]
    print(f'  +0x{d:03X}  {len(lst):3d}  {name}')
    # pokaz tylko te z indeksem (mapy indeksowane dobrem)
    indexed = [x for x in lst if x[4] != 0]
    print(f'        z indeksem: {len(indexed)}')
    for a, mn, ops, b, idx, sc in indexed[:8]:
        print(f'          0x{a:08X}  {mn} {ops}')
