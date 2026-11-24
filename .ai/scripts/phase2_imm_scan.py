"""Skan immediate'ow 0x21C/0x328/0x430/0x37C/0x4D8 (adresowanie przez add/lea reg,imm)."""
import re
import sys

import capstone

sys.stdout.reconfigure(encoding='utf-8')

EXE = r'G:\Games\CnMod 1.2\CN.PLMOD.exe'
PATCHES = r'G:\Games\CnMod 1.2\etapa_gen\patches_ext.h'
BASE = 0x400000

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

WANT = {0x21C: 'unit+0x21C', 0x328: 'unit+0x328', 0x430: 'unit+0x430',
        0x37C: 'house+0x37C', 0x4D8: 'house+0x4D8', 0x484: 'house+0x484'}

for i in md.disasm(data[lo:hi], BASE + lo):
    if i.id == 0:
        continue
    for op in i.operands:
        if op.type == capstone.x86.X86_OP_IMM:
            v = op.imm & 0xFFFFFFFF
            if v in WANT:
                print(f'  0x{i.address:08X}  {i.mnemonic} {i.op_str}   [{WANT[v]} jako imm]')
