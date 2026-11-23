"""Audyt granic indeksu dobra w CN.PLMOD.exe (stan po patchach EtapC).

Odpowiada na pytanie: ile miejsc w kodzie porownuje indeks dobra z 0x42 (66,
granica sprzed CNMX) / 0x37 (55) i ktore z nich sa juz zpatchowane.

Metoda:
  1. wczytaj CN.PLMOD.exe i naloz wszystkie wpisy z etapa_gen/patches_ext.h,
  2. zdezasembluj sekcje .text (capstone x86-32),
  3. znajdz instrukcje z natychmiastowa rowna 0x42 / 0x43 / 0x37 / 0x38,
  4. sprawdz, czy bajt natychmiastowej jest objety wpisem patcha.

Uwaga: nie kazde `cmp x,0x42` dotyczy indeksu dobra (0x42 = 66 to tez zwykla
stala). Wynik sluzy do oszacowania skali, nie do slepego patchowania.

Uzycie:
    python .ai\\scripts\\audit_good_bounds.py            # podsumowanie
    python .ai\\scripts\\audit_good_bounds.py --list     # lista niezpatchowanych
"""
import re
import sys
from collections import Counter, defaultdict

import capstone

sys.stdout.reconfigure(encoding='utf-8')

EXE = r'G:\Games\CnMod 1.2\CN.PLMOD.exe'
PATCHES = r'G:\Games\CnMod 1.2\etapa_gen\patches_ext.h'
BASE = 0x400000

LIST = '--list' in sys.argv


def load_patches():
    txt = open(PATCHES, encoding='utf-8', errors='replace').read()
    out = []
    for m in re.finditer(r'\{\s*0x([0-9A-Fa-f]+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*\{([^}]*)\}'
                         r'\s*,\s*"((?:[^"\\]|\\.)*)"', txt):
        rva = int(m.group(1), 16)
        off = int(m.group(2))
        size = int(m.group(3))
        by = bytes(int(x, 16) for x in re.findall(r'0x([0-9A-Fa-f]{2})', m.group(4)))
        out.append((rva, off, size, by, m.group(5)))
    return out


def apply_patches(data, patches):
    for rva, off, size, by, _ in patches:
        a = rva + off
        data[a:a + size] = by[:size]


def text_range(data):
    """(start_rva, end_rva) sekcji .text z naglowka PE."""
    e_lfanew = int.from_bytes(data[0x3C:0x40], 'little')
    nsec = int.from_bytes(data[e_lfanew + 6:e_lfanew + 8], 'little')
    opt_size = int.from_bytes(data[e_lfanew + 20:e_lfanew + 22], 'little')
    sec0 = e_lfanew + 24 + opt_size
    for i in range(nsec):
        s = sec0 + i * 40
        name = data[s:s + 8].rstrip(b'\x00').decode('latin-1')
        vsize = int.from_bytes(data[s + 8:s + 12], 'little')
        vaddr = int.from_bytes(data[s + 12:s + 16], 'little')
        rsize = int.from_bytes(data[s + 16:s + 20], 'little')
        if name == '.text':
            return vaddr, vaddr + max(vsize, rsize)
    return 0x1000, 0x1000


patches = load_patches()
data = bytearray(open(EXE, 'rb').read())
cover = {}
for rva, off, size, by, desc in patches:
    for i in range(size):
        cover[rva + off + i] = (by[i] if i < len(by) else 0, desc)

print(f'wpisow PATCHES[]: {len(patches)}')
b43 = sum(1 for p in patches if p[2] == 1 and p[3][:1] == b'\x43')
b7f = sum(1 for p in patches if p[2] == 1 and p[3][:1] == b'\x7f')
b42 = sum(1 for p in patches if p[2] == 1 and p[3][:1] == b'\x42')
print(f'wpisy jednobajtowe: 0x43 = {b43}, 0x7F = {b7f}, 0x42 (przywracane) = {b42}')

apply_patches(data, patches)

lo, hi = text_range(data)
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
md.detail = True
md.skipdata = True   # bez tego generator disasm konczy sie na pierwszym niepoprawnym bajcie

WATCH = {0x42: '0x42 (66)', 0x43: '0x43 (67)', 0x37: '0x37 (55)', 0x38: '0x38 (56)'}
stats = defaultdict(Counter)
remaining = defaultdict(list)

code = bytes(data[lo:hi])
ins_list = []
for insn in md.disasm(code, BASE + lo):
    if insn.id == 0:      # pseudo-instrukcja "data" z trybu skipdata
        continue
    ins_list.append((insn.address, insn.mnemonic, insn.op_str))
    if not insn.operands:
        continue
    imm = None
    for op in insn.operands:
        if op.type == capstone.x86.X86_OP_IMM and op.imm in WATCH:
            imm = op.imm
    if imm is None:
        continue
    isz = 4 if imm > 0xFF else 1
    imm_va = insn.address + insn.size - isz
    patched = cover.get(imm_va - BASE)
    key = WATCH[imm]
    if patched:
        stats[key]['zpatchowane'] += 1
    else:
        stats[key]['niezpatchowane'] += 1
        remaining[key].append((insn.address, insn.mnemonic, insn.op_str))

print()
print('=== instrukcje z natychmiastowa w .text (po nalozeniu patchy) ===')
for k in ('0x42 (66)', '0x43 (67)', '0x37 (55)', '0x38 (56)'):
    z, n = stats[k]['zpatchowane'], stats[k]['niezpatchowane']
    print(f'  {k:10s} razem {z + n:5d}   z patchowane {z:5d}   bez patcha {n:5d}')

# Nienaprawione 0x42 - grupowanie po stronie 0x1000, zeby widac bylo obszary
print()
print('=== niezprawione 0x42: rozklad po stronach 0x1000 (top 15) ===')
pages = Counter(a >> 12 for a, _, _ in remaining['0x42 (66)'])
for page, n in pages.most_common(15):
    print(f'  0x{page << 12:06X}: {n}')

if LIST:
    print()
    print('=== niezprawione 0x42 - pierwsze 120 ===')
    for a, mn, ops in remaining['0x42 (66)'][:120]:
        print(f'  0x{a:08X}  {mn} {ops}')
    print()
    print('=== niezprawione 0x37 (55) - pierwsze 60 ===')
    for a, mn, ops in remaining['0x37 (55)'][:60]:
        print(f'  0x{a:08X}  {mn} {ops}')

if '--context' in sys.argv:
    # Kontekst dla kandydatow na limity: push/cmp/mov z 0x42, 0x37, 0x38.
    # Operacje bitowe (and/or/add/sub al) oraz int/out to falszywe trafienia.
    def is_candidate(mn, ops):
        if mn in ('and', 'or', 'add', 'sub', 'xor', 'int', 'out', 'in'):
            return False
        return True

    print()
    print('=== KONTEKST: niezprawione 0x42 / 0x37 (8 instrukcji wczesniej) ===')
    addr_index = {a: i for i, (a, _, _) in enumerate(ins_list)}
    for key in ('0x42 (66)', '0x37 (55)'):
        for a, mn, ops in remaining[key]:
            if not is_candidate(mn, ops):
                continue
            idx = addr_index.get(a)
            if idx is None:
                continue
            print(f'  --- 0x{a:08X}  {mn} {ops}   ({key})')
            for c in ins_list[max(0, idx - 8):idx]:
                print(f'      {c[0]:08X}  {c[1]} {c[2]}')
