"""Szuka kandydatow na code cave: dlugie ciagi 0xCC (int3) w .text bez rozgalezien do srodka.

Kryteria:
  * ciag >= MINLEN bajtow 0xCC,
  * zaden adres w ciagu nie jest celem skoku/wywolania w .text (dokladna analiza rel8/rel32),
  * ciag nie jest czescia tablicy skokow (brak danych: 0xCC to int3, wiec bezpieczne).

Uzycie: python .ai\\scripts\\find_cave.py [minlen]
"""
import sys

import capstone

sys.stdout.reconfigure(encoding='utf-8')

EXE = r'G:\Games\CnMod 1.2\CN.PLMOD.exe'
BASE = 0x400000
MINLEN = int(sys.argv[1]) if len(sys.argv) > 1 else 32

data = open(EXE, 'rb').read()

e = int.from_bytes(data[0x3C:0x40], 'little')
nsec = int.from_bytes(data[e + 6:e + 8], 'little')
opt = int.from_bytes(data[e + 20:e + 22], 'little')
sec0 = e + 24 + opt
lo = hi = foff = 0
for i in range(nsec):
    s = sec0 + i * 40
    name = data[s:s + 8].rstrip(b'\x00').decode('latin-1')
    vs = int.from_bytes(data[s + 8:s + 12], 'little')
    va = int.from_bytes(data[s + 12:s + 16], 'little')
    rs = int.from_bytes(data[s + 16:s + 20], 'little')
    pr = int.from_bytes(data[s + 20:s + 24], 'little')
    if name == '.text':
        lo, hi, foff = va, va + vs, pr

md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
md.detail = True
md.skipdata = True

ins = [i for i in md.disasm(data[foff:foff + (hi - lo)], BASE + lo) if i.id != 0]
print(f'.text VA 0x{lo:X}..0x{hi:X}, instrukcji {len(ins)}')

targets = set()
for i in ins:
    if i.mnemonic.startswith('j') or i.mnemonic == 'call':
        for op in i.operands:
            if op.type == capstone.x86.X86_OP_IMM:
                targets.add(op.imm & 0xFFFFFFFF)

runs = []
start = None
for off in range(lo, hi):
    b = data[foff + (off - lo)]
    if b == 0xCC:
        if start is None:
            start = off
    else:
        if start is not None and off - start >= MINLEN:
            runs.append((start, off))
        start = None
if start is not None and hi - start >= MINLEN:
    runs.append((start, hi))

print(f'ciagow 0xCC >= {MINLEN} B: {len(runs)}')
clean = []
for a, b in runs:
    hit = [t for t in targets if a <= t < b]
    if hit:
        print(f'  0x{a:06X}..0x{b:06X} ({b - a:3d} B)  ODRZUCONY: cel skoku 0x{hit[0]:08X}')
    else:
        clean.append((a, b))
        print(f'  0x{a:06X}..0x{b:06X} ({b - a:3d} B)  OK')
print()
print('najwieksze czyste:', [(hex(a), b - a) for a, b in sorted(clean, key=lambda x: x[0] - x[1])[:5]])
