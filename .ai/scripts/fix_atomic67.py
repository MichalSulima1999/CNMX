#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""Zmiana `atomicForProduction` dla dobra 67 ("tar") w Data/logic/goodtypes.ini.

PO CO
-----
Dobro 67 ma waniliowe `atomicForProduction 38`. Atomic 38 jest dozwolony tylko dla
zawodu 22 ("fisher"), a zawod 56 ("smolarz") dopuszcza atomic 46 (dodany 20.10 dla
wegla). Bramka `0x45C1A6` w `FUN_0045C17B` sprawdza `byte[pJobs + job*0x88 + 0x24 +
atomic]` -> dla (job 56, atomic 38) = 0 -> brak task setu produkcyjnego -> tar nie
jest produkowany. Wegiel (66) dziala wylacznie dlatego, ze jego `atomicForProduction`
zmieniono recznie z 38 na 46 (21.10) - potwierdzone porownaniem backupow
`goodtypes.ini.bak_20261020_232318` vs `goodtypes.ini.bak_20261021_200119`.

Skrypt ustawia dla dobra 67 `atomicForProduction 46` (identycznie jak wegiel).
Produkt i receptura biora sie z `selgood` (`0x4689B8`, `0x468BDC`), wiec atomic
decyduje tylko o animacji - chata wyprodukuje TAR, nie wegiel.

Uzycie (z katalogu glownego repo):
    python .ai\scripts\fix_atomic67.py           # 38 -> 46 (z backupem)
    python .ai\scripts\fix_atomic67.py --revert  # 46 -> 38 (przywrocenie wanilii)

Format pliku jest nienaruszony: cp1250, CRLF, bez BOM (zmiana na bajtach).
"""
import os
import shutil
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
PATH = os.path.join(ROOT, 'Data', 'logic', 'goodtypes.ini')
STAMP = time.strftime('%Y%m%d_%H%M%S')
REVERT = '--revert' in sys.argv


def main():
    with open(PATH, 'rb') as f:
        raw = f.read()

    if raw.startswith(b'\xef\xbb\xbf'):
        print('BLAD: BOM w pliku - przerwij')
        return 1
    if b'\r\n' not in raw:
        print('BLAD: brak CRLF - przerwij')
        return 1

    head, sep, body = raw.partition(b'[goodtype]\r\n')
    if not sep:
        print('BLAD: brak sekcji [goodtype] - przerwij')
        return 1

    old, new = (b'atomicForProduction 38', b'atomicForProduction 46')
    if REVERT:
        old, new = new, old

    parts = body.split(b'[goodtype]\r\n')
    changed = 0
    out = []
    for part in parts:
        if (b'type 67' in part) and (b'"tar"' in part) and (old in part):
            part = part.replace(old, new)
            changed += 1
        out.append(part)

    if changed != 1:
        print('BLAD: oczekiwano 1 zmiany, wykonano %d - plik nietkniety' % changed)
        return 1

    new_raw = head + sep + b'[goodtype]\r\n'.join(out)
    if new_raw.count(b'atomicForProduction') != raw.count(b'atomicForProduction'):
        print('BLAD: zmiana liczby wpisow - plik nietkniety')
        return 1

    backup = PATH + '.bak_atomic67_%s' % STAMP
    shutil.copy2(PATH, backup)
    with open(PATH, 'wb') as f:
        f.write(new_raw)

    print('OK: zmieniono 1 blok (type 67, %s), backup: %s'
          % ('46 -> 38' if REVERT else '38 -> 46', backup))
    print('rozmiar: %d -> %d B' % (len(raw), len(new_raw)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
