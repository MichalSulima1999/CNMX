"""Klasyfikuje wszystkie odwolania do stalej 0xC58 (stride rekordu unit) w .text.

Uzycie: python .ai\\tmp\\stride_sites.py [wartosc_hex]
"""
import re
import sys

import capstone

sys.stdout.reconfigure(encoding='utf-8')

EXE = r'G:\Games\CnMod 1.2\CN.PLMOD.exe'
PATCHES = r'G:\Games\CnMod 1.2\etapa_gen\patches_ext.h'
BASE = 0x400000
IVAL = int(sys.argv[1], 16) if len(sys.argv) > 1 else 0xC58

data = bytearray(open(EXE, 'rb').read())
txt = open(PATCHES, encoding='utf-8', errors='replace').read()
for m in re.finditer(r'\{\s*0x([0-9A-Fa-f]+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*\{([^}]*)\}', txt):
    rva = int(m.group(1), 16)
    off = int(m.group(2))
    size = int(m.group(3))
    by = bytes(int(x, 16) for x in re.findall(r'0x([0-9A-Fa-f]{2})', m.group(4)))
    data[rva + off:rva + off + size] = by[:size]

# w tym binarce offset pliku == RVA
lo, hi = 0x1000, 0xF3000
code = bytes(data[lo:hi])
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
md.detail = True
md.skipdata = True

hits = []
for ins in md.disasm(code, BASE + lo):
    if ins.id == 0:
        continue
    found = False
    for op in ins.operands:
        if op.type == capstone.x86.X86_OP_IMM and (op.imm & 0xffffffff) == IVAL:
            hits.append((ins.address, ins.mnemonic, ins.op_str))
            found = True
            break
    if not found:
        if any(op.type == capstone.x86.X86_OP_MEM and (op.mem.disp & 0xffffffff) == IVAL
               for op in ins.operands):
            hits.append((ins.address, 'DISP:' + ins.mnemonic, ins.op_str))

kinds = {}
for a, mn, ops in hits:
    if mn.startswith('DISP:'):
        k = 'displacement +0x%X' % IVAL
    elif mn == 'imul':
        k = 'imul  (baza + i*0x%X)' % IVAL
    elif mn == 'add':
        k = 'add   (przesuniecie wskaznika)'
    elif mn == 'push':
        k = 'push  (argument: alokacja / deskryptor)'
    elif mn == 'mov':
        k = 'mov   (stala do rejestru/pamieci)'
    else:
        k = mn
    kinds.setdefault(k, []).append((a, mn, ops))

print('stala 0x%X: %d trafien w .text' % (IVAL, len(hits)))
print()
for k in sorted(kinds, key=lambda x: -len(kinds[x])):
    v = kinds[k]
    print('%-42s %3d' % (k, len(v)))
    for a, mn, ops in v:
        print('    0x%08X  %-10s %s' % (a, mn, ops))
    print()
