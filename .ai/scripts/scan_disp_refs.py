"""Inwentarz dostepow do stan[] (unit+0x21C) i kursora +0x218 w klastrze 0x44Bxxx.

Uzycie: python .ai\\tmp\\stan_sites.py [lo] [hi]
"""
import re
import sys

import capstone

sys.stdout.reconfigure(encoding='utf-8')

EXE = r'G:\Games\CnMod 1.2\CN.PLMOD.exe'
PATCHES = r'G:\Games\CnMod 1.2\etapa_gen\patches_ext.h'
BASE = 0x400000
lo = int(sys.argv[1], 16) if len(sys.argv) > 1 else 0x44B000
hi = int(sys.argv[2], 16) if len(sys.argv) > 2 else 0x44B800
if lo >= BASE:
    lo -= BASE
if hi >= BASE:
    hi -= BASE

data = bytearray(open(EXE, 'rb').read())
txt = open(PATCHES, encoding='utf-8', errors='replace').read()
for m in re.finditer(r'\{\s*0x([0-9A-Fa-f]+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*\{([^}]*)\}', txt):
    rva = int(m.group(1), 16)
    off = int(m.group(2))
    size = int(m.group(3))
    by = bytes(int(x, 16) for x in re.findall(r'0x([0-9A-Fa-f]{2})', m.group(4)))
    data[rva + off:rva + off + size] = by[:size]

md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
md.detail = True
md.skipdata = True

WANT = (0x218, 0x21C, 0x220)
for ins in md.disasm(bytes(data[lo:hi]), BASE + lo):
    if ins.id == 0:
        continue
    ds = [op.mem.disp & 0xffffffff for op in ins.operands
          if op.type == capstone.x86.X86_OP_MEM]
    if any(x in WANT for x in ds):
        print('  0x%08X  %-28s %s' % (ins.address, ins.mnemonic, ins.op_str))
