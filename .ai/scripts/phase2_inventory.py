"""Inwentarz Phase 2: ile miejsc w kodzie dotyka tablic indeksowanych dobrem.

Skanuje .text CN.PLMOD.exe (bez patchy - interesuje nas kod oryginalny, bo patche
zmieniaja tylko natychmiastowe granic, nie displacementy) i liczy:

  A) operandy pamieciowe z displacementem rownym offsetowi pola w rekordzie:
     unit:         +0x21C (stan[]), +0x324, +0x328 (prod), +0x430 (consume), +0x538
     house_type:   +0x37C (revmap[]), +0x484 (logicproduction), +0x60 (stock cnt),
                   +0x64 (stock entries), +0x118 (stock qty)
  B) stale rozmiarow rekordow: 0xC58 (unit), 0x624 (house_type), 0x215E0 (tribe), 0x88 (job)

Wynik = gorna granica zakresu zmiany layoutu (kazde trafienie wymaga analizy, czy
baza to faktycznie wskaznik jednostki/budynku).

Uzycie:
    python .ai\\scripts\\phase2_inventory.py            # podsumowanie
    python .ai\\scripts\\phase2_inventory.py --samples  # + przyklady instrukcji
"""
import sys
from collections import Counter, defaultdict

import capstone

sys.stdout.reconfigure(encoding='utf-8')

EXE = r'G:\Games\CnMod 1.2\CN.PLMOD.exe'
BASE = 0x400000
SAMPLES = '--samples' in sys.argv

DISPS = {
    'unit +0x21C stan[]': 0x21C,
    'unit +0x324 (pole 4B)': 0x324,
    'unit +0x328 prod[]': 0x328,
    'unit +0x430 consume[]': 0x430,
    'unit +0x538 (za tablicami)': 0x538,
    'house +0x37C revmap[]': 0x37C,
    'house +0x484 logicproduction': 0x484,
    'house +0x60 stock count': 0x60,
    'house +0x64 stock entries': 0x64,
    'house +0x118 stock qty': 0x118,
}

CONSTS = {'0xC58 (stride unit)': 0xC58, '0x624 (stride house)': 0x624,
          '0x215E0 (stride tribe)': 0x215E0, '0x88 (stride job)': 0x88}

data = open(EXE, 'rb').read()

e_lfanew = int.from_bytes(data[0x3C:0x40], 'little')
nsec = int.from_bytes(data[e_lfanew + 6:e_lfanew + 8], 'little')
opt_size = int.from_bytes(data[e_lfanew + 20:e_lfanew + 22], 'little')
sec0 = e_lfanew + 24 + opt_size
lo = hi = 0
for i in range(nsec):
    s = sec0 + i * 40
    name = data[s:s + 8].rstrip(b'\x00').decode('latin-1')
    if name == '.text':
        vsize = int.from_bytes(data[s + 8:s + 12], 'little')
        vaddr = int.from_bytes(data[s + 12:s + 16], 'little')
        rsize = int.from_bytes(data[s + 16:s + 20], 'little')
        lo, hi = vaddr, vaddr + max(vsize, rsize)

md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
md.detail = True
md.skipdata = True

disp_hits = defaultdict(list)
const_hits = defaultdict(list)

for insn in md.disasm(data[lo:hi], BASE + lo):
    if insn.id == 0:
        continue
    # A) displacementy operandow pamieciowych
    for op in insn.operands:
        if op.type != capstone.x86.X86_OP_MEM:
            continue
        d = op.mem.disp & 0xFFFFFFFF
        if d in DISPS.values():
            disp_hits[d].append((insn.address, insn.mnemonic, insn.op_str))
        # disp + index*scale: interesuje nas takze [reg + idx*4 + 0x21C]
        for field, val in DISPS.items():
            if d == val and op.mem.index != 0:
                break
    # B) stale jako natychmiastowe
    for op in insn.operands:
        if op.type == capstone.x86.X86_OP_IMM and op.imm in CONSTS.values():
            const_hits[op.imm].append((insn.address, insn.mnemonic, insn.op_str))

print(f'.text: 0x{lo:X}..0x{hi:X} ({hi - lo} B)')
print()
print('=== A. displacementy pol rekordow (kazde trafienie do analizy) ===')
for name, val in DISPS.items():
    n = len(disp_hits[val])
    print(f'  +0x{val:03X}  {n:4d}   {name}')
    if SAMPLES:
        for a, mn, ops in disp_hits[val][:6]:
            print(f'         0x{a:08X}  {mn} {ops}')

print()
print('=== B. stale rozmiarow rekordow (stride) ===')
for name, val in CONSTS.items():
    n = len(const_hits[val])
    print(f'  0x{val:X}  {n:4d}   {name}')
    if SAMPLES:
        for a, mn, ops in const_hits[val][:8]:
            print(f'         0x{a:08X}  {mn} {ops}')

print()
print('RAZEM displacementow w grupie A:', sum(len(v) for v in disp_hits.values()))
