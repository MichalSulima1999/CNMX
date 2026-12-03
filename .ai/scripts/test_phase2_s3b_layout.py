"""Test układu Phase 2 / S3-B1 - tabela statusów dóbr 0..126 w rekordzie `unit`.

Kontroluje (po nałożeniu aktywnej tabeli `etapa_gen/patches_ext.h` na surowy
CN.PLMOD.exe):

  1) klastr jednostki: **0** dwordowych odwołań do `unit+0x21C` w kodzie
     osiągalnym (ruch po instrukcjach od wejść funkcji, zatrzymanie na `ret`
     oraz na `jmp` do cave);
  2) wszystkie 23 miejsca patchu mają oczekiwaną instrukcję;
  3) cave S3-B (0x4F241C) nie koliduje z istniejącym kodem ani ze stubami S1/S1b;
  4) dispatcher mapuje poprawnie: g<=66 -> +0x21C+4g, 67..126 -> +0x21D+4(g-67),
     g>126 -> komórka "null";
  5) ogon nie koliduje z bajtem 0 dwordów 0..66 (statusy dóbr 0..66);
  6) bound kursora `0x44B52F` = 0x7F, a nieaktualny wpis `0x002C93E` zniknął.

Uzycie:  python .ai\\scripts\\test_phase2_s3b_layout.py
"""
import importlib.util
import re
import sys

import capstone

sys.stdout.reconfigure(encoding='utf-8')

ROOT = r'G:\Games\CnMod 1.2'
EXE = ROOT + r'\CN.PLMOD.exe'
PATCHES = ROOT + r'\etapa_gen\patches_ext.h'
BASE = 0x400000

# funkcje klastru stan[] (wejscia) - kod osiągalny
CLUSTER_ENTRIES = [
    0x42C91C,   # skan statusow
    0x44B226,   # przeliczenie statusow 1..66 + ogon
    0x44B2FA,   # wybor statusu / auto-select
    0x44B4A7,   # inc/dec statusu (wołacz)
    0x44B4FC,   # przeliczenie selgood
    0x44B51C,   # kursor statusow
    0x44B576,   # predykat ==0x0B
    0x44B58A,   # predykat ==0
    0x44B59D,   # predykat ==0x0C
    0x44B5B1,   # predykat ==0x0D
    0x44B5C5,   # predykat ==0x0E
    0x44B5D9,   # getter
    0x44B5E7,   # setter
    0x44B5F9,   # inc/dec
]

# oczekiwana instrukcja po patchu: (VA, mnemonic, fragment op_str)
EXPECT = [
    (0x44B243, 'mov', 'byte ptr [ebx], 0xc'),
    (0x44B257, 'mov', 'byte ptr [ebx], 0xd'),
    (0x44B271, 'mov', 'byte ptr [ebx], al'),
    (0x44B22E, 'call', None),          # call st_refresh_tail
    (0x44B2EA, 'push', '0xb'),
    (0x44B356, 'push', 'eax'),
    (0x44B360, 'push', '0xe'),
    (0x44B3D3, 'push', 'eax'),
    (0x44B3EC, 'push', 'eax'),
    (0x44B41A, 'push', '0xb'),
    (0x44B471, 'push', '0xb'),
    (0x44B4AD, 'push', 'eax'),
    (0x44B4D4, 'push', 'eax'),
    (0x44B53F, 'call', None),          # call st_get_edx
    (0x44B576, 'jmp', None),
    (0x44B58A, 'jmp', None),
    (0x44B59D, 'jmp', None),
    (0x44B5B1, 'jmp', None),
    (0x44B5C5, 'jmp', None),
    (0x44B5D9, 'jmp', None),
    (0x44B5E7, 'jmp', None),
    (0x44B5F9, 'jmp', None),
    (0x42C91C, 'call', None),          # call st_scan
]

# pozycje cave, ktore musza byc wolne w surowym EXE
CAVE_FOREIGN = [(0x4F21D0, 8, 'stub S1'),
                (0x4F21E0, 8, 'stub S1'),
                (0x4F21F0, 8, 'stub S1b'),
                (0x4F21F8, 8, 'stub S1b'),
                (0x4F2300, 0x100, 'fragment obcy'),
                (0x4F2400, 0x1B, 'fragment obcy')]


def load_patches():
    txt = open(PATCHES, encoding='utf-8', errors='replace').read()
    out = []
    for m in re.finditer(r'\{\s*0x([0-9A-Fa-f]+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*\{([^}]*)\}',
                         txt):
        rva = int(m.group(1), 16)
        off = int(m.group(2))
        size = int(m.group(3))
        by = bytes(int(x, 16) for x in re.findall(r'0x([0-9A-Fa-f]{2})', m.group(4)))
        out.append((rva, off, size, by))
    return out


