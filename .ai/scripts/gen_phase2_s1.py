"""Phase 2 / etap S1 - generator i weryfikator patchy dla house_type.

Zmiany (bez ruszania layoutu i stride rekordu):
  1. revmap[] (house_type +0x37C): 66 dwordow -> 127 BAJTOW (dobra 0..126).
     - wypelnianie: push 0x42/rep stosd -> push 0x7F/rep stosb,
     - zapis w parserze: mov [esi+edi*4+0x37C],eax -> mov [esi+edi+0x37C],al,
     - 3 odczyty: mov eax,[..*4+0x37C] -> call stub (movsx eax,byte [..+0x37C]; ret).
  2. prodmap[] (house_type +0x4D8): 66 dwordow -> 127 BAJTOW. Tablica jest
     tylko do zapisu (0 odczytow), a przy dobru 66 pisala w +0x5E0 (bajt flagi).
  3. limit indeksu dobra w parserze logicstock: 0x43 -> 0x7E (0..126).
  4. guard liczby wpisow logicstock: 0x43 -> 0x42 (66 wpisow = 0..65, konczy sie
     dokladnie na +0x37B, nie dotyka revmap).

Uzycie:
  python .ai\\scripts\\gen_phase2_s1.py            # pokaz wpisy + sprawdz bajty
  python .ai\\scripts\\gen_phase2_s1.py --write    # wstaw do patches_ext.h
  python .ai\\scripts\\gen_phase2_s1.py --verify   # naloz tabele i sprawdz kod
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

CAVE_A = 0xF21D0   # stub dla [eax+ecx*4+0x37C]  (0x41CA21, 0x41CA65)
CAVE_B = 0xF21E0   # stub dla [ecx+edx*4+0x37C]  (0x431F4A)

BEGIN = ('/* === PHASE2-S1: revmap/prodmap house_type jako mapy bajtowe (127 dóbr) ===\n'
         '   Uwaga: dwa pierwsze wpisy (0x1575F, 0x1578E) nadpisują wcześniejsze wpisy\n'
         '   z sekcji "WEGIEL 66", które ustawiały tam 0x43. Ta sekcja jest później w tablicy,\n'
         '   więc EtapC nakłada ją na końcu. */')
END = '/* === KONIEC PHASE2-S1 === */'

# (rva, off, size, stare_bajty, nowe_bajty, opis)
SITES = [
    (0x1575F, 0, 1, bytes([0x42]), bytes([0x42]),
     'logicstock: guard liczby wpisow 0x43 -> 0x42 (66 wpisow = 0..65, ostatni konczy sie na +0x37B; wpis 66 pisalby w revmap)'),
    (0x1578E, 0, 1, bytes([0x42]), bytes([0x7E]),
     'logicstock: limit indeksu dobra 0x42 -> 0x7E (dobra 0..126; S1 Phase 2)'),
    (0x15443, 0, 2, bytes([0x6A, 0x42]), bytes([0x6A, 0x7F]),
     'revmap[] house_type: wypelnianie -1 dla 127 wpisow (push 0x42 -> 0x7F)'),
    (0x1544F, 0, 2, bytes([0xF3, 0xAB]), bytes([0xF3, 0xAA]),
     'revmap[] house_type: rep stosd -> rep stosb (mapa bajtowa)'),
    (0x157B1, 0, 7,
     bytes.fromhex('8984be7c030000'), bytes.fromhex('88843e7c030000'),
     'revmap znaleziony slot: zapis dword -> bajt (mov [esi+edi+0x37C],al)'),
    (0x15849, 0, 7,
     bytes.fromhex('898c86d8040000'), bytes.fromhex('888c06d8040000'),
     'prodmap: zapis dword -> bajt (mov [esi+eax+0x4D8],cl; usuwa kolizje z +0x5E0)'),
    (0x1CA21, 0, 7,
     bytes.fromhex('8b84887c030000'), None,
     'odczyt revmap (flagi slotu budynku): mov -> call stub movsx'),
    (0x1CA65, 0, 7,
     bytes.fromhex('8b84887c030000'), None,
     'odczyt revmap (zapytanie o dobro): mov -> call stub movsx'),
    (0x31F4A, 0, 7,
     bytes.fromhex('8b84917c030000'), None,
     'odczyt revmap (FUN_00431F37 bramka dobra): mov -> call stub movsx'),
]

STUB_A = bytes.fromhex('0fbe84' '08' '7c030000')   # movsx eax, byte [eax+ecx+0x37C]
STUB_B = bytes.fromhex('0fbe84' '11' '7c030000')   # movsx eax, byte [ecx+edx+0x37C]
RET = bytes([0xC3])


def build_entries():
    """Zwraca liste (rva, off, size, bajty, opis) z wyliczonymi rel32."""
    out = []
    for rva, off, size, old, new, desc in SITES:
        if new is None:
            cave = CAVE_A if old == bytes.fromhex('8b84887c030000') and rva in (0x1CA21, 0x1CA65) else CAVE_B
            rel = cave - (rva + 5)          # rel32 liczone od konca instrukcji call
            new = b'\xE8' + struct.pack('<i', rel) + b'\x90\x90'
            desc += ' (cel 0x%X)' % (BASE + cave)
        assert len(new) == size, (hex(rva), len(new), size)
        out.append((rva, off, size, new, desc))
    # stuby w code cave (.text, ostatnia strona, zera, brak referencji)
    out.append((CAVE_A, 0, 8, STUB_A, 'S1 stub A: movsx eax, byte [eax+ecx+0x37C]'))
    out.append((CAVE_A + 8, 0, 1, RET, 'S1 stub A: ret'))
    out.append((CAVE_B, 0, 8, STUB_B, 'S1 stub B: movsx eax, byte [ecx+edx+0x37C]'))
    out.append((CAVE_B + 8, 0, 1, RET, 'S1 stub B: ret'))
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
    for rva, off, size, old, new, desc in SITES:
        cur = bytes(img[rva + off:rva + off + size])
        ok = cur == old
        if not ok:
            bad += 1
        print('  0x%07X  %d B  jest %-21s oczekiwano %-21s %s' % (
            rva, size, cur.hex(' '), old.hex(' '), 'OK' if ok else 'ROZBIEZNOSC'))
    return bad


def check_cave_refs():
    img = load_image()
    bad = 0
    for i in range(len(img) - 4):
        v = int.from_bytes(img[i:i + 4], 'little')
        if BASE + CAVE_A - 0x10 <= v <= BASE + CAVE_B + 0x20:
            print('  UWAGA: offset pliku 0x%X zawiera wskaznik 0x%08X do cave' % (i, v))
            bad += 1
    print('=== wskaznikow do cave (VA 0x%X..0x%X): %d ===' % (
        BASE + CAVE_A - 0x10, BASE + CAVE_B + 0x20, bad))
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
        print('  0x%07X  %-8s %-28s %s  (%s)' % (
            rva, i.mnemonic, i.op_str, 'OK' if ok else 'BLAD', note))
        if not ok:
            fails.append('%s: 0x%X -> %s %s' % (note, rva, i.mnemonic, i.op_str))

    print('--- parser i mapy ---')
    expect(0x1575C, 'cmp', '0x42', 'guard liczby wpisow logicstock')
    expect(0x1578C, 'cmp', '0x7e', 'limit indeksu dobra logicstock')
    expect(0x15443, 'push', '0x7f', 'wypelnianie revmap 127')
    expect(0x1544F, 'rep stosb', '', 'wypelnianie revmap bajtami')
    expect(0x157B1, 'mov', 'byte ptr [esi + edi + 0x37c]', 'zapis revmap jako bajt')
    expect(0x15849, 'mov', 'byte ptr [esi + eax + 0x4d8]', 'zapis prodmap jako bajt')

    print('--- mostki do stubow ---')
    for rva, cave in ((0x1CA21, CAVE_A), (0x1CA65, CAVE_A), (0x31F4A, CAVE_B)):
        ins = dis(rva, 3)
        got = ' ; '.join('%s %s' % (i.mnemonic, i.op_str) for i in ins)
        ok = (len(ins) == 3 and ins[0].mnemonic == 'call'
              and ins[0].operands and (ins[0].operands[0].imm & 0xFFFFFFFF) == BASE + cave
              and ins[1].mnemonic == 'nop' and ins[2].mnemonic == 'nop')
        print('  0x%07X  %-40s %s' % (rva, got, 'OK' if ok else 'BLAD'))
        if not ok:
            fails.append('mostek 0x%X' % rva)

    print('--- stuby ---')
    expect(CAVE_A, 'movsx', 'byte ptr [eax + ecx + 0x37c]', 'stub A movsx')
    expect(CAVE_A + 8, 'ret', '', 'stub A ret')
    expect(CAVE_B, 'movsx', 'byte ptr [ecx + edx + 0x37c]', 'stub B movsx')
    expect(CAVE_B + 8, 'ret', '', 'stub B ret')

    print()
    if fails:
        print('WYNIK: BLAD (%d)' % len(fails))
        for f in fails:
            print('  -', f)
        return 1
    print('WYNIK: OK - wszystkie 13 punktow kontrolnych spelnione')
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
        print('zaktualizowano istniejacy blok PHASE2-S1')
    else:
        anchor = '}; // === SPRITE RENDERER BOUND CHECK REMOVED ==='
        if anchor not in txt:
            print('BLAD: brak kotwicy do wstawienia bloku')
            return 1
        txt = txt.replace(anchor, block + anchor, 1)
        print('wstawiono blok PHASE2-S1 (%d wpisow)' % len(entries))

    open(PATCHES, 'wb').write(txt.encode('utf-8'))
    print('zapisano', PATCHES)
    return 0


def main():
    if '--verify' in sys.argv:
        return verify()
    entries = build_entries()
    print('=== wpisy PHASE2-S1 (%d) ===' % len(entries))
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
