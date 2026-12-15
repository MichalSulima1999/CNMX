"""analyze_trade_limits.py — analiza limitu dobr w PANELU HANDLU (handel/ładowanie
pojazdu) w CN.PLMOD.exe. Read-only, nic nie modyfikuje.

Co sprawdza:
  1) statyczna tabela kandydatów `.rdata` VA 0x4F6590 (RVA 0xF6590):
     7 grup x 14 dwordów (grupa = typ pojazdu, 7 typów: `cmp $0x7,%eax` @ 0x414F04),
  2) ile slotów jest wolnych (wartość 0) i jaki jest najwyższy ID dobra w tabeli,
  3) parsuje `Data/logic/vehicletypes.ini` → flagi `logicgood N` (limit parsera
     w EXE: `cmp eax,0x37; jg` @ 0x415149 → dobra 1..55).

Użycie:  python .ai\\scripts\\analyze_trade_limits.py
Kod wyjścia: 0 = tabela nie zawiera dóbr > 55 (stan waniliowy), 1 = zawiera.
"""

import os
import re
import struct
import sys

GAME = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
EXE = os.path.join(GAME, 'CN.PLMOD.exe')
INI = os.path.join(GAME, 'Data', 'logic', 'vehicletypes.ini')

RVA = 0xF6590
GROUPS = 7
PER_GROUP = 14
PARSER_MAX_GOOD = 0x37      # `cmp eax,0x37; jg` @ 0x415149 (dobra 1..55)
UI_MAX_GOOD = 0x37          # `cmp edi,0x37` @ 0x4AA4AB, `cmp esi,0x37` @ 0x4AA58B


def dump_table():
    data = open(EXE, 'rb').read()
    tbl = struct.unpack_from('<%dI' % (GROUPS * PER_GROUP), data, RVA)
    print('tabela kandydatow handlu: VA 0x4F6590 (RVA 0x%X), %d dwordow'
          % (RVA, len(tbl)))
    for g in range(GROUPS):
        grp = tbl[g * PER_GROUP:(g + 1) * PER_GROUP]
        print('  grupa %d (typ pojazdu %d): %s'
              % (g, g, ' '.join('%3d' % v for v in grp)))
    nz = sorted(v for v in set(tbl) if v)
    free = sum(1 for v in tbl if v == 0)
    print()
    print('dobra w tabeli   : %s' % (nz,))
    print('max ID dobra     : %d' % (max(nz) if nz else -1))
    print('wolne sloty (0)  : %d z %d' % (free, len(tbl)))
    print('dobra > %d       : %s' % (PARSER_MAX_GOOD,
                                     [v for v in nz if v > PARSER_MAX_GOOD] or 'BRAK'))
    return tbl


def dump_ini():
    if not os.path.isfile(INI):
        print('brak pliku: %s' % INI)
        return []
    raw = open(INI, 'rb').read().decode('cp1250')
    ids = [int(m) for m in re.findall(r'^\s*logicgood\s+(\d+)', raw, re.M)]
    types = re.findall(r'^\s*type\s+(\d+)', raw, re.M)
    print()
    print('vehicletypes.ini : %d typow pojazdu, %d wpisow logicgood'
          % (len(types), len(ids)))
    if ids:
        print('unikalne dobra   : %d, max ID: %d'
              % (len(set(ids)), max(ids)))
        print('dobra > %d       : %s' % (PARSER_MAX_GOOD,
                                         sorted(v for v in set(ids)
                                                if v > PARSER_MAX_GOOD) or 'BRAK'))


def main():
    tbl = dump_table()
    dump_ini()
    print()
    print('Limity w kodzie (wymagaja rozszerzenia dla dóbr > %d):' % PARSER_MAX_GOOD)
    print('  parser logicgood : 0x415149  cmp eax,0x37; jg')
    print('  petla UI kandydatow: 0x4AA4AB cmp edi,0x37')
    print('  petla UI zaladowanych: 0x4AA58B cmp esi,0x37')
    print('  tabela kandydatow : .rdata 0x4F6590 (7 x 14 dwordow)')
    print('  flagi logicgood   : vehicletype+0x2C+good')
    print('  revmap            : vehicletype+0x78+good*4 (66 dwordow, wypelnianych -1)')
    bad = [v for v in set(tbl) if v and v > PARSER_MAX_GOOD]
    if bad:
        print('WYNIK: tabela zawiera dobra > %d: %s' % (PARSER_MAX_GOOD, bad))
        return 1
    print('WYNIK: OK - tabela nie zawiera dóbr > %d (handel ograniczony do 1..%d).'
          % (PARSER_MAX_GOOD, PARSER_MAX_GOOD))
    return 0


if __name__ == '__main__':
    sys.exit(main())
