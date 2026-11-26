"""Phase 2 / S1b - naprawa crashu 0x431D20 (dobra 18..22).

DEFEKT S1: revmap[] (house_type +0x37C) zostalo zrobione mapa BAJTOWA 127,
ale FUN_00431F37 ma dodatkowa, HARDKODOWANA galaz dla dobr specjalnych 18..22:

    00431F6F  8B 81 C0 03 00 00   mov eax,[ecx+0x3C0]   ; stary revmap[17] (dword)
    00431F77  8B 81 BC 03 00 00   mov eax,[ecx+0x3BC]   ; stary revmap[16] (dword)

To sa odczyty DWORD z obszaru, ktory po S1 jest mapa bajtowa:
  +0x3BC = revmap[64..67] = FF FF 31 FF  -> 0xFF31FFFF
  +0x3C0 = revmap[68..71]
Wartosc 0xFF31FFFF wedruje jako "slot" do FUN_00431CED, ktore liczy
pHt + (htype*131 + slot)*12 + 0x68 -> AV (crash 26.11.2026, EIP 0x431D20).

POPRAWKA: czytac BAJT z revmap[16] i revmap[17], czyli +0x37C+16 = +0x38C
oraz +0x37C+17 = +0x38D, ze znakiem (movsx), przez stuby w code cave.

Uzycie:
  python .ai\\scripts\\gen_phase2_s1b.py            # pokaz + kontrola bajtow
  python .ai\\scripts\\gen_phase2_s1b.py --write    # wstaw do patches_ext.h
  python .ai\\scripts\\gen_phase2_s1b.py --verify   # naloz tabele i sprawdz kod
"""
import re
import struct
import sys

import capstone

sys.stdout.reconfigure(encoding='utf-8')

ROOT = r'G:\Games\CnMod 1.2'
EXE = ROOT + r'\CN.PLMOD.exe'
PATCHES = ROOT + r'\etapa_gen\patches_ext.h'
BASE = 0x400000

CAVE_C = 0xF21F0   # dla [ecx+0x3C0] -> movsx eax, byte [ecx+0x38D]
CAVE_D = 0xF21F8   # dla [ecx+0x3BC] -> movsx eax, byte [ecx+0x38C]

BEGIN = ('/* === PHASE2-S1b: naprawa odczytu dobr specjalnych 18..22 w FUN_00431F37 ===\n'
         '   revmap[] (house_type +0x37C) jest od S1 mapa BAJTOWA 127, wiec stare\n'
         '   offsety dword +0x3BC/+0x3C0 (= revmap[16]/[17]) trzeba czytac jako\n'
         '   bajty +0x38C/+0x38D. Bez tego dobro 18..22 dostaje slot 0xFF31FFFF. */')
END = '/* === KONIEC PHASE2-S1b === */'

# (rva, off, size, stare_bajty, nowe_bajty|None, opis)
SITES = [
    (0x31F6F, 0, 6, bytes.fromhex('8b81c0030000'), None,
     'FUN_00431F37 dobro 20 (0x14): revmap[17] dword -> bajt +0x38D przez stub'),
    (0x31F77, 0, 6, bytes.fromhex('8b81bc030000'), None,
     'FUN_00431F37 dobra 18/19/21/22: revmap[16] dword -> bajt +0x38C przez stub'),
]

STUB_C = bytes.fromhex('0fbe81' '8d030000') + bytes([0xC3])   # movsx eax,byte [ecx+0x38D] ; ret
STUB_D = bytes.fromhex('0fbe81' '8c030000') + bytes([0xC3])   # movsx eax,byte [ecx+0x38C] ; ret


def build_entries():
    out = []
    for rva, off, size, old, new, desc in SITES:
        if new is None:
            cave = CAVE_C if rva == 0x31F6F else CAVE_D
            rel = cave - (rva + 5)
            new = b'\xE8' + struct.pack('<i', rel) + b'\x90'
            desc += ' (cel 0x%X)' % (BASE + cave)
        assert len(new) == size, (hex(rva), len(new), size)
        out.append((rva, off, size, new, desc))
    out.append((CAVE_C, 0, 8, STUB_C, 'S1b stub C: movsx eax, byte [ecx+0x38D] (revmap[17]) + ret'))
    out.append((CAVE_D, 0, 8, STUB_D, 'S1b stub D: movsx eax, byte [ecx+0x38C] (revmap[16]) + ret'))
    return out


def fmt_entry(e):
    rva, off, size, by, desc = e
    b = ', '.join('0x%02X' % x for x in by) + ', 0x00' * (8 - len(by))
    return '    { 0x%07X, %d, %d, { %s }, "%s" },' % (rva, off, size, b, desc.replace('"', "'"))


def load_image():
    return bytearray(open(EXE, 'rb').read())


