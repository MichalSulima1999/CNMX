"""Phase 2 / etap P-B - generator i weryfikator patchy (planista + akcesory budynku).

Zmiany (wszystkie w ISTNIEJACYCH wpisach, ta sama dlugosc instrukcji):

  A. 7 straznikow numeru dobra w akcesorach ilosci dobra w budynku:
     cmp <good>, 0x43  ->  cmp <good>, 0x7F      (dobra 0..126)
       0x43194C (FUN_00431944)   imm @ 0x43194E
       0x4319DF (FUN_004319D7)   imm @ 0x4319E1
       0x431A90 (FUN_00431A83)   imm @ 0x431A92
       0x431C80                  imm @ 0x431C84
       0x431F80                  imm @ 0x431F84
       0x431FA7                  imm @ 0x431FAB
       0x431FCE                  imm @ 0x431FD2

  B. granica petli dobr planisty f45FC5A (galaz [bld+0x2C]==3):
     0x45FD11  cmp [ebp-4], 0x35A0  ->  0x6720
     (0x35A0 = 66*0xD0, 0x6720 = 126*0xD0; tabela 0x511420 ma 127 rekordow)

  NIE ZMIENIAMY:
     - 0x0005FD04 (guard count 0x42) - chroni A[66]/B[66],
     - tablic A/B (2 x 66 dword) i ramki 0x2A0,
     - 0x45F87E (iteruje wpisy magazynu, nie numery dobr).

Uwaga: dla 0x43194E istnieja DWA wpisy (0x0003194E off=0 i 0x0003194C off=2);
pozniejszy nadpisuje wczesniejszy, wiec oba musza dostac 0x7F.

Uzycie:
  python .ai\\scripts\\gen_phase2_pb.py            # pokaz wpisy + sprawdz bajty
  python .ai\\scripts\\gen_phase2_pb.py --write     # zapisz do patches_ext.h
  python .ai\\scripts\\gen_phase2_pb.py --verify    # naloz tabele i sprawdz kod
"""
import re
import sys

import capstone

sys.stdout.reconfigure(encoding='utf-8')

ROOT = r'G:\Games\CnMod 1.2'
EXE = ROOT + r'\CN.PLMOD.exe'
PATCHES = ROOT + r'\etapa_gen\patches_ext.h'
BASE = 0x400000

DESC_A = 'P-B 2026-11-26: akcesor ilosci dobra w budynku - granica dobra 0x43 -> 0x7F (dobra 0..126)'
DESC_B = ('P-B 2026-11-26: petla dobr planisty f45FC5A 1..66 -> 1..126 (0x35A0 -> 0x6720); '
          'guard 0x42 i tablice A/B 66 bez zmian')

# (rva, off, size, stare_bajty, nowe_bajty, opis)
SITES = [
    (0x3194E, 0, 1, b'\x43', b'\x7F', DESC_A),
    (0x3194C, 2, 1, b'\x43', b'\x7F', DESC_A),   # alias: rva instrukcji, off=2
    (0x319E1, 0, 1, b'\x43', b'\x7F', DESC_A),
    (0x31A92, 0, 1, b'\x43', b'\x7F', DESC_A),
    (0x31C84, 0, 1, b'\x43', b'\x7F', DESC_A),
    (0x31F84, 0, 1, b'\x43', b'\x7F', DESC_A),
    (0x31FAB, 0, 1, b'\x43', b'\x7F', DESC_A),
    (0x31FD2, 0, 1, b'\x43', b'\x7F', DESC_A),
    (0x5FD14, 0, 4, bytes.fromhex('a0350000'), bytes.fromhex('20670000'), DESC_B),
]

# (VA instrukcji, oczekiwany kod maszynowy po patchu, oczekiwana wartosc imm)
CHECK = [
    (0x43194C, bytes.fromhex('83f97f'), 0x7F),
    (0x4319DF, bytes.fromhex('83f97f'), 0x7F),
    (0x431A90, bytes.fromhex('83f97f'), 0x7F),
    (0x431C80, bytes.fromhex('837c24047f'), 0x7F),
    (0x431F80, bytes.fromhex('837c24047f'), 0x7F),
    (0x431FA7, bytes.fromhex('837c24047f'), 0x7F),
    (0x431FCE, bytes.fromhex('837c24047f'), 0x7F),
    (0x45FD11, bytes.fromhex('817dfc20670000'), 0x6720),
]


