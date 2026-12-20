#!/usr/bin/env python3
"""
FIX S2-1 (20.12): usun fantomowe popyty dobr testowych 67..70 z houses.ini.

Objaw (20.12, sesja na trade-test): tragarze (job 24) dostaja zadania ad0=67
([act5]), planner HQ 0x45FC5A wybiera dobro 67 565x ([fc5a]), 11328 zapytan
bramki do magazynow ([g431F37] htype=9 slot=50) - SUKAJAC ZABURAJAC, bo dla
dobr 67..70 NIE MA PRODUCENTA (martwe rekordy goodtypes).

Diagnoza: `logicstock 67..70` w budynkach tworzy popyt planisty ("magazyn/HQ
moze przechowywac to dobro" -> zadanie dowozu), a zrodo nie istnieje.

Fix (dane, odwracalne, backup *.bak_storm_<stamp>):
  1. HQ (logictype 1): USUN logicstock 67..70 (planista HQ = zrolo zlych
     zadan; HQ nie jest potrzebny do testu handlu miedzy magazynami).
  2. Magazyny (logictype 7/8/9): USUN logicstock 68..70, ZACHOWAJ logicstock 67
     (umowa trade-test to 67 <-> 1; addgoods 67 i wywoz handlarza wymagaja
     slotu w magazynie). Pozostaja 1 fantomowe dobro (67) - obserwacja w testcie;
     jesli nadal bedzie sukat, w2 = zrodlo na mapie (sterty) albo producent.

UWAGA: add_s21_testdata.py ZOSTAL zaktualizowany rownoczesnie (HOUSE_TYPES
bez typu 1; logicgood/goodtypes/nazwy bez zmian) - --write nie cofnie tej naprawy.

UZYCIE:
  python .ai/scripts/fix_s21_storm_data.py           # dry-run
  python .ai/scripts/fix_s21_storm_data.py --write   # zapis + backup
"""

from __future__ import annotations

import datetime
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(r"G:\Games\CnMod 1.2")
HOUSES = ROOT / "CN.PLMOD" / "types" / "houses.ini"

REMOVE = {
    1: [67, 68, 69, 70],       # HQ: wszystkie cztery
    7: [68, 69, 70],           # magazyny: tylko 68..70 (67 zostaje)
    8: [68, 69, 70],
    9: [68, 69, 70],
}


def read_lines(path: Path):
    raw = path.read_bytes()
    text = raw.decode("cp1250")
    nl = "\r\n" if "\r\n" in text else "\n"
    lines = text.split(nl)
    trailing = bool(lines) and lines[-1] == ""
    if trailing:
        lines.pop()
    return lines, nl, trailing


def main() -> int:
    write = "--write" in sys.argv
    lines, nl, trailing = read_lines(HOUSES)

    starts = [i for i, ln in enumerate(lines) if ln.strip().lower() == "[logichousetype]"]
    removals = []   # indeksy linii do usuniecia
    report = {}
    for k, i in enumerate(starts):
        end = starts[k + 1] if k + 1 < len(starts) else len(lines)
        typ = None
        for j in range(i + 1, end):
            s = lines[j].strip()
            if s.lower().startswith("logictype "):
                try:
                    typ = int(s.split()[1])
                except (IndexError, ValueError):
                    typ = None
                break
        if typ not in REMOVE:
            continue
        removed_here = []
        for j in range(i + 1, end):
            s = lines[j].strip()
            m = re.match(r"^logicstock\s+(\d+)\b", s)
            if m and int(m.group(1)) in REMOVE[typ]:
                removals.append(j)
                removed_here.append(int(m.group(1)))
        report[typ] = removed_here

    if not removals:
        print("Nic do usuniecia (houses.ini juz po fixie storm).")
        return 0

    for typ in sorted(report):
        print(f"  logictype {typ}: usuwam logicstock {report[typ]}")
    print(f"  razem linii do usuniecia: {len(removals)}")

    if not write:
        print("DRY-RUN: nic nie zapisano (--write aby zapisac)")
        return 0

    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    bak = HOUSES.with_name(HOUSES.name + ".bak_storm_" + stamp)
    shutil.copy2(HOUSES, bak)
    print(f"backup: {bak.name}")

    drop = set(removals)
    new = [ln for i, ln in enumerate(lines) if i not in drop]
    HOUSES.write_bytes((nl.join(new) + (nl if trailing else "")).encode("cp1250"))
    print(f"zapisano {HOUSES} ({len(lines)} -> {len(new)} linii)")

    # weryfikacja
    lines2, _, _ = read_lines(HOUSES)
    starts2 = [i for i, ln in enumerate(lines2) if ln.strip().lower() == "[logichousetype]"]
    ok = True
    for k, i in enumerate(starts2):
        end = starts2[k + 1] if k + 1 < len(starts2) else len(lines2)
        typ = None
        stock = {}
        for j in range(i + 1, end):
            s = lines2[j].strip()
            if s.lower().startswith("logictype "):
                try:
                    typ = int(s.split()[1])
                except (IndexError, ValueError):
                    typ = None
            m = re.match(r"^logicstock\s+(\d+)\b", s)
            if m:
                stock[int(m.group(1))] = stock.get(int(m.group(1)), 0) + 1
        if typ == 1:
            bad = [g for g in (67, 68, 69, 70) if g in stock]
            print(f"  HQ: logicstock 67..70 = {'CZYSTE' if not bad else bad}")
            ok &= not bad
        elif typ in (7, 8, 9):
            has67 = stock.get(67, 0) == 1
            bad = [g for g in (68, 69, 70) if g in stock]
            print(f"  magazyn {typ}: logicstock 67={stock.get(67, 0)} (oczekiwane 1), 68..70={'CZYSTE' if not bad else bad}")
            ok &= has67 and not bad
    print("VERIFY:", "OK" if ok else "BLEDY")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
