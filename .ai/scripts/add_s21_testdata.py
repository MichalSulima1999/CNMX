#!/usr/bin/env python3
"""
S2-1: dane testowe dobr 67..70 (Tymczasowe - wycofac po teście, wzorzec 14.12).

Cztery pliki (wszystkie poza gitem, backup *.bak_s21_<stamp> obok):

1. Data/logic/vehicletypes.ini (CIF-wrapper, licznik w naglowku):
   `logicgood 67..70` w typach 1,2,3,4,6 (sloty 60..63 - mieszczą się w
   tablicach kontenera 66 B; licznik logicgood 64 <= 66). Typ 5 (catapult,
   stockslots 0) nietknięty. Idempotentne (pomija gdy `logicgood 67` już jest).

2. CN.PLMOD/types/houses.ini (zwykly INI):
   `logicstock 67 <capacity> <flag>` po `logicstock 66 ...` w blokach
   logictype 7, 8, 9 (magazyny) - pojemnosc/flaga jak 66.
   FIX STORM (20.12): HQ (typ 1) i dobra 68..70 w magazynach USUNETE
   (fix_s21_storm_data.py) - fantomowy popyt planisty 0x45FC5A bez producenta;
   HQ nie jest potrzebny do testu handlu miedzy magazynami, a jedyna umowa
   fixture to 67 <-> 1 (woda). Smolarz (blok z `logicproduction 66`) nietknięty.

3. Data/logic/goodtypes.ini (zwykly INI, bez licznika):
   minimalne martwe rekordy type 68..70 (wzorzec wycofanej smoly 14.12:
   name "testN", type N, landscapetype 1 = tag void pomijany przez petle
   mapy S4a, bez pol harvestu/produkcji). Dobro 67 JUZ ma rekord ("tar"
   po wycofaniu) - nie ruszamy.

4. CN.PLMOD/types/cnmx_goods.ini (NOWY PLIK - rejestr dobr modowanych):
   dotąd pliku nie bylo i hook uzywal wbudowanego fallbacku (tylko good 66).
   Rejestr: wegiel 66 (kopia wartosci fallbacku) + TEST 67..70 (logi
   [slot66]/[g431F37]/[stockWrite] dla dobr 67..70 zadziałają).
   S2-4: usunac tylko wpisy testowe (wegiel zostaje).

UZYCIE:
  python .ai/scripts/add_s21_testdata.py           # dry-run (raport)
  python .ai/scripts/add_s21_testdata.py --write   # zapis + backupy
  python .ai/scripts/add_s21_testdata.py --verify  # stan po zapisie
"""

from __future__ import annotations

import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(r"G:\Games\CnMod 1.2")
VT = ROOT / "Data" / "logic" / "vehicletypes.ini"
HOUSES = ROOT / "CN.PLMOD" / "types" / "houses.ini"
GT = ROOT / "Data" / "logic" / "goodtypes.ini"
REG = ROOT / "CN.PLMOD" / "types" / "cnmx_goods.ini"

VT_TYPES = {1, 2, 3, 4, 6}
GOODS = [67, 68, 69, 70]
# FIX STORM (20.12, fix_s21_storm_data.py): HQ (typ 1) USUNIETY - logicstock
# 67..70 w HQ planista 0x45FC5A traktowal jako popyt (fantomowe zadania dla
# tragarzy bez producenta). Magazyny (7/8/9): TYLKO dobro 67 (umowa trade-test);
# 68..70 w magazynach = czysty fantom (nie sa w zadnej umowie fixture).
HOUSE_TYPES = {7: (45, 0), 8: (70, 0), 9: (120, 0)}
HOUSE_GOODS = [67]
HEADER_RE = re.compile(r"^(<CULTURES_CIF_BEGIN><[0-9A-Fa-f]+><)([0-9A-Fa-f]{8})(>.*)$")

REG_COAL = [
    ("good", "66"), ("landscapetype", "88"), ("job", "56"), ("house", "57"),
    ("carry_type", "19"), ("carry_source", "20"), ("icon_fallback", "3"),
]


def read_lines(path: Path):
    raw = path.read_bytes()
    text = raw.decode("cp1250")
    nl = "\r\n" if "\r\n" in text else "\n"
    lines = text.split(nl)
    trailing = bool(lines) and lines[-1] == ""
    if trailing:
        lines.pop()
    return lines, nl, trailing, raw


