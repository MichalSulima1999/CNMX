#!/usr/bin/env python3
"""Zrzut map.cif z usermaps/trade-test.c2m do tekstu (diagnostyka S2-1).

Pokazuje linie sethouse / addgoods / tradeagreement, zeby ustalic, ktore
budynki gracza maja zapas dobra 67 (kandydaci na zrodlo planisty).
"""

from __future__ import annotations

import pathlib
import struct
import subprocess
import sys

ROOT = pathlib.Path(r"G:\Games\CnMod 1.2")
C2M = ROOT / "usermaps" / "trade-test.c2m"
CIF2TXT = ROOT / "mapper tools" / "cif2txt.exe"
TMP = ROOT / ".ai" / "tmp" / "trade_test"


def main() -> int:
    TMP.mkdir(parents=True, exist_ok=True)
    data = C2M.read_bytes()
    ver, dir_cnt, file_cnt, root_id, table_len = struct.unpack_from("<5I", data, 0)
    he = 0x14 + table_len
    print(f"naglowek: ver={ver} dirs={dir_cnt} files={file_cnt} table_len=0x{table_len:X}")
    name = b"currentusermap\\map.cif"
    i = data.find(name, 0x14, he)
    if i == -1:
        print("BLAD: brak map.cif w tabeli")
        return 1
    off, sz = struct.unpack_from("<II", data, i + len(name))
    cif = TMP / "map_dump.cif"
    cif.write_bytes(data[off:off + sz])
    txt = TMP / "map_dump.txt"
    if txt.exists():
        txt.unlink()
    r = subprocess.run([str(CIF2TXT), "C", str(cif), str(txt)],
                       capture_output=True, text=True)
    if r.returncode != 0 or not txt.exists():
        print("cif2txt C failed:", r.returncode, r.stdout, r.stderr)
        return 1
    t = txt.read_text(encoding="cp1250", errors="replace")
    print(f"map.cif: {sz} B -> {len(t.splitlines())} linii tekstu")
    print("=== sethouse / addgoods / tradeagreement / setciv ===")
    for l in t.splitlines():
        s = l.strip()
        if any(k in s for k in ("sethouse", "addgoods", "tradeagreement", "setciv",
                                "settribe", "setowner", "startplayer")):
            print("  " + s)
    print(f"zrzut: {txt}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
