#!/usr/bin/env python3
"""
Modyfikuje usermaps\\trade-test.c2m:
  - zmienia umowe handlowa w currentusermap\\map.cif:
      %02%tradeagreement 1001 1 1 2 1   (1 Woda -> 1 Glina)
    na:
      %02%tradeagreement 1001 1 1 66 1  (1 Woda -> 1 Wegiel)
  - dopisuje %02%addgoods 66 10 do magazynu AI 1001, zeby mial wegiel na wymiane.
  - zachowuje map.dat bajt w bajt; tworzy backup trade-test.c2m.bak_s2a_<stamp>.
  - aktualizuje w naglowku .c2m rozmiar map.cif (+0x6C) i offset map.dat (+0x46).
  - sprawdza round-trip przez ponowne rozpakowanie i zdekodowanie map.cif.

Uzycie:
  python .ai/scripts/patch_trade_test_c2m.py
  python .ai/scripts/patch_trade_test_c2m.py --verify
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

OLD_TRADE = "%02%tradeagreement 1001 1 1 2 1"
NEW_TRADE = "%02%tradeagreement 1001 1 1 66 1"
AI_STOCK_LINE = '%02%sethouse 1 "viking stock" 2 1 46 52 1001'
AI_STOCK_END = '%02%addgoods "wood" 10'
ADD_COAL = "%02%addgoods 66 10"


def parse_c2m(data: bytes):
    ver, dir_cnt, file_cnt, root_id, table_len = struct.unpack_from("<5I", data, 0)
    assert ver == 1 and dir_cnt == 2 and file_cnt == 2, f"Nieoczekiwany naglowek: {(ver, dir_cnt, file_cnt)}"
    header_end = 0x14 + table_len
    assert header_end == 0x70, f"Nieoczekiwany koniec tabeli: 0x{header_end:X}"

    # Verify literal entry positions for trade-test.c2m
    dat_name = b"currentusermap\\map.dat"
    cif_name = b"currentusermap\\map.cif"
    idx_dat = data.find(dat_name, 0x14, header_end)
    idx_cif = data.find(cif_name, 0x14, header_end)
    assert idx_dat != -1 and idx_cif != -1, "Nie znaleziono map.dat/map.cif w tabeli"

    dat_off_pos = idx_dat + len(dat_name)
    dat_sz_pos = dat_off_pos + 4
    cif_off_pos = idx_cif + len(cif_name)
    cif_sz_pos = cif_off_pos + 4

    dat_off, dat_sz = struct.unpack_from("<II", data, dat_off_pos)
    cif_off, cif_sz = struct.unpack_from("<II", data, cif_off_pos)
    assert cif_off == header_end, f"cif_off=0x{cif_off:X} != header_end=0x{header_end:X}"
    assert dat_off == cif_off + cif_sz, f"dat_off=0x{dat_off:X} != cif_end=0x{cif_off+cif_sz:X}"
    assert dat_off + dat_sz == len(data), f"EOF mismatch: {dat_off+dat_sz} != {len(data)}"

    return {
        "header": bytearray(data[:header_end]),
        "dat_off_pos": dat_off_pos,
        "dat_sz_pos": dat_sz_pos,
        "cif_off_pos": cif_off_pos,
        "cif_sz_pos": cif_sz_pos,
        "cif": data[cif_off : cif_off + cif_sz],
        "dat": data[dat_off : dat_off + dat_sz],
    }


def cif_to_txt(cif: Path, txt: Path) -> None:
    r = subprocess.run([str(CIF2TXT), "C", str(cif), str(txt)], capture_output=True, text=True)
    if r.returncode != 0 or not txt.exists():
        sys.exit(f"cif2txt C failed (rc={r.returncode}):\n{r.stdout}\n{r.stderr}")


def txt_to_cif(txt: Path, cif: Path) -> None:
    if cif.exists():
        cif.unlink()
    # Sprawdz tryb kodowania TXT -> CIF (w cif2txt v1.2: "T" lub automatycznie po rozszerzeniu/pierwszym arg)
    r = subprocess.run([str(CIF2TXT), "T", str(txt), str(cif)], capture_output=True, text=True)
    if r.returncode != 0 or not cif.exists():
        sys.exit(f"cif2txt T failed (rc={r.returncode}):\n{r.stdout}\n{r.stderr}")


def update_header_count(lines: list[str], delta: int) -> list[str]:
    # <CULTURES_CIF_BEGIN><03FD><000000B6> Don't modify this line!
    h = lines[0]
    tag = "<03FD><"
    i = h.find(tag)
    if i == -1:
        sys.exit(f"Nieoczekiwany naglowek CIF: {h}")
    j = i + len(tag)
    old_cnt = int(h[j : j + 8], 16)
    new_cnt = old_cnt + delta
    lines[0] = h[:j] + f"{new_cnt:08X}" + h[j + 8 :]
    print(f"CIF count: 0x{old_cnt:X} -> 0x{new_cnt:X} (delta={delta:+d})")
    return lines


def patch_c2m() -> None:
    TMP.mkdir(parents=True, exist_ok=True)
    raw = C2M.read_bytes()
    arc = parse_c2m(raw)

    # Backup
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    bak = C2M.with_name(f"trade-test.c2m.bak_s2a_{stamp}")
    shutil.copy2(C2M, bak)
    print(f"Backup: {bak}")

    orig_cif = TMP / "orig.cif"
    orig_txt = TMP / "orig.txt"
    new_txt = TMP / "new.txt"
    new_cif = TMP / "new.cif"
    rt_txt = TMP / "rt.txt"

    orig_cif.write_bytes(arc["cif"])
    cif_to_txt(orig_cif, orig_txt)

    # Round-trip test of untouched orig.cif? Let's just check txt_to_cif syntax works.
    text = orig_txt.read_bytes().decode("cp1250").replace("\r\n", "\n").replace("\r", "\n")
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()

    # Replace tradeagreement
    trade_hits = [i for i, l in enumerate(lines) if l == OLD_TRADE]
    if len(trade_hits) != 1:
        sys.exit(f"Oczekiwano dokladnie 1 wystapienia {OLD_TRADE!r}, znaleziono: {len(trade_hits)}")
    lines[trade_hits[0]] = NEW_TRADE

    # Add coal (66) to AI stock 1001 if not already present
    idx_ai = next((i for i, l in enumerate(lines) if l == AI_STOCK_LINE), None)
    if idx_ai is None:
        sys.exit(f"Nie znaleziono magazynu AI 1001: {AI_STOCK_LINE!r}")
    idx_end = None
    already_has_coal = False
    for j in range(idx_ai + 1, min(idx_ai + 15, len(lines))):
        if lines[j] == ADD_COAL:
            already_has_coal = True
            break
        if lines[j] == AI_STOCK_END:
            idx_end = j
        if lines[j].startswith("%02%sethouse ") or lines[j].startswith("%02%sethuman "):
            break

    added = 0
    if not already_has_coal:
        if idx_end is None:
            sys.exit(f"Nie znaleziono {AI_STOCK_END!r} po magazynie 1001")
        lines.insert(idx_end + 1, ADD_COAL)
        added = 1
        # Update CIF entry count
        lines = update_header_count(lines, added)

    # Verify entry count matches actual %01%/%02% lines
    actual_entries = sum(1 for l in lines if l.startswith("%01%") or l.startswith("%02%"))
    h = lines[0]
    j = h.find("<03FD><") + len("<03FD><")
    hdr_cnt = int(h[j : j + 8], 16)
    print(f"CIF entries: header=0x{hdr_cnt:X} ({hdr_cnt}), actual={actual_entries}")
    if hdr_cnt != actual_entries:
        sys.exit(f"Niezgodnosc liczby wpisow CIF: header={hdr_cnt} != actual={actual_entries}")

    new_txt.write_bytes(("\r\n".join(lines) + "\r\n").encode("cp1250"))
    txt_to_cif(new_txt, new_cif)
    new_cif_bytes = new_cif.read_bytes()

    # Round-trip verify new_cif
    cif_to_txt(new_cif, rt_txt)
    rt_text = rt_txt.read_text(encoding="cp1250")
    assert NEW_TRADE in rt_text, "Round-trip zgubil nowa umowe!"
    assert OLD_TRADE not in rt_text, "Round-trip nadal ma stara umowe!"
    assert ADD_COAL in rt_text, "Round-trip zgubil addgoods 66!"

    # Rebuild .c2m
    hdr = arc["header"]
    new_cif_off = len(hdr)
    new_cif_sz = len(new_cif_bytes)
    new_dat_off = new_cif_off + new_cif_sz
    struct.pack_into("<I", hdr, arc["cif_off_pos"], new_cif_off)
    struct.pack_into("<I", hdr, arc["cif_sz_pos"], new_cif_sz)
    struct.pack_into("<I", hdr, arc["dat_off_pos"], new_dat_off)

    out_bytes = bytes(hdr) + new_cif_bytes + arc["dat"]
    C2M.write_bytes(out_bytes)
    print(f"OK: zapisano {C2M} ({len(raw)} -> {len(out_bytes)} B, map.cif {len(arc['cif'])} -> {new_cif_sz} B)")


def verify_c2m() -> None:
    TMP.mkdir(parents=True, exist_ok=True)
    raw = C2M.read_bytes()
    arc = parse_c2m(raw)
    v_cif = TMP / "verify.cif"
    v_txt = TMP / "verify.txt"
    v_cif.write_bytes(arc["cif"])
    cif_to_txt(v_cif, v_txt)
    txt = v_txt.read_text(encoding="cp1250")
    assert NEW_TRADE in txt, f"Brak {NEW_TRADE!r}"
    assert OLD_TRADE not in txt, f"Nadal jest {OLD_TRADE!r}"
    assert ADD_COAL in txt, f"Brak {ADD_COAL!r}"

    # Verify map.dat matches latest backup if present
    baks = sorted(C2M.parent.glob("trade-test.c2m.bak_s2a_*"))
    if baks:
        old_arc = parse_c2m(baks[-1].read_bytes())
        assert arc["dat"] == old_arc["dat"], "map.dat zmienil sie wzgledem backupu!"
        print(f"  map.dat: IDENTYCZNY jak w {baks[-1].name} ({len(arc['dat'])} B)")

    print("VERIFY OK:")
    for line in txt.splitlines():
        if "tradeagreement" in line or "addgoods 66" in line or "sethouse 1 " in line:
            print(" ", line)


def main() -> None:
    if "--verify" in sys.argv[1:]:
        verify_c2m()
    else:
        patch_c2m()
        verify_c2m()


if __name__ == "__main__":
    main()
