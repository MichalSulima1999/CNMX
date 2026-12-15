"""verify_goods_text_ids.py — odwzorowuje id-przypisanie loadera tekstow
(`FUN_0042be0f`) i sprawdza, ktore dobra maja nazwe.

Logika silnika (potwierdzona dekompilacja):
  * `FUN_0042be0f`: `stringidmultiplier` z sekcji `[control]` (tu 2);
    `stringn N` -> id = N * multiplier; kolejne `string` -> id = poprzednie+1.
  * `FUN_0042f710` (GetGoodString): id = good * 2 + (plural > 1 ? 1 : 0).
  * `FUN_0042bcae`: manager zwraca NULL, gdy id nie ma wpisu (tabela lookup
    ma -1) -> wywolanie UI dostaje NULL i dereferuje go (crash 0x43968A).

Uzycie:  python .ai\\scripts\\verify_goods_text_ids.py
          [--max-good 126] [--require-upto 66]
Kod wyjscia: 0 = wszystkie dobra 0..`--require-upto` maja nazwe; 1 = brak nazwy.
"""

import argparse
import os
import re
import sys

GAME = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
INI = os.path.join(GAME, 'Data', 'text', 'pol', 'strings', 'gameobjects', 'goods.ini')

STRN_RE = re.compile(r'^stringn\s+(\d+)\s+"(.*)"\s*$')
STR_RE = re.compile(r'^string\s+"(.*)"\s*$')
MULT_RE = re.compile(r'^stringidmultiplier\s+(\d+)\s*$')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--max-good', type=int, default=126)
    ap.add_argument('--require-upto', type=int, default=66,
                    help='obligatoryjny zakres dóbr z nazwą (granica ogólna dobra = 66)')
    args = ap.parse_args()

    raw = open(INI, 'rb').read()
    text = raw.decode('cp1250')
    lines = text.split('\r\n')

    mult = 1
    ids = {}          # id -> tekst
    last_id = None
    for ln in lines:
        m = MULT_RE.match(ln)
        if m:
            mult = int(m.group(1))
            continue
        m = STRN_RE.match(ln)
        if m:
            last_id = int(m.group(1)) * mult
            ids[last_id] = m.group(2)
            continue
        m = STR_RE.match(ln)
        if m:
            if last_id is None:
                print('BLAD: "string" bez "stringn": %r' % ln)
                return 1
            last_id = last_id + 1
            ids[last_id] = m.group(1)

    print('plik           : %s' % INI)
    print('mnoznik id     : %d' % mult)
    print('liczba wpisow  : %d (id 0..%d)' % (len(ids), max(ids) if ids else -1))

    missing = []
    for good in range(0, args.require_upto + 1):
        for plural in (1, 2):
            sid = good * mult + (1 if plural > 1 else 0)
            if sid not in ids:
                missing.append((good, plural, sid))
                break

    have = [g for g in range(0, args.max_good + 1)
            if g * mult in ids and g * mult + 1 in ids]
    print('dobra z nazwa  : %d (0..%d)' % (len(have), max(have) if have else -1))
    print('bez nazwy      : %s' % ([g for g in range(0, args.max_good + 1) if g not in have]))

    if missing:
        print('WYNIK: BLAD - dobra 0..%d bez nazwy (id poza tabela): %s'
              % (args.require_upto, missing[:20]))
        return 1
    print('WYNIK: OK - kazde dobro 0..%d ma nazwe (singular+plural).' % args.require_upto)
    return 0


if __name__ == '__main__':
    sys.exit(main())
