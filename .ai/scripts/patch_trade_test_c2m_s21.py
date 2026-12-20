#!/usr/bin/env python3
"""
S2-1: douzamienia usermaps\\trade-test.c2m (mapa uzytkownika) pod test dobr 67..70.

Zmiany (idempotentne, backup *.bak_s21_<stamp>, map.dat bajt w bajt):
  1. magazyn AI 1001 (sethouse 1 "viking stock" 2 1 46 52 1001):
     po `addgoods 66 10` -> `addgoods 67 20`
  2. magazyn gracza 1000 (sethouse 0 "viking stock" 2 1 25 46 1000):
     po `addgoods "wood" 10` (w bloku 1000) -> `addgoods 67 20`
  3. [misc_tradeagreement]: po `tradeagreement 1001 1 1 66 1`
     (wzoriec dzialajcej umowy wegowej z 19.12) -> `tradeagreement 1001 1 1 67 1`
  4. naglowek CIF: liczba wpisow +3 (0xB7 -> 0xBA)

Dlaczego surowe numery: `addgoods 67` liczbowo omija rozstrzyganie nazw
(FUN_0040B006 po goodtypes.ini - duplikaty nazw), a edytor map NIE tworzy
umow dla dobr >55 (granica 0x430CF0/0x430CFC) - wiec patch tylko skryptem.

UWAGA: .c2e (zrodlo edytora) NIE jest zmieniany - ponowny zapis mapy z
edytora nadpisze .c2m i te zmiany przepadna (WYJACEK: edytor i tak nie
udziela umow 67+).

UZYCIE:
  python .ai/scripts/patch_trade_test_c2m_s21.py           # patch + backup
  python .ai/scripts/patch_trade_test_c2m_s21.py --verify  # tylko weryfikacja
"""

from __future__ import annotations

import datetime
import shutil
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(r"G:\Games\CnMod 1.2")
C2M = ROOT / "usermaps" / "trade-test.c2m"
CIF2TXT = ROOT / "mapper tools" / "cif2txt.exe"
TMP = ROOT / ".ai" / "tmp" / "trade_test"

AI_STOCK = '%02%sethouse 1 "viking stock" 2 1 46 52 1001'
AI_COAL = "%02%addgoods 66 10"
PLAYER_STOCK = '%02%sethouse 0 "viking stock" 2 1 25 46 1000'
PLAYER_WOOD = '%02%addgoods "wood" 10'
ADD_67 = "%02%addgoods 67 20"
COAL_TRADE = "%02%tradeagreement 1001 1 1 66 1"
NEW_TRADE = "%02%tradeagreement 1001 1 1 67 1"


def parse_c2m(data: bytes):
    ver, dir_cnt, file_cnt, root_id, table_len = struct.unpack_from("<5I", data, 0)
    assert ver == 1 and dir_cnt == 2 and file_cnt == 2, f"Nieoczekiwany naglowek: {(ver, dir_cnt, file_cnt)}"
    header_end = 0x14 + table_len
    assert header_end == 0x70, f"Nieoczekiwany koniec tabeli: 0x{header_end:X}"
    cif_name = b"currentusermap\\map.cif"
    dat_name = b"currentusermap\\map.dat"
    idx_cif = data.find(cif_name, 0x14, header_end)
    idx_dat = data.find(dat_name, 0x14, header_end)
    assert idx_cif != -1 and idx_dat != -1, "Brak map.cif/map.dat w tabeli"
    cif_off, cif_sz = struct.unpack_from("<II", data, idx_cif + len(cif_name))
    dat_off, dat_sz = struct.unpack_from("<II", data, idx_dat + len(dat_name))
    assert cif_off == header_end, f"cif_off=0x{cif_off:X} != 0x{header_end:X}"
    assert dat_off == cif_off + cif_sz, "map.dat nie bezposrednio po map.cif"
    assert dat_off + dat_sz == len(data), "EOF mismatch"
    return {
        "header": bytearray(data[:header_end]),
        "cif_off_pos": idx_cif + len(cif_name),
        "cif_sz_pos": idx_cif + len(cif_name) + 4,
        "dat_off_pos": idx_dat + len(dat_name),
        "cif": data[cif_off:cif_off + cif_sz],
        "dat": data[dat_off:dat_off + dat_sz],
    }


def cif_to_txt(cif: Path, txt: Path) -> None:
    r = subprocess.run([str(CIF2TXT), "C", str(cif), str(txt)], capture_output=True, text=True)
    if r.returncode != 0 or not txt.exists():
        sys.exit(f"cif2txt C failed (rc={r.returncode}):\n{r.stdout}\n{r.stderr}")


def txt_to_cif(txt: Path, cif: Path) -> None:
    if cif.exists():
        cif.unlink()
    r = subprocess.run([str(CIF2TXT), "T", str(txt), str(cif)], capture_output=True, text=True)
    if r.returncode != 0 or not cif.exists():
        sys.exit(f"cif2txt T failed (rc={r.returncode}):\n{r.stdout}\n{r.stderr}")


def insert_after(lines, anchor, new_line, what):
    """Wstawia new_line po linii dokladnie rownej anchor (idempotentne)."""
    if new_line in lines:
        print(f"  {what}: juz jest - pomijam")
        return False
    try:
        i = lines.index(anchor)
    except ValueError:
        sys.exit(f"BLAD: nie znaleziono kotwicy {anchor!r} ({what})")
    lines.insert(i + 1, new_line)
    print(f"  {what}: wstawiono po L{i + 1}")
    return True