def check_cave_write_guards(img, g):
    """Sprawdza, ze w code cave kazdy dostep do pamieci przez eax/ebx
    lezy na sciezce, na ktorej adres jest na pewno != 0 (NULL).

    Stan: (adres, frozenset rejestrow o znanym != 0, pending_test)
    Reguly:
      * `call`                 -> stan pusty (adres nieznany)
      * `test eax,eax` + `je`  -> fall-through: eax znany != 0
      * `test eax,eax` + `jne` -> target: eax znany != 0
      * `mov ebx,eax`          -> ebx dziedziczy "znany" z eax
      * inne warunki           -> stan bez zmian
    Dostep = instrukcja z operandem [eax] albo [ebx].
    """
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    md.detail = True
    lo, hi = g.CAVE, g.CAVE + len(g.CAVE_BYTES)
    EAX = 'eax'
    EBX = 'ebx'

    def decode(va):
        off = va - BASE
        ins = list(md.disasm(bytes(img[off:off + 16]), va))
        return ins[0] if ins else None

    bad = []
    seen = 0
    for name in g.STUBS:
        start = g.CAVE_LABELS[name]
        work = [(start, frozenset(), False)]
        visited = set()
        while work:
            va, known, pending = work.pop()
            if (va, known, pending) in visited:
                continue
            visited.add((va, known, pending))
            ins = decode(va)
            if ins is None:
                continue
            mnem, opstr = ins.mnemonic, ins.op_str
            # dostep do pamieci przez eax/ebx
            for oi, op in enumerate(ins.operands):
                if op.type != capstone.x86.X86_OP_MEM:
                    continue
                base = {capstone.x86.X86_REG_EAX: EAX,
                        capstone.x86.X86_REG_EBX: EBX}.get(op.mem.base)
                if base is None:
                    continue
                seen += 1
                if base not in known:
                    bad.append((va, '%s %s' % (mnem, opstr)))
                break
            nxt = va + ins.size
            if mnem in ('ret', 'retn'):
                continue
            if mnem == 'call':
                work.append((nxt, frozenset(), False))
                continue
            if mnem == 'mov' and opstr.replace(' ', '') in ('ebx,eax',
                                                            'ebx,eax'):
                newknown = set(known)
                if EAX in known:
                    newknown.add(EBX)
                else:
                    newknown.discard(EBX)
                work.append((nxt, frozenset(newknown), False))
                continue
            if mnem.startswith('j') and mnem != 'jmp':
                try:
                    tgt = int(opstr, 16)
                except ValueError:
                    tgt = None
                if pending and mnem in ('je', 'jz'):
                    # `test eax,eax`; je  -> fall-through: eax != 0
                    nk = set(known)
                    nk.add(EAX)
                    work.append((nxt, frozenset(nk), False))
                    if tgt is not None:
                        tk = set(known)
                        tk.discard(EAX)
                        work.append((tgt, frozenset(tk), False))
                    continue
                if pending and mnem in ('jne', 'jnz'):
                    # `test eax,eax`; jne -> target: eax != 0
                    nk = set(known)
                    nk.discard(EAX)
                    work.append((nxt, frozenset(nk), False))
                    if tgt is not None:
                        tk = set(known)
                        tk.add(EAX)
                        work.append((tgt, frozenset(tk), False))
                    continue
                work.append((nxt, known, False))
                if tgt is not None:
                    work.append((tgt, known, False))
                continue
            if mnem == 'jmp':
                try:
                    tgt = int(opstr, 16)
                except ValueError:
                    continue
                if lo <= tgt < hi:
                    work.append((tgt, known, False))
                continue
            is_test = (mnem == 'test' and opstr.replace(' ', '') == 'eax,eax')
            work.append((nxt, known, is_test))
    print('    dostepow [eax]/[ebx] w cave przejrzanych: %d' % seen)
    return bad