def write_lines(path: Path, lines, nl, trailing, stamp: str, tag: str):
    bak = path.with_name(path.name + ".bak_" + tag + "_" + stamp)
    shutil.copy2(path, bak)
    blob = nl.join(lines) + (nl if trailing else "")
    path.write_bytes(blob.encode("cp1250"))
    print(f"  zapisano {path} ({len(blob)} B), backup {bak.name}")


def do_vehicletypes(write: bool) -> bool:
    lines, nl, trailing, raw = read_lines(VT)
    m = HEADER_RE.match(lines[0])
    if not m:
        raise SystemExit(f"BLAD: brak naglowka CIF w {VT}")
    old_count = int(m.group(2), 16)
    content = len(lines) - 2
    if old_count != content:
        raise SystemExit(f"BLAD: naglowek {old_count} != linii content {content}")

    starts = [i for i, ln in enumerate(lines) if ln.strip().lower() == "[vehicletype]"]
    inserts = []
    for k, i in enumerate(starts):
        end = starts[k + 1] if k + 1 < len(starts) else len(lines)
        typ = None
        last_lg = None
        has67 = False
        for j in range(i + 1, end):
            s = lines[j].strip().lower()
            if s.startswith("type "):
                try:
                    typ = int(s.split()[1])
                except (IndexError, ValueError):
                    typ = None
            if s.startswith("logicgood "):
                last_lg = j
                if s == "logicgood 67":
                    has67 = True
        if typ in VT_TYPES:
            if has67:
                print(f"  vehicletypes type {typ}: juz ma logicgood 67 - pomijam")
                continue
            if last_lg is None:
                raise SystemExit(f"BLAD: type {typ} bez logicgood")
            inserts.append(last_lg + 1)

    if not inserts:
        print("  vehicletypes: nic do zrobienia (idempotentne)")
        return False

    add = [f"logicgood {g}" for g in GOODS]
    new = list(lines)
    for at in sorted(inserts, reverse=True):
        new[at:at] = add
    new_content = len(new) - 2
    new[0] = m.group(1) + ("%08X" % new_content) + m.group(3)
    print(f"  vehicletypes: +{len(add) * len(inserts)} wpisow ({len(inserts)} sekcje), "
          f"naglowek {old_count:08X} -> {new_content:08X}")
    if write:
        write_lines(VT, new, nl, trailing, STAMP, "s21")
    return True


def do_houses(write: bool) -> bool:
    lines, nl, trailing, raw = read_lines(HOUSES)
    # bloki [logichousetype]
    starts = [i for i, ln in enumerate(lines) if ln.strip().lower() == "[logichousetype]"]
    changed = False
    inserts = []   # (line_idx, [new lines])
    for k, i in enumerate(starts):
        end = starts[k + 1] if k + 1 < len(starts) else len(lines)
        typ = None
        stock66 = None
        has67 = False
        for j in range(i + 1, end):
            s = lines[j].strip()
            if s.lower().startswith("logictype "):
                try:
                    typ = int(s.split()[1])
                except (IndexError, ValueError):
                    typ = None
            if s.lower().startswith("logicstock 66"):
                stock66 = j
            if s.lower().startswith("logicstock 67"):
                has67 = True
        if typ in HOUSE_TYPES and stock66 is not None and not has67:
            cap, flag = HOUSE_TYPES[typ]
            newln = [f"logicstock {g} {cap} {flag}" for g in HOUSE_GOODS]
            inserts.append((stock66 + 1, newln))
            changed = True
            print(f"  houses: typ {typ} - +{len(newln)} logicstock po L{stock66 + 1}")
        elif typ in HOUSE_TYPES and has67:
            print(f"  houses: typ {typ} - juz ma logicstock 67 - pomijam")
    if not changed:
        print("  houses: nic do zrobienia (idempotentne)")
        return False
    new = list(lines)
    for at, addln in sorted(inserts, reverse=True):
        new[at:at] = addln
    if write:
        write_lines(HOUSES, new, nl, trailing, STAMP, "s21")
    return True


def do_goodtypes(write: bool) -> bool:
    lines, nl, trailing, raw = read_lines(GT)
    existing = set()
    for ln in lines:
        s = ln.strip()
        if s.lower().startswith("type "):
            try:
                existing.add(int(s.split()[1]))
            except (IndexError, ValueError):
                pass
    missing = [g for g in (68, 69, 70) if g not in existing]
    if not missing:
        print("  goodtypes: rekordy 68..70 juz istnieja - pomijam")
        return False
    new = list(lines)
    # usun koncowe puste linie, dopisz rekordy, zachuj trailing
    while new and new[-1].strip() == "":
        new.pop()
    for g in missing:
        new.append("[goodtype]")
        new.append(f'name "test{g}"')
        new.append(f"type {g}")
        new.append("landscapetype 1")
        new.append("isProducedOnMapFlag 0")
        new.append("")
    print(f"  goodtypes: +{len(missing)} rekordow martwych {missing} (landscapetype 1 = void)")
    if write:
        write_lines(GT, new, nl, trailing, STAMP, "s21")
    return True


