#!/usr/bin/env python3
"""
Generuje mape-fixture CN.PLMAPS\\S2_TEST67 do testu S2-1 (dobra testowe 67..70).

Donor: CN.PLMAPS\\Dreamway (588 KB, USER_SINGLE_PLAYER_FREE, text/pol,
AI gracz 3 neutralny dla gracza 0, magazyn AI "viking stock" ID 1002 na
(120,192) z istniejacymi umowami kontrolnymi).

Zmiany wzgledem donora:
  - map.ini: unikalny mapguid (koniec 83 50 49 1 = "S2A\x01" wariacja)
  - text/pol/strings.ini: nazwa "S2 Test 67-70" (ASCII, CRLF)
  - misc.inc: umowy na magazynie AI 1002 z SUROWYMI numerami dobr testowych:
      tradeagreement 1002 67 1 4 2   (AI: 1x Dobro 67 <-> 2x pszenica)
      tradeagreement 1002 4 2 67 1   (AI: 2x pszenica <-> 1x Dobro 67)
    + zachowane waniliowe umowy kontrolne (stone/mud, ornament/tile, pillar/brick)
  - staticobjects.inc:
      * magazyn AI 1002: dopisane addgoods 67/68/4 po 20 (surowe numery -
        nazwy "coal"/"iron ore" sa zdublowane w goodtypes.ini)
      * magazyn gracza: sethouse 0 "viking stock" 1 1 99 114 2000 + addgoods 67/68/4
      * wozek + handlarz gracza: setvehicle handcart (102,117), sethuman trader
        (101,117), attachtovehicle 102 117
  - mission.inc: ExploreArea 0 120 192 25 (odslania magazyn AI 1002)

Dane zaleznoscowe (dodane w add_s21_testdata.py, TYMCZASOWE - S2-4):
  logicgood 67..70 w vehicletypes.ini (sloty 60..63), logicstock 67..70 w
  magazynach/HQ, rekordy goodtypes 68..70, nazwy goods.ini "Dobra 68..70"
  (67 = "Dobra 67" od 15.12), rejestr cnmx_goods.ini.

UZYCIE:
  python .ai/scripts/make_s2_test_map.py           # utworz / nadpisz
  python .ai/scripts/make_s2_test_map.py --verify  # zweryfikuj
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

ROOT = Path(r"G:\Games\CnMod 1.2")
DONOR = ROOT / "CN.PLMAPS" / "Dreamway"
DEST = ROOT / "CN.PLMAPS" / "S2_TEST67"

OLD_GUID = "mapguid 11 210 51 203 196 206 169 74 165 39 194 172 157 150 180 29"
NEW_GUID = "mapguid 11 210 51 203 196 206 169 74 165 39 194 172 83 50 49 1"  # unikalny ogon

AI_STOCK_ANCHOR = 'sethouse 3 "viking stock" 1 1 120 192 1002'
AI_STOCK_END = 'addgoods "wood" 10'

# FIX STORM (20.12): zapas 67 = 200 wiecej niz max logicstock (45/70/120) -
# bez tego planista magazynu FUN_0045F87E widzi niedobor (stock < max na
# liscie zapasow bld+0x38) i tworzy zadania "dostarcz 67" bez zrodla
# (petla planistow = zamulona gra). 68 wiecej nie dodajemy - magazyny nie
# maja logicstock 68..70 (hotfix 1 z 20.12).
ADD_GOODS_BLOCK = [
    "addgoods 67 200",
    "addgoods 4 20",
]

PLAYER0_FIXTURE_BLOCK = [
    'sethouse 0 "viking stock" 1 1 99 114 2000',
    *ADD_GOODS_BLOCK,
    'setvehicle 0 "viking" "handcart" 102 117 0',
    'sethuman 0 "viking" "trader" 101 117 0 0',
    "attachtovehicle 102 117",
]

TRADE_AGREEMENTS_S2 = [
    "tradeagreement 1002 67 1 4 2",
    "tradeagreement 1002 4 2 67 1",
]

EXPLORE_BLOCK = (
    "\r\n[MissionData]\r\n"
    'debuginfo "S2 test: reveal AI stock 1002"\r\n'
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

    # 1. map.ini - unikalny mapguid
    map_ini = DEST / "map.ini"
    txt = read_cp1250(map_ini)
    if OLD_GUID not in txt:
        sys.exit(f"Nie znaleziono oczekiwanego mapguid w {map_ini}")
    write_cp1250_crlf(map_ini, txt.replace(OLD_GUID, NEW_GUID, 1))

    # 2. text/pol/strings.ini - nazwa i opis (ASCII)
    strings_ini = DEST / "text" / "pol" / "strings.ini"
    strings_text = (
        "[text]\n"
        'stringn 0 "S2 Test 67-70"\n'
        'stringn 1 "Mapa testowa S2-1: handel dobrami testowymi 67-70 z AI gracz 3 (magazyn 1002)."\n'
        'stringn 3 "Zaplac na przyjazny"\n'
        'stringn 4 "Zaplac na neutralny"\n'
        'stringn 50 "Gracz 0 (Viking)"\n'
        'stringn 51 "Le Grand"\n'
        'stringn 52 "Huzursuz kaba"\n'
        'stringn 53 "AI Test (Viking)"\n'
    )
    write_cp1250_crlf(strings_ini, strings_text)

    # 3. misc.inc - umowy 67 <-> 4 na magazynie AI 1002 (na gorze listy)
    misc_inc = DEST / "misc.inc"
    txt = read_cp1250(misc_inc)
    marker = "[misc_tradeagreement]\n"
    if marker not in txt:
        sys.exit(f"Brak sekcji [misc_tradeagreement] w {misc_inc}")
    insert = marker + "\n".join(TRADE_AGREEMENTS_S2) + "\n"
    write_cp1250_crlf(misc_inc, txt.replace(marker, insert, 1))

    # 4. staticobjects.inc - addgoods 67/68/4 do AI 1002 + magazyn 2000 + handcart + trader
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

    # 5. mission.inc - odsloniecie okolic magazynu AI 1002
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
    for line in TRADE_AGREEMENTS_S2:
        assert line in misc_txt, f"Brak umowy w misc.inc: {line}"

    so_txt = read_cp1250(DEST / "staticobjects.inc")
    for line in [AI_STOCK_ANCHOR, *PLAYER0_FIXTURE_BLOCK]:
        assert line in so_txt, f"Brak wpisu w staticobjects.inc: {line}"
    assert so_txt.count("addgoods 67 20") == 2, "Oczekiwano 2x addgoods 67 20 (AI 1002 i gracz 2000)"

    for rel in ["map.ini", "misc.inc", "staticobjects.inc", "mission.inc", r"text\pol\strings.ini"]:
        raw = (DEST / rel).read_bytes()
        stripped = raw.replace(b"\r\n", b"")
        assert b"\n" not in stripped and b"\r" not in stripped, f"Niespojne EOL w {rel}"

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
    print(f"  umowy S2: {TRADE_AGREEMENTS_S2}")
    print(f"  sethouse IDs (!=0): {ids}")


def main() -> None:
    if "--verify" in sys.argv[1:]:
        verify_fixture()
    else:
        build_fixture()
        verify_fixture()


if __name__ == "__main__":
    main()