def patch() -> None:
    TMP.mkdir(parents=True, exist_ok=True)
    raw = C2M.read_bytes()
    arc = parse_c2m(raw)

    cur_cif = TMP / "cur.cif"
    cur_txt = TMP / "cur.txt"
    new_txt = TMP / "new_s21.txt"
    new_cif = TMP / "new_s21.cif"
    rt_txt = TMP / "rt_s21.txt"

    cur_cif.write_bytes(arc["cif"])
    cif_to_txt(cur_cif, cur_txt)
    text = cur_txt.read_bytes().decode("cp1250").replace("\r\n", "\n").replace("\r", "\n")
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()

    changed = False
    # 1. magazyn AI 1001: addgoods 67 po addgoods 66
    if ADD_67 in lines:
        print("  addgoods 67: juz jest - pomijam")
    else:
        # kotwica: addgoods 66 10 (tylko magazyn AI ma ta linie)
        changed |= insert_after(lines, AI_COAL, ADD_67, "addgoods 67 (AI 1001)")
    # 2. magazyn gracza 1000: addgoods 67 po wood (blok 1000 = przed AI)
    if lines.count(ADD_67) < 2:
        # pierwsza linia `addgoods "wood" 10` nalezzy do magazynu gracza (1000)
        wood_idx = [i for i, ln in enumerate(lines) if ln == PLAYER_WOOD]
        if not wood_idx:
            sys.exit('BLAD: brak `%02%addgoods "wood" 10` (magazyn gracza)')
        if ADD_67 in lines[wood_idx[0]:wood_idx[0] + 8]:
            print("  addgoods 67 (gracz 1000): juz jest - pomijam")
        else:
            lines.insert(wood_idx[0] + 1, ADD_67)
            print(f"  addgoods 67 (gracz 1000): wstawiono po L{wood_idx[0] + 1}")
            changed = True
    # 3. umowa 67 po umowie 66
    changed |= insert_after(lines, COAL_TRADE, NEW_TRADE, "tradeagreement 67")

    if not changed:
        print("Nic do zrobienia (mapa juz po paczce S2-1).")
    else:
        stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        bak = C2M.with_name(f"trade-test.c2m.bak_s21_{stamp}")
        shutil.copy2(C2M, bak)
        print(f"backup: {bak.name}")
        # 4. naglowek CIF: liczba wpisow %01%+%02%
        actual = sum(1 for l in lines if l.startswith("%01%") or l.startswith("%02%"))
        h = lines[0]
        j = h.find("<03FD><")
        if j == -1:
            sys.exit(f"Nieoczekiwany naglowek CIF: {h}")
        j += len("<03FD><")
        hdr_cnt = int(h[j:j + 8], 16)
        # konwencja: naglowek = liczba linii %01%+%02% (zweryfikowana patchu 66: 0xB7=183,
        # mapa wczytana w grze 19.12)
        new_cnt = actual
        lines[0] = h[:j] + f"{new_cnt:08X}" + h[j + 8:]
        print(f"  naglowek CIF: 0x{hdr_cnt:X} -> 0x{new_cnt:X} (wpisy=%d)" % actual)

        new_txt.write_bytes(("\r\n".join(lines) + "\r\n").encode("cp1250"))
        txt_to_cif(new_txt, new_cif)
        new_cif_bytes = new_cif.read_bytes()

        cif_to_txt(new_cif, rt_txt)
        rt = rt_txt.read_text(encoding="cp1250")
        assert ADD_67 in rt and rt.count(ADD_67) == 2, "round-trip: addgoods 67 != 2x"
        assert NEW_TRADE in rt, "round-trip: zgubiona umowa 67"
        assert COAL_TRADE in rt, "round-trip: zgubiona umowa 66"

        hdr = arc["header"]
        struct.pack_into("<I", hdr, arc["cif_off_pos"], len(hdr))
        struct.pack_into("<I", hdr, arc["cif_sz_pos"], len(new_cif_bytes))
        struct.pack_into("<I", hdr, arc["dat_off_pos"], len(hdr) + len(new_cif_bytes))
        out = bytes(hdr) + new_cif_bytes + arc["dat"]
        C2M.write_bytes(out)
        print(f"zapisano {C2M} ({len(raw)} -> {len(out)} B; map.cif {len(arc['cif'])} -> {len(new_cif_bytes)} B)")


def verify() -> int:
    TMP.mkdir(parents=True, exist_ok=True)
    raw = C2M.read_bytes()
    arc = parse_c2m(raw)
    cif = TMP / "verify_s21.cif"
    txt = TMP / "verify_s21.txt"
    cif.write_bytes(arc["cif"])
    cif_to_txt(cif, txt)
    t = txt.read_text(encoding="cp1250")
    ok = True
    checks = {
        "addgoods 67 x2": t.count("%02%addgoods 67 20") == 2,
        "umowa 67": NEW_TRADE in t,
        "umowa 66 (regresja)": COAL_TRADE in t,
        "brak starej gliny": "%02%tradeagreement 1001 1 1 2 1" not in t,
    }
    baks = sorted(C2M.parent.glob("trade-test.c2m.bak_s21_*"))
    if baks:
        old = parse_c2m(baks[-1].read_bytes())
        checks["map.dat identyczny z backupem"] = arc["dat"] == old["dat"]
    for k, v in checks.items():
        print(("  OK  " if v else "  BLAD ") + k)
        ok &= v
    print("VERIFY:", "OK" if ok else "BLEDY")
    return 0 if ok else 1


if __name__ == "__main__":
    if "--verify" in sys.argv[1:]:
        sys.exit(verify())
    patch()
    sys.exit(verify())
