#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""Dodaje/usunie nazwe dobra 67 ("Smoła") w Data/text/pol/strings/gameobjects/goods.ini.

PO CO
-----
Dobro 67 ma juz `atomicForProduction 46` (patrz fix_atomic67.py) i jest produkowane
przez chatę smolarza, ale w UI wywoływało CRASH `0xC0000005` (AV READ @ NULL,
EIP=0x4E23E5) przy wnoszeniu drewna do chaty.

 lancuch dowodowy (disasm CN.PLMOD.exe):
   0x497EA5  callback sortowania listy zapasow budynku
     -> call 0x42F710   ; nazwa dobra (good, flag=2)
     -> call 0x4E23CA   ; porownanie nazw -> `movsx eax, byte ptr [esi]` (ESI=0)
   FUN_0042F710(good, flag): indeks = good*2 + (flag>1)  -> dla 67: 134/135
   FUN_0042BCAE(indeks): offset wpisu == -1  -> zwraca NULL
   `goods.ini` zawieralo `stringn` tylko 0..66 -> brak wpisu dla 67 -> NULL.

 `stringidmultiplier 2` oznacza, ze `stringn 67` zapisuje indeks 134, a kolejna
 linia `string` (liczba mnoga) indeks 135 - oba indexy sa uzywane przez UI
 (flag=1 -> pojedyncza, flag=2 -> mnoga).

 Licznik w naglowku `<CULTURES_CIF_BEGIN><03FD><%08X>` = liczba linii body
 (bez naglowka i `CULTURES_CIF_END`). Po dodaniu 2 linii: 137 -> 139 (0x8B).

UZYCIE (z katalogu glownego repo):
    python .ai\scripts\fix_goods_name67.py           # dodaje nazwe (z backupem)
    python .ai\scripts\fix_goods_name67.py --revert  # usuwa nazwe

Format pliku jest nienaruszony: cp1250, CRLF, bez BOM (zmiana na bajtach).
"""
import os
import re
import shutil
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
PATH = os.path.join(ROOT, 'Data', 'text', 'pol', 'strings', 'gameobjects', 'goods.ini')
STAMP = time.strftime('%Y%m%d_%H%M%S')
REVERT = '--revert' in sys.argv

SINGULAR = 'stringn 67 "Smoła"'
PLURAL = 'string "Smoły"'
HDR_RE = re.compile(rb'^<CULTURES_CIF_BEGIN><03FD><([0-9A-Fa-f]{8})>')
END_MARK = b'<CULTURES_CIF_END>'


def main():
    with open(PATH, 'rb') as f:
        raw = f.read()

    if raw.startswith(b'\xef\xbb\xbf'):
        print('BLAD: BOM w pliku - przerwij')
        return 1
    if b'\r\n' not in raw:
        print('BLAD: brak CRLF - przerwij')
        return 1

    lines = raw.split(b'\r\n')
    m = HDR_RE.match(lines[0])
    if not m:
        print('BLAD: nieczytelny naglowek CIF - przerwij')
        return 1
    n_hdr = int(m.group(1), 16)

    end_idx = next((i for i, l in enumerate(lines) if l.startswith(END_MARK)), None)
    if end_idx is None:
        print('BLAD: brak <CULTURES_CIF_END> - przerwij')
        return 1

    has = any(l.startswith(b'stringn 67 ') for l in lines)
    out = []
    for i, l in enumerate(lines):
        if i == end_idx:
            if REVERT:
                if not has:
                    print('BLAD: brak wpisu "stringn 67" - plik nietkniety')
                    return 1
                # usuwaj para: stringn 67 + najblizsze "string" po nim
                del out[-2:]
            else:
                if has:
                    print('BLAD: wpis "stringn 67" juz istnieje - plik nietkniety')
                    return 1
                out.append(SINGULAR.encode('cp1250'))
                out.append(PLURAL.encode('cp1250'))
        out.append(l)

    # nowy licznik = liczba linii body (bez naglowka i END)
    body = out[1:next(i for i, l in enumerate(out) if l.startswith(END_MARK))]
    n_new = len(body)
    out[0] = HDR_RE.sub(
        lambda mm: b'<CULTURES_CIF_BEGIN><03FD><%08X>' % n_new, out[0], count=1)

    new_raw = b'\r\n'.join(out)
    if new_raw.count(b'stringn 67 ') != (0 if REVERT else 1):
        print('BLAD: niespodziewana liczba wpisow "stringn 67" - plik nietkniety')
        return 1
    if not new_raw.endswith(b'\r\n'):
        print('BLAD: brak koncowego CRLF - przerwij')
        return 1

    backup = PATH + '.bak_name67_%s' % STAMP
    shutil.copy2(PATH, backup)
    with open(PATH, 'wb') as f:
        f.write(new_raw)

    print('OK: %s nazwa dobra 67, licznik naglowka 0x%X -> 0x%X, backup: %s'
          % ('usunieto' if REVERT else 'dodano', n_hdr, n_new, backup))
    print('rozmiar: %d -> %d B' % (len(raw), len(new_raw)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