def apply_table(img):
    txt = open(PATCHES, encoding='utf-8', errors='replace').read()
    n = 0
    for m in re.finditer(r'\{\s*0x([0-9A-Fa-f]+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*\{([^}]*)\}', txt):
        rva = int(m.group(1), 16)
        off = int(m.group(2))
        size = int(m.group(3))
        by = bytes(int(x, 16) for x in re.findall(r'0x([0-9A-Fa-f]{2})', m.group(4)))
        img[rva + off:rva + off + size] = by[:size]
        n += 1
    return n


def check_raw(entries):
    img = load_image()
    bad = 0
    print('=== kontrola bajtow wzgledem surowego EXE ===')
    for rva, off, size, old, new, desc in SITES + [
            (CAVE_C, 0, 8, bytes(8), None, 'cave C zerowa'),
            (CAVE_D, 0, 8, bytes(8), None, 'cave D zerowa')]:
        cur = bytes(img[rva + off:rva + off + size])
        ok = cur == old
        if not ok:
            bad += 1
        print('  0x%07X  %d B  jest %-23s oczekiwano %-23s %s' % (
            rva, size, cur.hex(' '), old.hex(' '), 'OK' if ok else 'ROZBIEZNOSC'))
    return bad


def check_cave_refs():
    img = load_image()
    bad = 0
    for i in range(len(img) - 4):
        v = int.from_bytes(img[i:i + 4], 'little')
        if BASE + CAVE_C - 0x10 <= v <= BASE + CAVE_D + 0x10:
            print('  UWAGA: offset pliku 0x%X zawiera wskaznik 0x%08X do cave' % (i, v))
            bad += 1
    print('=== wskaznikow do cave (VA 0x%X..0x%X): %d ===' % (
        BASE + CAVE_C - 0x10, BASE + CAVE_D + 0x10, bad))
    return bad


def strip_comments(text):
    """Usuwa /*...*/ i //... . Zwraca None, gdy komentarz /* jest niezamkniety."""
    out, i, n = [], 0, len(text)
    while i < n:
        if text.startswith('/*', i):
            j = text.find('*/', i + 2)
            if j < 0:
                return None
            out.append(' ')
            i = j + 2
        elif text.startswith('//', i):
            j = text.find('\n', i)
            i = n if j < 0 else j
        else:
            out.append(text[i])
            i += 1
    return ''.join(out)


def check_not_commented():
    """Wpisy musza byc POZA komentarzami - inaczej kompilator je pomija."""
    txt = open(PATCHES, 'rb').read().decode('utf-8')
    stripped = strip_comments(txt)
    bad = 0
    if stripped is None:
        print('  BLAD: niezamkniety komentarz /* w patches_ext.h')
        return 1
    entries = re.findall(r'\{\s*0x([0-9A-Fa-f]+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*\{', stripped)
    rvas = set(int(a, 16) for a, _, _ in entries)
    print('  wpisow poza komentarzami: %d' % len(entries))
    for rva in (0x31F6F, 0x31F77, 0xF21F0, 0xF21F8):
        ok = rva in rvas
        print('    0x%07X %s' % (rva, 'OK' if ok else 'BRAK (wpis w komentarzu?)'))
        if not ok:
            bad += 1
    return bad


