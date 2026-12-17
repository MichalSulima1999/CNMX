"""editor_limits_asm.py — asortyment granic w .text edytora (Edytor podstawowy.exe).

Dla kazdego zakresu (funkcja) wypisuje instrukcje porownujace z granicami
0x37/0x38/0x3f/0x41/0x42/0x43/0x7e/0x7f oraz rozmiarami tabel
0x35a0/0x3670/0x108/0x1fc/0x151bc — z kontekstem +-3 instrukcje.

Adresy VA; RVA = VA - 0x400000.

Uzycie: python .ai\\scripts\\editor_limits_asm.py [sciezka_do_exe]
Nic nie modyfikuje.
"""
import re
import sys

from capstone import Cs, CS_ARCH_X86, CS_MODE_32
import pefile

DEFAULT_EXE = r'G:\Games\CnMod 1.2\Edytor podstawowy.exe'

RANGES = [
    ('0x4566de', 'parser CN.PLMOD\\types\\houses.ini'),
    ('0x449d5b', 'parser goodgraphics.ini'),
    ('0x47aa94', 'parser Data\\logic\\goodtypes.ini'),
    ('0x455e54', 'rozwiazywacz nazwa->id dobra'),
    ('0x45f95a', 'parser Data\\logic\\vehicletypes.ini'),
    ('0x46a87b', 'zapis staticobjects.inc'),
    ('0x430a89', 'zapis misc.inc / tradeagreement'),
    ('0x44d148', 'rysowanie ladunku pojazdu'),
    ('0x45fe97', 'parser tribetypes.ini'),
    ('0x41df9c', 'petla house-links 1 (EtapD 0x41DF9C)'),
    ('0x41edf4', 'petla house-links 2 (EtapD 0x41EDF4)'),
    ('0x40a648', 'setter limit (EtapD 0x40A648)'),
]

VALUES = {0x37, 0x38, 0x3F, 0x41, 0x42, 0x43, 0x7E, 0x7F,
          0x35A0, 0x3670, 0x108, 0x1FC, 0x151BC, 0xD04, 0x77, 0x189, 0x624}


def main():
    exe = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_EXE
    pe = pefile.PE(exe)
    img = pe.OPTIONAL_HEADER.ImageBase
    text = None
    tva = 0
    for sec in pe.sections:
        if b'.text' in sec.Name:
            text = sec.get_data()
            tva = img + sec.VirtualAddress
            break
    if text is None:
        print('brak sekcji .text w %s' % exe)
        return 2

    md = Cs(CS_ARCH_X86, CS_MODE_32)
    md.detail = True

    def disasm_from(va, length):
        off = va - tva
        if off < 0 or off >= len(text):
            return []
        return list(md.disasm(text[off:off + length], va))

    print('EXE: %s   ImageBase 0x%X' % (exe, img))
    print()
    for start_s, desc in RANGES:
        start = int(start_s, 16)
        body = disasm_from(start, 0x1200)
        if not body:
            print('=== %s (%s): brak instrukcji w .text ===' % (start_s, desc))
            print()
            continue
        hits = []
        for i, ins in enumerate(body):
            if ins.mnemonic not in ('cmp', 'sub', 'and', 'mov', 'push', 'lea',
                                    'imul', 'test'):
                continue
            for m in re.finditer(r'0x([0-9a-fA-F]+)', ins.op_str):
                v = int(m.group(1), 16)
                if v in VALUES:
                    hits.append((i, v, ins))
                    break
        print('=== %s  (%s)  — trafienia: %d ===' % (start_s, desc, len(hits)))
        shown = set()
        for i, v, ins in hits:
            if ins.address in shown:
                continue
            shown.add(ins.address)
            print('  --- VA 0x%08X  RVA 0x%05X  %s %s  (imm 0x%X)'
                  % (ins.address, ins.address - img, ins.mnemonic, ins.op_str, v))
            for j in range(max(0, i - 2), min(len(body), i + 4)):
                mark = '>>' if j == i else '  '
                print('      %s %08X: %-7s %s'
                      % (mark, body[j].address, body[j].mnemonic, body[j].op_str))
        print()
    return 0


if __name__ == '__main__':
    sys.exit(main())
