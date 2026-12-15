"""ensure_goods_names.py — pilnuje, zeby tabela tekstow dóbr (`goods.ini`) miala
nazwy dla kazdego dobra, ktore moze trafic do `selgood`/`prodmap` jednostki.

Kontekst (15.12.2026, crash po wyborze smolarza):
  panel pracownika (`FUN_004ac5dd..0x4ac6ef`, petla dobr 1..126 po patchu S1
  `0x4AC6E9`) buduje wiersz dla dobra o statusie `0x0B`/`0x0E` i pobiera jego
  nazwe przez `FUN_0042f710` (GetGoodString). Manager tekstow zwraca NULL dla
  id, ktorego nie ma w pliku -> `FUN_0043967d` (pomiar szerokosci tekstu)
  robi `mov al,[esi]` z ESI=0 -> AV READ @ 0x0 pod 0x43968A.

  Id w managerze = `stringn N` * `stringidmultiplier` (2) + kolejny `string`.
  Brak wpisu `stringn N` oznacza brak nazwy dobra N.

Uzycie:
  python .ai\\scripts\\ensure_goods_names.py                 # dry-run (raport)
  python .ai\\scripts\\ensure_goods_names.py --write         # zapis + backup
  python .ai\\scripts\\ensure_goods_names.py --write --from 67 --to 126 \\
         --name "Dobra {id}"

Format: cp1250, CRLF, bez BOM. Naglowek `<...<00000089>>` = liczba stringow + 3
(ta sama relacja co w pliku przed wycofaniem smoły: 136 stringow -> 0x8B).
"""

import argparse
import os
import re
import shutil
import sys
import time

GAME = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
INI = os.path.join(GAME, 'Data', 'text', 'pol', 'strings', 'gameobjects', 'goods.ini')

HDR_RE = re.compile(r'^<CULTURES_CIF_BEGIN><03FD><([0-9A-Fa-f]{8})>')
STRN_RE = re.compile(r'^stringn\s+(\d+)\s+"(.*)"\s*$')
STR_RE = re.compile(r'^string\s+"(.*)"\s*$')


def read_ini(path):
    raw = open(path, 'rb').read()
    if raw.startswith(b'\xef\xbb\xbf'):
        raise SystemExit('BOM w pliku - niepoprawne')
    text = raw.decode('cp1250')
    lines = text.split('\r\n')
    return raw, lines


def parse(lines):
    """-> (hdr_count, {good_id: (singular, plural)}, para_index)"""
    hdr = None
    goods = {}
    pending = None
    for i, ln in enumerate(lines):
        m = HDR_RE.match(ln)
        if m:
            hdr = int(m.group(1), 16)
            continue
        m = STRN_RE.match(ln)
        if m:
            pending = int(m.group(1))
            goods[pending] = [m.group(2), None]
            continue
        m = STR_RE.match(ln)
        if m:
            if pending is None:
                raise SystemExit('linia "string" bez "stringn": %r' % ln)
            goods[pending][1] = m.group(1)
            pending = None
    return hdr, goods


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--write', action='store_true', help='zapisz zmiany (domyslnie dry-run)')
    ap.add_argument('--from', dest='first', type=int, default=67)
    ap.add_argument('--to', dest='last', type=int, default=67)
    ap.add_argument('--name', default='Dobra {id}', help='tekst placeholdera ({id} = numer dobra)')
    args = ap.parse_args()

    if not os.path.isfile(INI):
        raise SystemExit('brak pliku: %s' % INI)
    raw, lines = read_ini(INI)
    hdr, goods = parse(lines)

    total = sum(1 for ln in lines if STRN_RE.match(ln) or STR_RE.match(ln))
    missing = [g for g in range(args.first, args.last + 1) if g not in goods]
    print('plik            : %s' % INI)
    print('naglowek        : %d (0x%02X)   stringow: %d' % (hdr, hdr, total))
    print('dobra w pliku   : %d (0..%d)' % (len(goods), max(goods) if goods else -1))
    print('brakujace nazwy : %s' % (missing if missing else 'brak'))

    if not missing:
        print('WYNIK: OK - wszystkie nazwy sa obecne, plik bez zmian.')
        return 0

    if not args.write:
        print('WYNIK: DRY-RUN - uzyj --write, aby zapisac.')
        return 0

    # wstawiamy brakujace pary tuz przed stopka, rosnaco (kolejne `string`
    # dostaja id = poprzednie+1, wiec kolejnosc musi byc rosnaca)
    footer = next((i for i, ln in enumerate(lines) if ln.startswith('<CULTURES_CIF_END>')), None)
    if footer is None:
        raise SystemExit('brak stopki <CULTURES_CIF_END>')
    add = []
    for g in missing:
        name = args.name.format(id=g)
        add.append('stringn %d "%s"' % (g, name))
        add.append('string "%s"' % name)
    lines[footer:footer] = add

    # naglowek = liczba stringow + 3 (jak w pliku przed wycofaniem smoly)
    total2 = total + len(add)
    new_hdr = total2 + 3
    for i, ln in enumerate(lines):
        if HDR_RE.match(ln):
            lines[i] = HDR_RE.sub(lambda m: '<CULTURES_CIF_BEGIN><03FD><%08X>' % new_hdr, ln, count=1)
            break

    out = '\r\n'.join(lines).encode('cp1250')
    stamp = time.strftime('%Y%m%d_%H%M%S')
    bak = INI + '.bak_goodsname_' + stamp
    shutil.copy2(INI, bak)
    with open(INI, 'wb') as f:
        f.write(out)

    # weryfikacja po zapisie
    raw2, lines2 = read_ini(INI)
    hdr2, goods2 = parse(lines2)
    still = [g for g in missing if g not in goods2]
    print('backup          : %s' % bak)
    print('zapis           : %d bajtow (bylo %d)' % (len(raw2), len(raw)))
    print('naglowek po     : %d (0x%02X)' % (hdr2, hdr2))
    print('dobra 67..126   : %s' % ('komplet' if not still else 'BRAKUJE %s' % still))
    print('CRLF=%d  LF-only=%d  BOM=%s' % (raw2.count(b'\r\n'),
                                          raw2.count(b'\n') - raw2.count(b'\r\n'),
                                          raw2.startswith(b'\xef\xbb\xbf')))
    if still:
        print('WYNIK: BLAD - brakujace nazwy po zapisie')
        return 1
    print('WYNIK: OK - nazwy dodane, plik cp1250/CRLF/BOM-free.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