def verify():
    img = load_image()
    n = apply_table(img)
    print('=== verify: nalozono %d wpisow z patches_ext.h ===' % n)

    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    md.detail = True

    def dis(rva, count):
        return list(md.disasm(bytes(img[rva:rva + 64]), BASE + rva))[:count]

    fails = []

    def expect(rva, mnem, opsub, note):
        ins = dis(rva, 1)
        if not ins:
            fails.append('%s: brak instrukcji @0x%X' % (note, rva))
            return
        i = ins[0]
        ok = i.mnemonic == mnem and opsub in i.op_str
        print('  0x%07X  %-8s %-34s %s  (%s)' % (
            rva, i.mnemonic, i.op_str, 'OK' if ok else 'BLAD', note))
        if not ok:
            fails.append('%s: 0x%X -> %s %s' % (note, rva, i.mnemonic, i.op_str))

    def expect_bridge(rva, cave, note):
        ins = dis(rva, 2)
        got = ' ; '.join('%s %s' % (i.mnemonic, i.op_str) for i in ins)
        ok = (len(ins) == 2 and ins[0].mnemonic == 'call'
              and ins[0].operands and (ins[0].operands[0].imm & 0xFFFFFFFF) == BASE + cave
              and ins[1].mnemonic == 'nop')
        print('  0x%07X  %-40s %s  (%s)' % (rva, got, 'OK' if ok else 'BLAD', note))
        if not ok:
            fails.append('mostek 0x%X' % rva)

    print('--- mostki (dobra specjalne 18..22) ---')
    expect_bridge(0x31F6F, CAVE_C, 'dobro 20 -> revmap[17] jako bajt')
    expect_bridge(0x31F77, CAVE_D, 'dobra 18/19/21/22 -> revmap[16] jako bajt')

    print('--- ciag dalszy po mostkach (bez zmian) ---')
    expect(0x31F75, 'jmp', '0x431f7d', 'skok do ret po galezi dobra 20')
    expect(0x31F7D, 'ret', '4', 'powrot FUN_00431F37')

    print('--- stuby ---')
    expect(CAVE_C, 'movsx', 'byte ptr [ecx + 0x38d]', 'stub C movsx revmap[17]')
    expect(CAVE_C + 7, 'ret', '', 'stub C ret')
    expect(CAVE_D, 'movsx', 'byte ptr [ecx + 0x38c]', 'stub D movsx revmap[16]')
    expect(CAVE_D + 7, 'ret', '', 'stub D ret')

    print('--- kontrola: zadnych odczytow dword z mapy bajtowej ---')
    md2 = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    md2.detail = True
    md2.skipdata = True
    txt_lo, txt_hi = 0x1000, 0xF3000
    bad = []
    for ins in md2.disasm(bytes(img[txt_lo:txt_hi]), BASE + txt_lo):
        if ins.id == 0 or not ins.operands:
            continue
        for op in ins.operands:
            if op.type != capstone.x86.X86_OP_MEM:
                continue
            # sygnatura starego revmap: [baza + indeks*4 + 0x37C]
            if op.mem.scale == 4 and op.mem.disp == 0x37C:
                bad.append((ins.address, ins.mnemonic, ins.op_str))
    for a, m, o in bad:
        print('  UWAGA: %08X %s %s' % (a, m, o))
    print('  [*4+0x37C] pozostalo: %d %s' % (len(bad), 'OK' if not bad else 'BLAD'))
    if bad:
        fails.append('pozostale skalowane odczyty revmap')

    # twarde offsety starego revmap[16]/[17], ktore czytaly DWORD
    md3 = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    md3.detail = True
    md3.skipdata = True
    hard = []
    for ins in md3.disasm(bytes(img[txt_lo:txt_hi]), BASE + txt_lo):
        if ins.id == 0 or not ins.operands:
            continue
        for op in ins.operands:
            if op.type != capstone.x86.X86_OP_MEM:
                continue
            if op.mem.scale == 1 and op.mem.disp in (0x3BC, 0x3C0) \
                    and ins.reg_name(op.mem.base) == 'ecx' and op.size == 4:
                hard.append((ins.address, ins.mnemonic, ins.op_str))
    for a, m, o in hard:
        print('  UWAGA: %08X %s %s' % (a, m, o))
    print('  dword [ecx+0x3BC]/[ecx+0x3C0] pozostalo: %d %s'
          % (len(hard), 'OK' if not hard else 'BLAD'))
    if hard:
        fails.append('pozostaly dwordowy odczyt +0x3BC/+0x3C0 na ecx')

    print('--- kontrola: wpisy poza komentarzami (inaczej kompilator je pominie) ---')
    if check_not_commented():
        fails.append('wpis S1b w komentarzu')

    print()
    if fails:
        print('WYNIK: BLAD (%d)' % len(fails))
        for f in fails:
            print('  -', f)
        return 1
    print('WYNIK: OK - wszystkie 12 punktow kontrolnych spelnione')
    return 0


def write_table():
    entries = build_entries()
    block = [BEGIN]
    block += [fmt_entry(e) for e in entries]
    block.append(END)
    block = '\n'.join(block) + '\n'

    txt = open(PATCHES, 'rb').read().decode('utf-8')
    if BEGIN in txt:
        txt = re.sub(re.escape(BEGIN) + r'.*?' + re.escape(END) + r'\n', block, txt, flags=re.S)
        print('zaktualizowano istniejacy blok PHASE2-S1b')
    else:
        anchor = '}; // === SPRITE RENDERER BOUND CHECK REMOVED ==='
        if anchor not in txt:
            print('BLAD: brak kotwicy do wstawienia bloku')
            return 1
        txt = txt.replace(anchor, block + anchor, 1)
        print('wstawiono blok PHASE2-S1b (%d wpisow)' % len(entries))

    open(PATCHES, 'wb').write(txt.encode('utf-8'))
    print('zapisano', PATCHES)
    if check_not_commented():
        print('BLAD: wpisy S1b nie sa widoczne dla kompilatora')
        return 1
    return 0


def main():
    if '--verify' in sys.argv:
        return verify()
    entries = build_entries()
    print('=== wpisy PHASE2-S1b (%d) ===' % len(entries))
    for e in entries:
        print(fmt_entry(e))
    print()
    bad = check_raw(entries)
    bad += check_cave_refs()
    print()
    if '--write' in sys.argv:
        return write_table() if bad == 0 else 1
    if bad:
        print('UWAGA: %d rozbieznosci - nie zapisuje' % bad)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