def entry_re(rva, off, size):
    return re.compile(
        r'^(\s*\{\s*0x0*%X\s*,\s*%d\s*,\s*%d\s*,\s*\{)([^}]*)(\},)(.*)$' % (rva, off, size))


def parse_bytes(group):
    return bytes(int(x, 16) for x in re.findall(r'0x([0-9A-Fa-f]{2})', group))


def fmt_line(prefix, new, desc):
    cells = ', '.join('0x%02X' % b for b in new) + ', 0x00' * (8 - len(new))
    return '%s %s }, "%s" },' % (prefix, cells, desc)


def show():
    text = open(PATCHES, encoding='utf-8').read()
    lines = text.split('\n')
    total = 0
    for rva, off, size, old, new, desc in SITES:
        rx = entry_re(rva, off, size)
        hits = [i for i, ln in enumerate(lines) if rx.match(ln)]
        if not hits:
            print('BRAK WPISU 0x%05X off=%d (size %d)' % (rva, off, size))
            continue
        for i in hits:
            cur = parse_bytes(rx.match(lines[i]).group(2))[:size]
            ok = 'OK ' if cur == old else 'ZLE'
            print('%s linia %4d  0x%05X+%d  %s -> %s' % (ok, i + 1, rva, off, cur.hex(), new.hex()))
            total += 1
    print('wpisow do zmiany: %d (unikalnych lokacji: %d)' % (total, len(SITES)))


def write():
    text = open(PATCHES, encoding='utf-8').read()
    lines = text.split('\n')
    changed = 0
    for rva, off, size, old, new, desc in SITES:
        rx = entry_re(rva, off, size)
        for i, ln in enumerate(lines):
            m = rx.match(ln)
            if not m:
                continue
            cur = parse_bytes(m.group(2))[:size]
            if cur != old:
                print('POMINIETO linia %d (0x%05X+%d): bajty %s != %s' %
                      (i + 1, rva, off, cur.hex(), old.hex()))
                continue
            lines[i] = fmt_line(m.group(1), new, desc)
            changed += 1
    open(PATCHES, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines))
    print('zmienionych linii: %d' % changed)


def load_patched():
    data = bytearray(open(EXE, 'rb').read())
    txt = open(PATCHES, encoding='utf-8').read()
    for m in re.finditer(r'\{\s*0x([0-9A-Fa-f]+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*\{([^}]*)\}', txt):
        rva = int(m.group(1), 16)
        off = int(m.group(2))
        size = int(m.group(3))
        by = bytes(int(x, 16) for x in re.findall(r'0x([0-9A-Fa-f]{2})', m.group(4)))
        data[rva + off:rva + off + size] = by[:size]
    return data


def verify():
    data = load_patched()
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    md.detail = True
    ok = 0
    for va, want, imm in CHECK:
        rva = va - BASE
        got = bytes(data[rva:rva + len(want)])
        ins = list(md.disasm(got, va))
        txt = ('%s %s' % (ins[0].mnemonic, ins[0].op_str)) if ins else '(brak)'
        imm_ok = ins and any(o.type == capstone.x86.X86_OP_IMM and o.imm == imm for o in ins[0].operands)
        if got == want and imm_ok:
            print('OK  0x%08X  %-34s imm=0x%X' % (va, txt, imm))
            ok += 1
        else:
            print('ZLE 0x%08X  %-34s oczekiwano %s imm=0x%X' % (va, txt, want.hex(), imm))
    print('weryfikacja: %d/%d' % (ok, len(CHECK)))
    return 0 if ok == len(CHECK) else 1


if __name__ == '__main__':
    arg = sys.argv[1] if len(sys.argv) > 1 else ''
    if arg == '--write':
        write()
    elif arg == '--verify':
        sys.exit(verify())
    else:
        show()
