#!/usr/bin/env python3
"""
FIX S2-1 (20.12, druga proba): rekord typu 67 w goodtypes.ini nadal mial
POLA PRODUKCJI po wycofaniu smoly (14.12 zostawily `isInputGoodFlag 1`,
`isProducedInHouseFlag 1`, `productionInputGoods 5`, `atomicForProduction 46`).

Dowody (sesje 19/20.12 na trade-test; `.ai/tmp/s2/session_last.log` + log):
  * planner HQ 0x45FC5A wybral dobro 67 AZ 565x (poprzednia sesja) + 217x
    (nowa), a dobr 66, 68, 69, 70 - NIGDY (0 wyborow), mimo iZe 68..70 mialy
    w poprzedniej sesji logicstock w magazynach -> zrodlem fantazmu jest
    REKORD (isProducedInHouseFlag), a nie slot magazynu;
  * [act5] ad0=67 x565/x217 - tragarze dostawali zadania niesienia 67 bez
    zrodla -> wiece ksiazek szukania ("suwa sie po ziemi"), plannera
    zamieciala w petli (23228 lini [g431F37] na suite skanow 67..126,
    cmpGate=5000 = cap), slot66=0 w nowej sesji (zerowy realny transport);
  * 68..70 = minimalne rekordy (name/type/landscapetype 1/isProducedOnMapFlag 0)
    -> NIGDY nie wybrane -> wzorzec dla 67.

Fix: rekord typu 67 -> minimalny (jak 68..70), z zachowana nazwa "tar"
(historycznie po wycofaniu 14.12). Backup *.bak_s21fix67_<stamp>.
Idempotentne (pomija, jesli rekord juz jest minimalny).

UZYCIE:
  python .ai/scripts/fix_s21_good67_record.py           # dry-run
  python .ai/scripts/fix_s21_good67_record.py --write   # zapis + backup
  python .ai/scripts/fix_s21_good67_record.py --verify  # stan po fixie
"""

from __future__ import annotations

import datetime
import shutil
import sys
from pathlib import Path

ROOT = Path(r"G:\Games\CnMod 1.2")
GT = ROOT / "Data" / "logic" / "goodtypes.ini"

# minimalny rekord (wzorzec 68..70 + historyczna nazwa tar)
MINIMAL_67 = [
    'name "tar"',
    "type 67",
    "landscapetype 1",
    "isProducedOnMapFlag 0",
]
# pola produkcji/landscape, ktorych NIE MOZE byc w martwym rekordzie
FORBIDDEN = ("isInputGoodFlag", "isProducedInHouseFlag", "productionInputGoods",
             "atomicForProduction", "landscapeToHarvest", "landscapeToPickup",
             "landscapeToStore")


def read_lines(path: Path):
    raw = path.read_bytes()
    text = raw.decode("cp1250")
    nl = "\r\n" if "\r\n" in text else "\n"
    lines = text.split(nl)
    trailing = bool(lines) and lines[-1] == ""
    if trailing:
        lines.pop()
    return lines, nl, trailing


def find_block(lines, want_type):
    """Zwraca (start, end) bloku [goodtype] o type == want_type."""
    starts = [i for i, ln in enumerate(lines) if ln.strip().lower() == "[goodtype]"]
    for k, i in enumerate(starts):
        end = starts[k + 1] if k + 1 < len(starts) else len(lines)
        typ = None
        for j in range(i + 1, end):
            s = lines[j].strip()
            if s.lower().startswith("type "):
                try:
                    typ = int(s.split()[1])
                except (IndexError, ValueError):
                    typ = None
                break
        if typ == want_type:
            return i, end
    return None, None


def block_fields(lines, start, end):
    return [ln.strip() for ln in lines[start + 1:end] if ln.strip()]


def verify() -> int:
    lines, _, _ = read_lines(GT)
    start, end = find_block(lines, 67)
    if start is None:
        print("BLAD: brak bloku type 67")
        return 1
    fields = block_fields(lines, start, end)
    bad = [f for f in fields if f.split()[0] in FORBIDDEN]
    minimal_ok = fields == MINIMAL_67
    print(f"  blok type 67 (L{start + 1}): pola={fields}")
    print(f"  minimalny (jak 68..70 + nazwa tar): {minimal_ok}")
    print(f"  pola produkcji/landscape: {bad if bad else 'BRAK (OK)'}")
    ok = minimal_ok and not bad
    for g in (68, 69, 70):
        s2, e2 = find_block(lines, g)
        f2 = block_fields(lines, s2, e2) if s2 is not None else None
        print(f"  blok type {g}: {f2}")
        ok &= f2 is not None and not any(f.split()[0] in FORBIDDEN for f in f2)
    print("VERIFY:", "OK" if ok else "BLEDY")
    return 0 if ok else 1


def main() -> int:
    if "--verify" in sys.argv[1:]:
        return verify()
    write = "--write" in sys.argv
    lines, nl, trailing = read_lines(GT)
    start, end = find_block(lines, 67)
    if start is None:
        sys.exit("BLAD: brak bloku type 67 w goodtypes.ini")
    fields = block_fields(lines, start, end)
    if fields == MINIMAL_67:
        print("Rekord 67 juz minimalny - nic do zrobienia (idempotentne).")
        return 0
    print(f"  rekord 67 przed: {fields}")
    print(f"  rekord 67 po:    {MINIMAL_67}")
    if not write:
        print("DRY-RUN: nic nie zapisano (--write aby zapisac)")
        return 0
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    bak = GT.with_name(GT.name + ".bak_s21fix67_" + stamp)
    shutil.copy2(GT, bak)
    print(f"backup: {bak.name}")
    new = lines[:start + 1] + MINIMAL_67 + lines[end:]
    GT.write_bytes((nl.join(new) + (nl if trailing else "")).encode("cp1250"))
    print(f"zapisano {GT} ({len(lines)} -> {len(new)} linii)")
    return verify()


if __name__ == "__main__":
    sys.exit(main())
