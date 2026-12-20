#!/usr/bin/env python3
"""
FIX S2-1 (20.12, trzecia proba): przeplenic dobro 67 w magazynach trade-test
(`addgoods 67 20` -> `addgoods 67 200`), zeby zabic fantomowe zadania tragarzy.

ROOT CAUSE (dowody: sesje A/B/C 20.12 + decomp):
  * planista magazynu FUN_0045F87E (galaz 0x45FC5A dla [bld+0x2C] != 3) skanuje
    liste zapasow instancji budynku (bld+0x38: count + wpisy {good, max, stock,
    frac, ?} stride 0x14) i tworzy kandydatow zadania gdy `stock+frac < max`
    (niedobor); fallback BEZ zrodla: `*(this+0xAD0) = kandydat[0]` - wiec zadanie
    powstaje nawet gdy producenta dobra 67 nie ma;
  * lista zawiera tylko dobra z realnym zapasem (sesja A: 68..70 mialy sloty
    logicstock, zapas 0 -> NIGDY nie wybrane; 67 mial zapas 20 -> wybrane 565x);
  * wiec fantazmem NIE sa sloty logicstock (hotfix 1) ani pola produkcji rekordu
    goodtypes (hotfix 2 - rekord 67 zminimalizowany, a planner dalej wybral 67
    322x w sesji C) - TYLKO nedobor zapasu 67 (20 < max 45/70/120) w magazynach
    gracza i AI (fc5a: b34=0/2 htype=9 -> good=67 x322/379, slot66=0 = zerowy
    realny transport, 23k lini skanow na cycle = zamulony CPU = "crash"/zawiesza);
  * addgoods (FUN_00431B53) pisze zapas bez gornego limitu per-dobro (cap 1000),
    a FUN_00460168 (drugi czytelnik listy) nie clampuje - wiec zapas 200 > max
    = trwale "pelny magazyn", brak niedoboru, brak zadań, handel nadal dziala
    (odjecie 5 szt. -> 195 > max; dopiecie -> wiecej).

Fix: zamiana `addgoods 67 20` na `addgoods 67 200` (2 wystapienia: magazyn gracza
1000 + magazyn AI 1001). Idempotentne, backup *.bak_s21of_<stamp>, map.dat bajt
w bajt, round-trip cif2txt. Naglowek CIF bez zmian (zamiana linii, nie wstawianie).

UWAGA: pasek UI magazynu dla 67 bedzie pokazywac 200/max - kosmetyka mapy
testowej (vanilla nie przekracza max bo dostawy sa limitowane, ale addgoods z
mapy nie).

UZYCIE:
  python .ai/scripts/fix_s21_overfill67.py           # patch + backup
  python .ai/scripts/fix_s21_overfill67.py --verify  # tylko weryfikacja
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

OLD = "%02%addgoods 67 20"
NEW = "%02%addgoods 67 200"
EXPECT = 2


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
    assert cif_off == header_end and dat_off == cif_off + cif_sz, "Offsety niespojne"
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


def patch() -> None:
    TMP.mkdir(parents=True, exist_ok=True)
    raw = C2M.read_bytes()
    arc = parse_c2m(raw)

    cur_cif = TMP / "of_cur.cif"
    cur_txt = TMP / "of_cur.txt"
    new_txt = TMP / "of_new.txt"
    new_cif = TMP / "of_new.cif"
    rt_txt = TMP / "of_rt.txt"

    cur_cif.write_bytes(arc["cif"])
    cif_to_txt(cur_cif, cur_txt)
    text = cur_txt.read_bytes().decode("cp1250").replace("\r\n", "\n").replace("\r", "\n")
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()

    n_old = lines.count(OLD)
    n_new = lines.count(NEW)
    if n_new == EXPECT and n_old == 0:
        print(f"Juz przepalone ({NEW} x{n_new}) - nic do zrobienia (idempotentne).")
        return
    if n_old != EXPECT:
        sys.exit(f"BLAD: oczekiwano {EXPECT} x {OLD!r}, znaleziono {n_old} (+{n_new} x {NEW!r})")

    lines = [NEW if l == OLD else l for l in lines]

    # naglowek CIF: liczba wpisow bez zmian (zamiana linii)
    actual = sum(1 for l in lines if l.startswith("%01%") or l.startswith("%02%"))
    h = lines[0]
    j = h.find("<03FD><")
    if j == -1:
        sys.exit(f"Nieoczekiwany naglowek CIF: {h}")
    j += len("<03FD><")
    hdr_cnt = int(h[j:j + 8], 16)
    if hdr_cnt != actual:
        print(f"  UWAGA: naglowek 0x{hdr_cnt:X} != wpisy {actual} - ustawiam na actual")
        lines[0] = h[:j] + f"{actual:08X}" + h[j + 8:]

    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    bak = C2M.with_name(f"trade-test.c2m.bak_s21of_{stamp}")
    shutil.copy2(C2M, bak)
    print(f"backup: {bak.name}")

    new_txt.write_bytes(("\r\n".join(lines) + "\r\n").encode("cp1250"))
    txt_to_cif(new_txt, new_cif)
    new_cif_bytes = new_cif.read_bytes()

    cif_to_txt(new_cif, rt_txt)
    rt = rt_txt.read_text(encoding="cp1250")
    # UWAGA: OLD jest podci giem NEW ("...67 20" w "...67 200") - porownanie LINIAMI
    rt_lines = [l.strip() for l in rt.splitlines()]
    assert rt_lines.count(NEW.strip()) == EXPECT, "round-trip: addgoods 67 200 != 2x"
    assert rt_lines.count(OLD.strip()) == 0, "round-trip: zostalo stare addgoods 67 20"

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
    cif = TMP / "of_verify.cif"
    txt = TMP / "of_verify.txt"
    cif.write_bytes(arc["cif"])
    cif_to_txt(cif, txt)
    t = txt.read_text(encoding="cp1250")
    t_lines = [l.strip() for l in t.splitlines()]
    checks = {
        f"addgoods 67 200 x{EXPECT}": t_lines.count(NEW.strip()) == EXPECT,
        "brak starego addgoods 67 20": t_lines.count(OLD.strip()) == 0,
        "umowa 67": "%02%tradeagreement 1001 1 1 67 1" in t,
        "umowa 66 (regresja)": "%02%tradeagreement 1001 1 1 66 1" in t,
    }
    baks = sorted(C2M.parent.glob("trade-test.c2m.bak_s21of_*"))
    if baks:
        old = parse_c2m(baks[-1].read_bytes())
        checks["map.dat identyczny z backupem"] = arc["dat"] == old["dat"]
    for k, v in checks.items():
        print(("  OK  " if v else "  BLAD ") + k)
    ok = all(checks.values())
    print("VERIFY:", "OK" if ok else "BLEDY")
    return 0 if ok else 1


if __name__ == "__main__":
    if "--verify" in sys.argv[1:]:
        sys.exit(verify())
    patch()
    sys.exit(verify())
