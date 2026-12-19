#!/usr/bin/env python3
"""
Generuje mape-fixture CN.PLMAPS\\S2A_HANDEL z donora CN.PLMAPS\\Dreamway
do testu S2a (handel dobrem 66 / Wegiel z umowami mapowymi).

Dlaczego CN.PLMAPS\\ a nie usermaps\\:
  FUN_00410b58 (0x41086a.c) skanuje CN.PLMAPS\\ jako rozpakowane podkatalogi
  z map.ini, natomiast UserMaps\\ tylko jako spakowane pliki .c2m.

Zmiany wzgledem Dreamway (bez edycji CN.PLMOD/types/houses.ini):
  - map.ini: unikalny mapguid (koniec: 83 50 65 1 = "S2A\x01")
  - text/pol/strings.ini: nazwa "S2A Handel 66" i opis (czyste ASCII, CRLF)
  - misc.inc: umowy na magazynie AI 1002 (gracz 3, juz neutralny):
      66 1 <-> 4 2 (Wegiel -> Drewno) oraz 4 2 <-> 66 1 (Drewno -> Wegiel)
      + zachowane waniliowe umowy kontrolne
  - staticobjects.inc:
      * przy sethouse 3 "viking stock" ... 1002: dopisane addgoods 66/4/2/1 po 20
      * dodany magazyn gracza 0: sethouse 0 "viking stock" 1 1 99 114 2000 + addgoods 66/4/2/1 po 20
      * dodany wozek i handlarz gracza 0:
          setvehicle 0 "viking" "handcart" 102 117 0
          sethuman 0 "viking" "trader" 101 117 0 0
          attachtovehicle 102 117
  - mission.inc: dopisane aktywne ExploreArea 0 120 192 25 (odslania magazyn AI 1002)

Uzycie:
  python .ai/scripts/make_s2a_trade_map.py           # utworz / nadpisz
  python .ai/scripts/make_s2a_trade_map.py --verify  # zweryfikuj istniejacy fixture
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

ROOT = Path(r"G:\Games\CnMod 1.2")
DONOR = ROOT / "CN.PLMAPS" / "Dreamway"
DEST = ROOT / "CN.PLMAPS" / "S2A_HANDEL"

OLD_GUID = "mapguid 11 210 51 203 196 206 169 74 165 39 194 172 157 150 180 29"
NEW_GUID = "mapguid 11 210 51 203 196 206 169 74 165 39 194 172 83 50 65 1"

AI_STOCK_ANCHOR = 'sethouse 3 "viking stock" 1 1 120 192 1002'
AI_STOCK_END = 'addgoods "wood" 10'

ADD_GOODS_BLOCK = [
    "addgoods 66 20",
    "addgoods 4 20",
    "addgoods 2 20",
    "addgoods 1 20",
]

PLAYER0_FIXTURE_BLOCK = [
    'sethouse 0 "viking stock" 1 1 99 114 2000',
    *ADD_GOODS_BLOCK,
    'setvehicle 0 "viking" "handcart" 102 117 0',
    'sethuman 0 "viking" "trader" 101 117 0 0',
    "attachtovehicle 102 117",
]

TRADE_AGREEMENTS_S2A = [
    "tradeagreement 1002 66 1 4 2",
    "tradeagreement 1002 4 2 66 1",
]

EXPLORE_BLOCK = (
    "\r\n[MissionData]\r\n"
    'debuginfo "S2A reveal AI stock 1002"\r\n'
    "description -1\r\n"
    "active 1\r\n"
    "visible 0\r\n"
    'goal "True"\r\n'
    'result "ExploreArea" 0 120 192 25\r\n'
)


def read_cp1250(path: Path) -> str:
    return path.read_bytes().decode("cp1250").replace("\r\n", "\n").replace("\r", "\n")


def write_cp1250_crlf(path: Path, text: str) -> None:
    norm = text.replace("\r\n", "\n").replace("\r", "\n")
    if not norm.endswith("\n"):
        norm += "\n"
    data = norm.replace("\n", "\r\n").encode("cp1250")
    assert not data.startswith(b"\xef\xbb\xbf"), f"BOM w {path}"
    path.write_bytes(data)


def build_fixture() -> None:
    if not DONOR.is_dir():
        sys.exit(f"Brak donora: {DONOR}")

    if DEST.exists():
        shutil.rmtree(DEST)
    shutil.copytree(DONOR, DEST)

    # 1. map.ini — unikalny mapguid
    map_ini = DEST / "map.ini"
    txt = read_cp1250(map_ini)
    if OLD_GUID not in txt:
        sys.exit(f"Nie znaleziono oczekiwanego mapguid w {map_ini}")
    write_cp1250_crlf(map_ini, txt.replace(OLD_GUID, NEW_GUID, 1))

    # 2. text/pol/strings.ini — nazwa i opis (ASCII, CRLF, bez BOM)
    strings_ini = DEST / "text" / "pol" / "strings.ini"
    strings_text = (
        "[text]\n"
        'stringn 0 "S2A Handel 66"\n'
        'stringn 1 "Mapa testowa S2a: handel weglem (dobro 66) z AI gracz 3 (magazyn 1002)."\n'
        'stringn 3 "Zaplac na przyjazny"\n'
        'stringn 4 "Zaplac na neutralny"\n'
        'stringn 50 "Gracz 0 (Viking)"\n'
        'stringn 51 "Le Grand"\n'
        'stringn 52 "Huzursuz kaba"\n'
        'stringn 53 "AI Handel (Viking)"\n'
    )
    write_cp1250_crlf(strings_ini, strings_text)

    # 3. misc.inc — umowy 66 <-> 4 na magazynie AI 1002 (na gorze listy)
    misc_inc = DEST / "misc.inc"
    txt = read_cp1250(misc_inc)
    marker = "[misc_tradeagreement]\n"
    if marker not in txt:
        sys.exit(f"Brak sekcji [misc_tradeagreement] w {misc_inc}")
    insert = marker + "\n".join(TRADE_AGREEMENTS_S2A) + "\n"
    write_cp1250_crlf(misc_inc, txt.replace(marker, insert, 1))

    # 4. staticobjects.inc — addgoods 66/4/2/1 do AI 1002 + magazyn 2000 + handcart + trader
    so_inc = DEST / "staticobjects.inc"
    lines = read_cp1250(so_inc).split("\n")
    idx_ai = None
    for i, line in enumerate(lines):
        if line.strip() == AI_STOCK_ANCHOR:
            idx_ai = i
            break
    if idx_ai is None:
        sys.exit(f"Nie znaleziono {AI_STOCK_ANCHOR!r} w {so_inc}")

    idx_end = None
    for j in range(idx_ai + 1, min(idx_ai + 15, len(lines))):
        if lines[j].strip() == AI_STOCK_END:
            idx_end = j
            break
        if lines[j].strip().startswith("sethouse "):
            break
    if idx_end is None:
        sys.exit(f"Nie znaleziono konca addgoods dla magazynu 1002 po linii {idx_ai + 1}")

    new_lines = (
        lines[: idx_end + 1]
        + ADD_GOODS_BLOCK
        + PLAYER0_FIXTURE_BLOCK
        + lines[idx_end + 1 :]
    )
    write_cp1250_crlf(so_inc, "\n".join(new_lines))

    # 5. mission.inc — odsloniecie okolic magazynu AI 1002
    mission_inc = DEST / "mission.inc"
    txt = read_cp1250(mission_inc)
    write_cp1250_crlf(mission_inc, txt.rstrip("\n") + "\n" + EXPLORE_BLOCK.replace("\r\n", "\n"))

    print(f"OK: utworzono {DEST}")


def verify_fixture() -> None:
    required = [
        "map.ini",
        "map.dat",
        "misc.inc",
        "staticobjects.inc",
        "player.inc",
        "ai.inc",
        "mission.inc",
        r"text\pol\strings.ini",
    ]
    for rel in required:
        p = DEST / rel
        assert p.is_file(), f"Brak pliku: {p}"
        if p.suffix.lower() in {".ini", ".inc"}:
            raw = p.read_bytes()
            assert not raw.startswith(b"\xef\xbb\xbf"), f"BOM w {p}"
            assert b"\r\r\n" not in raw, f"Podwojne CR w {p}"
            txt = raw.decode("cp1250")
            assert "\ufffd" not in txt, f"U+FFFD w {p}"

    map_txt = read_cp1250(DEST / "map.ini")
    assert NEW_GUID in map_txt, "Brak nowego mapguid w map.ini"
    assert OLD_GUID not in map_txt, "Stary mapguid w map.ini"

    misc_txt = read_cp1250(DEST / "misc.inc")
    for line in TRADE_AGREEMENTS_S2A:
        assert line in misc_txt, f"Brak umowy w misc.inc: {line}"

    so_txt = read_cp1250(DEST / "staticobjects.inc")
    for line in [AI_STOCK_ANCHOR, *PLAYER0_FIXTURE_BLOCK]:
        assert line in so_txt, f"Brak wpisu w staticobjects.inc: {line}"
    assert so_txt.count("addgoods 66 20") == 2, "Oczekiwano 2x addgoods 66 20 (AI 1002 i gracz 2000)"

    # Sprawdz, ze kazdy modified .inc/.ini ma CRLF (brak golych LF)
    for rel in ["map.ini", "misc.inc", "staticobjects.inc", "mission.inc", r"text\pol\strings.ini"]:
        raw = (DEST / rel).read_bytes()
        stripped = raw.replace(b"\r\n", b"")
        assert b"\n" not in stripped and b"\r" not in stripped, f"Niespojne EOL w {rel}"

    # Sprawdz unikalnosc uniqueID 1002 i 2000 w sethouse
    ids = []
    for line in so_txt.splitlines():
        if line.strip().startswith("sethouse "):
            uid = int(line.strip().split()[-1])
            if uid != 0:
                ids.append(uid)
    assert ids.count(1002) == 1, f"ID 1002 nie jest unikalne: {ids}"
    assert ids.count(2000) == 1, f"ID 2000 nie jest unikalne: {ids}"

    print(f"VERIFY OK: {DEST}")
    print(f"  pliki: {len(required)} OK (cp1250, CRLF, bez BOM, 0xU+FFFD)")
    print(f"  umowy S2a: {TRADE_AGREEMENTS_S2A}")
    print(f"  sethouse IDs (!=0): {ids}")


def main() -> None:
    if "--verify" in sys.argv[1:]:
        verify_fixture()
    else:
        build_fixture()
        verify_fixture()


if __name__ == "__main__":
    main()