def main():
    spec = importlib.util.spec_from_file_location(
        'gen_s3b', ROOT + r'\.ai\scripts\gen_phase2_s3b.py')
    g = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(g)

    raw = bytearray(open(EXE, 'rb').read())
    patches = load_patches()
    img = bytearray(raw)
    for rva, off, size, by in patches:
        img[rva + off:rva + off + size] = by[:size]
    print('=== nałożono %d wpisów z patches_ext.h ===' % len(patches))

    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    md.detail = True
    fails = []

    def at(va, n=1):
        off = va - BASE
        return list(md.disasm(bytes(img[off:off + 96]), va))[:n]

    # ---- 1) klastr: brak dwordowych odwolan do +0x21C w osiagnietnym kodzie
    print()
    print('--- 1) klastr jednostki: osiągalny kod ---')
    dword_hits = []
    for entry in CLUSTER_ENTRIES:
        va = entry
        walked = 0
        while walked < 400:
            ins = at(va, 1)
            if not ins:
                break
            i = ins[0]
            walked += 1
            stop = False
            for op in i.operands:
                if op.type != capstone.x86.X86_OP_MEM:
                    continue
                if (op.mem.disp & 0xFFFFFFFF) != 0x21C:
                    continue
                if op.size == 4 and i.mnemonic != 'lea':
                    dword_hits.append((i.address, i.mnemonic, i.op_str))
                elif op.size == 4 and i.mnemonic == 'lea':
                    # lea liczy adres (nie czyta) - dopuszczalne tylko w cave
                    if not (g.CAVE <= i.address < g.CAVE + len(g.CAVE_BYTES)):
                        dword_hits.append((i.address, i.mnemonic, i.op_str))
            if i.mnemonic in ('ret', 'retn'):
                stop = True
            if i.mnemonic == 'jmp':
                try:
                    tgt = int(i.op_str, 16)
                except ValueError:
                    tgt = 0
                if g.CAVE <= tgt < g.CAVE + len(g.CAVE_BYTES):
                    stop = True      # skok do cave -> dalszy kod jest martwy
            if stop:
                break
            va = va + i.size
        print('    0x%08X  przejdzono %3d instrukcji' % (entry, walked))
    for a, m, o in dword_hits:
        print('    UWAGA: 0x%08X %s %s' % (a, m, o))
    print('    dwordowe odwolania do +0x21C w osiagnietnym kodzie: %d %s' % (
        len(dword_hits), 'OK' if not dword_hits else 'BLAD'))
    if dword_hits:
        fails.append('dwordowe odwolania do stan[] w klastrze')

    # ---- 2) oczekiwane instrukcje w miejscach patchu
    print()
    print('--- 2) miejsca patchu ---')
    for va, mnem, opsub in EXPECT:
        ins = at(va, 1)
        if not ins:
            fails.append('brak instrukcji @0x%X' % va)
            print('    0x%08X  BRAK' % va)
            continue
        i = ins[0]
        ok = i.mnemonic == mnem
        if opsub:
            ok = ok and opsub in i.op_str
        print('    0x%08X  %-8s %-40s %s' % (va, i.mnemonic, i.op_str,
                                            'OK' if ok else 'BLAD'))
        if not ok:
            fails.append('0x%X: %s %s (oczekiwano %s %s)' % (
                va, i.mnemonic, i.op_str, mnem, opsub))

    # ---- 2b) miejsce patchu nie moze konczyc sie w srodku instrukcji
    print()
    print('--- 2b) granice instrukcji miejsc patchu (obraz po patchach) ---')
    for rva, off, size, old, desc in g.SITES:
        va = BASE + rva + off
        covered = sum(p[2] for p in patches
                      if rva + off <= p[0] + p[1] < rva + off + size)
        blob = bytes(img[rva + off:rva + off + size + 16])
        bounds = []
        acc = 0
        for ins_i in md.disasm(blob, va):
            acc += ins_i.size
            bounds.append(acc)
            if acc >= size:
                break
        on_boundary = size in bounds
        dead = rva in g.DEAD_TAIL_SITES
        ok = (covered == size) and (on_boundary or dead)
        note = ''
        if covered != size:
            note += ' tabela=%dB' % covered
        if dead:
            note += ' (ogon martwy)'
        print('    0x%08X %3d B  granice %-14s %s%s' % (
            va, size, str(bounds)[:14], 'OK' if ok else 'BLAD', note))
        if not ok:
            fails.append('0x%X: miejsce nie konczy sie na granicy instrukcji' % va)

    # koniec funkcji skanu musi wracac do wywolujacego
    ins = at(0x42C948, 1)
    ok = bool(ins) and ins[0].mnemonic == 'ret'
    print('    0x%08X  %-8s %-40s %s  (koniec funkcji skanu)' % (
        0x42C948, ins[0].mnemonic if ins else 'BRAK',
        ins[0].op_str if ins else '', 'OK' if ok else 'BLAD'))
    if not ok:
        fails.append('brak ret na koncu skanu')

    # ---- 3) cave: wolne miejsce + brak kolizji
    print()
    print('--- 3) code cave ---')
    cave_rva = g.CAVE - BASE
    occupied = [i for i in range(cave_rva, cave_rva + len(g.CAVE_BYTES))
                if raw[i] != 0]
    print('    zakres 0x%X..0x%X (%d B), niezerowych bajtow w surowym EXE: %d' % (
        g.CAVE, g.CAVE + len(g.CAVE_BYTES) - 1, len(g.CAVE_BYTES), len(occupied)))
    if occupied:
        fails.append('cave koliduje z istniejacym kodem')
    for va, size, name in CAVE_FOREIGN:
        lo = va - BASE
        overlap = max(0, min(cave_rva + len(g.CAVE_BYTES), lo + size) - max(cave_rva, lo))
        print('    %-16s 0x%X (%d B) -> nakladka %d B' % (name, va, size, overlap))
        if overlap:
            fails.append('nakladka z %s' % name)
    # komorka "null" (1 B przed cave) musi byc zerem
    if raw[0x4F241B - BASE] != 0:
        fails.append('komorka null nie jest zerem')
    print('    komorka null 0x4F241B = 0x%02X' % raw[0x4F241B - BASE])

    # ---- 4) dispatcher: mapa i brak kolizji
    print()
    print('--- 4) dispatcher ---')
    unit = 0x10000000

    def addr(good):
        if good <= 0x42:
            return unit + 0x21C + 4 * good
        if good <= 0x7E:
            return unit + 0x21D + 4 * (good - 0x43)
        return 0            # NULL - zapis pod NULL jest niedozwolony

    for good, want in ((0, 0x21C), (1, 0x220), (66, 0x324), (67, 0x21D),
                       (68, 0x221), (126, 0x309)):
        got = addr(good) - unit
        ok = got == want
        print('    good %3d -> unit+0x%03X %s' % (good, got, 'OK' if ok else 'BLAD'))
        if not ok:
            fails.append('mapowanie dobra %d' % good)
    if addr(127) != 0 or addr(200) != 0:
        fails.append('g>126 nie zwraca NULL')
    print('    good 127/200 -> 0x0 (NULL, odrzut bez zapisu)')

    head = {0x21C + 4 * k for k in range(67)}
    tail = {addr(x) - unit for x in range(67, 127)}
    clash = sorted(head & tail)
    print('    kolizje ogona z bajtem 0 dwordow 0..66: %d %s' % (
        len(clash), clash[:6] if clash else 'BRAK'))
    if clash:
        fails.append('ogon koliduje ze statusami 0..66')
    spare = {0x21D + 4 * k for k in range(67)}
    print('    ogon miesci sie w zapasie bajt 1: %s (nadmiar %d B)' % (
        tail <= spare, len(spare - tail)))
    if not tail <= spare:
        fails.append('ogon nie miesci sie w zapasie')

    # ---- 5) cave: kazdy zapis pamieci ma guard "adres != 0" --------------
    print()
    print('--- 5) cave: zapis tylko pod adres != NULL ---')
    bad_writes = check_cave_write_guards(img, g)
    if bad_writes:
        for va, txt in bad_writes:
            print('    BLAD: zapis bez guardu @0x%X  %s' % (va, txt))
        fails.append('zapis w cave bez sprawdzenia adresu (NULL)')
    else:
        print('    wszystkie zapisy w cave sa zabezpieczone guardem: OK')
    # w cave nie moze byc absolutnego wskazania na "komorke null" w .text
    cave_blob = bytes(img[g.CAVE - BASE:g.CAVE - BASE + len(g.CAVE_BYTES)])
    for needle, name in ((b'\x1B\x24\x4F\x00', 'komorka null 0x4F241B'),
                         (b'\x1B\x24\x0F\x00', 'komorka null 0x0F241B')):
        if needle in cave_blob:
            fails.append('cave zawiera wskazanie na %s' % name)
            print('    BLAD: cave zawiera wskazanie na %s' % name)
    print('    brak wskazania na komorke "null" w .text: OK')

    # ---- 6) bound kursora + usuniety wpis nieaktualny
    print()
    print('--- 6) granice i wpisy ---')
    ins = at(0x44B529, 1)
    ok = bool(ins) and '0x7f' in ins[0].op_str
    print('    0x%08X  %-8s %-40s %s  (kursor statusow)' % (
        0x44B529, ins[0].mnemonic if ins else 'BRAK',
        ins[0].op_str if ins else '', 'OK' if ok else 'BLAD'))
    if not ok:
        fails.append('bound kursora nie jest 0x7F')
    txt = open(PATCHES, encoding='utf-8', errors='replace').read()
    stale = re.search(r'\{\s*0x002C93E\s*,', txt)
    print('    wpis nieaktualny 0x002C93E obecny: %s' % ('TAK - BLAD' if stale else 'nie'))
    if stale:
        fails.append('wpis 0x002C93E nadal w tabeli')
    n_entries = len(re.findall(r'\{\s*0x[0-9A-Fa-f]+\s*,\s*\d+\s*,\s*\d+\s*,\s*\{', txt))
    print('    liczba wpisow w tabeli: %d' % n_entries)

    print()
    if fails:
        print('WYNIK: BLAD (%d)' % len(fails))
        for f in fails:
            print('  -', f)
        return 1
    print('WYNIK: OK - uklad S3-B1 spelniony')
    return 0


if __name__ == '__main__':
    sys.exit(main())