def do_registry(write: bool) -> bool:
    if REG.exists():
        txt = REG.read_text(encoding="ascii", errors="replace")
        if "[modded_good]" in txt and "good 67" in txt:
            print("  rejestr: juz istnieje z wpisami testowymi - pomijam")
            return False
        print(f"  UWAGA: rejestr {REG} istnieje bez wpisow testowych - NADPISUJE (backup)")
    out = []
    out.append("; Rejestr dobr modowanych (cnmod_hook: LoadModdedGoodsIni).")
    out.append("; Wegiel 66 = kopia wbudowanego fallbacku (plik utworzony 19.12 w ramach S2-1).")
    out.append("[modded_good]")
    for k, v in REG_COAL:
        out.append(f"{k} {v}")
    out.append("")
    out.append("; === TEST S2-1 (dobra 67..70) - USUNAC W S2-4 PO ZALICZENIU TESTU ===")
    for g in GOODS:
        out.append("[modded_good]")
        out.append(f"good {g}")
        out.append("landscapetype 1")
        out.append("job 0")
        out.append("house 0")
        out.append("carry_type 0")
        out.append("carry_source 0")
        out.append("icon_fallback -1")
        out.append("")
    blob = "\r\n".join(out).encode("ascii")
    if write:
        if REG.exists():
            bak = REG.with_name(REG.name + ".bak_s21_" + STAMP)
            shutil.copy2(REG, bak)
            print(f"  backup {bak.name}")
        REG.write_bytes(blob)
        print(f"  zapisano {REG} ({len(blob)} B, ASCII, CRLF)")
    return True


def verify() -> int:
    ok = True
    # 1. vehicletypes
    lines, _, _, _ = read_lines(VT)
    m = HEADER_RE.match(lines[0])
    cnt = int(m.group(2), 16)
    content = len(lines) - 2
    n67 = sum(1 for ln in lines if ln.strip() == "logicgood 67")
    print(f"vehicletypes: naglowek=0x{cnt:X} content={content} ({'OK' if cnt == content else 'BLAD'}), logicgood 67 x{n67} (oczekiwane 5)")
    ok &= cnt == content and n67 == 5
    # 2. houses
    lines, _, _, _ = read_lines(HOUSES)
    n67 = sum(1 for ln in lines if ln.strip().startswith("logicstock 67"))
    n68 = sum(1 for ln in lines if ln.strip().startswith("logicstock 68"))
    print(f"houses: logicstock 67 x{n67} (oczekiwane 3: typy 7/8/9), logicstock 68 x{n68} (oczekiwane 0)")
    ok &= n67 == 3 and n68 == 0
    # 3. goodtypes
    lines, _, _, _ = read_lines(GT)
    have = set()
    for ln in lines:
        s = ln.strip()
        if s.lower().startswith("type "):
            try:
                have.add(int(s.split()[1]))
            except ValueError:
                pass
    need = {68, 69, 70} <= have
    print(f"goodtypes: rekordy 68..70: {'OK' if need else 'BRAK'}")
    ok &= need
    # 4. rejestr
    if REG.exists():
        txt = REG.read_text(encoding="ascii")
        has_all = all(f"good {g}" in txt for g in GOODS) and "good 66" in txt
        print(f"rejestr cnmx_goods.ini: {'OK' if has_all else 'BLAD'} ({len(txt)} B)")
        ok &= has_all
    else:
        print("rejestr cnmx_goods.ini: BRAK")
        ok = False
    print("VERIFY:", "OK" if ok else "BLEDY")
    return 0 if ok else 1


STAMP = datetime.now().strftime("%Y%m%d_%H%M%S")


def main() -> int:
    args = sys.argv[1:]
    if "--verify" in args:
        return verify()
    write = "--write" in args
    print("=== add_s21_testdata.py (dobra testowe 67..70, TYMCZASOWE) ===")
    print("vehicletypes.ini:")
    do_vehicletypes(write)
    print("houses.ini:")
    do_houses(write)
    print("goodtypes.ini:")
    do_goodtypes(write)
    print("cnmx_goods.ini:")
    do_registry(write)
    if not write:
        print("DRY-RUN: nic nie zapisano (--write aby zapisac)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
