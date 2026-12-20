#!/usr/bin/env python3
"""FIX S2-1 (20.12, czwarta proba): dobra 67..70 mialy `landscapetype 1` ("void")
-> planista uwaza KAZDY obiekt "void" na mapie za sterte dobra -> tragarze biegaja
do losowych kafli i nie moga nic podniesc (petla -> zwiecha gry).

DOWOD (disasm/pseudo + log sesji D 20.12 22:05-22:09):
  * FUN_0045FE0A / FUN_0045FFB3 (callbacks wyszukiwania zrodel w FUN_0045FC5A):
    dla obiektu krajobrazu (*pcVar2 == 1) porownuja `(byte)pcVar2[2]` (LogicType)
    z `puVar1[0x43+i]` = landscapetype kandydata (auStack_198 = tablica
    landscapetypow kandydatow, wypelniana w petli fc5a z goodtype+0x20).
  * good 67 ma landscapetype 1, a typ 1 w landscapetypes.cif to "void":
    allowedoneverything 1, maximumValency 100 -> wystepuje masowo na mapie.
    Log sesji D: [c23e] ad4=0 in=(23,24) -> ret=0, in=(26,26) -> ret=0 (tragarz
    celuje w kafel "void", c23e odrzuca -> akcja wraca do planisty).
  * akcesory ilosci dobra sa juz z patchowane (0x43194C/0x4319DF/0x431A90/
    0x431C80 -> 0x7F, patches_ext.h) - wiec granica 0x42 NIE jest problemem.

FIX (dane, bez DLL):
  * Data/logic/landscapetypes.cif: nowe typy 91..94 "cnmx_void" (67->91,
    68->92, 69->93, 70->94) - kopia semantyki typu 1 (void), ale NIGDY nie
    wystepuja na mapie (brak obiektu LogicType 91..94 w landscapes.cif) ->
    planista nie znajdzie zadnego zrodla krajobrazowego dla dobr 67..70;
    pozostana tylko budynki (magazyny tej samej nacji).
  * Data/logic/goodtypes.ini: rekordy 67..70 `landscapetype` -> 91..94.
  * CN.PLMOD/types/cnmx_goods.ini: 67..70 `landscapetype` -> 91..94.
  (landscape_good_map.ini NIE dostaje wpisow 91..94 - nie ma zadnego obiektu.)

IDEMPOTENTNY. Backupy *.bak_s21lt_<stamp>. cp1250, CRLF, bez BOM.

UZYCIE:
  python .ai/scripts/fix_s21_good67_landscapetype.py           # patch + verify
  python .ai/scripts/fix_s21_good67_landscapetype.py --verify  # tylko weryfikacja
"""

from __future__ import annotations

import datetime
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(r"G:\Games\CnMod 1.2")
CIF2TXT = ROOT / "mapper tools" / "cif2txt.exe"
TYPES_CIF = ROOT / "Data" / "logic" / "landscapetypes.cif"
LAND_CIF = ROOT / "Data" / "engine2d" / "inis" / "landscapes" / "landscapes.cif"
GOODTYPES = ROOT / "Data" / "logic" / "goodtypes.ini"
CNMX_GOODS = ROOT / "CN.PLMOD" / "types" / "cnmx_goods.ini"
LGM = ROOT / "CN.PLMOD" / "types" / "landscape_good_map.ini"
TMP = ROOT / ".ai" / "tmp" / "s21lt"

# good -> landscapetype (unikalny, "cnmx_void", bez obiektow na mapie)
GOOD_TO_LT = {67: 91, 68: 92, 69: 93, 70: 94}
LT_NAME = "cnmx_void"
HDR_RE = re.compile(r"^(<CULTURES_CIF_BEGIN><03FD>)<([0-9A-Fa-f]{8})>(.*)$")


def c2t(cif: Path, txt: Path) -> None:
    if txt.exists():
        txt.unlink()
    r = subprocess.run([str(CIF2TXT), "C", str(cif), str(txt)],
                       capture_output=True, text=True)
    if r.returncode != 0 or not txt.exists():
        raise SystemExit(f"cif2txt C({cif}) blad rc={r.returncode}: {r.stdout} {r.stderr}")


def t2c(txt: Path, cif: Path) -> None:
    if cif.exists():
        cif.unlink()
    r = subprocess.run([str(CIF2TXT), "T", str(txt), str(cif)],
                       capture_output=True, text=True)
    if r.returncode != 0 or not cif.exists():
        raise SystemExit(f"cif2txt T({txt}) blad rc={r.returncode}: {r.stdout} {r.stderr}")


def block_lt(t: int) -> list[str]:
    return [
        "%01%landscapetype",
        "%%02%%type %d" % t,
        '%%02%%name "%s"' % LT_NAME,
        "%02%allowedoneverything 1",
        "%02%maximumValency 100",
        "%02%debugcolor 117 117 117",
    ]


def has_type(text: str, t: int) -> bool:
    return bool(re.search(r"(?m)^%02%type\s+" + str(t) + r"\s*$", text))


def insert_missing_types(text: str) -> tuple[str, list[int]]:
    missing = [t for t in sorted(GOOD_TO_LT.values()) if not has_type(text, t)]
    if not missing:
        return text, []
    lines = text.split("\r\n")
    end = [i for i, ln in enumerate(lines) if ln.startswith("<CULTURES_CIF_END>")]
    if len(end) != 1:
        raise SystemExit("BLAD: znaleziono %d linii END" % len(end))
    i = end[0]
    m = HDR_RE.match(lines[0])
    if not m:
        raise SystemExit("BLAD: nierozpoznany naglowek: %r" % lines[0][:80])
    old_count = int(m.group(2), 16)
    blocks: list[str] = []
    for t in missing:
        blocks += block_lt(t)
    new_lines = lines[:i] + blocks + lines[i:]
    real = list(new_lines)
    while real and real[-1] == "":
        real.pop()
    count = len(real) - 2
    new_lines[0] = "%s<%08X>%s" % (m.group(1), count, m.group(3))
    print(f"   naglowek landscapetypes: {old_count:08X} -> {count:08X} "
          f"(+{count-old_count} linii, typy {missing})")
    return "\r\n".join(new_lines), missing


def patch_goodtypes() -> tuple[bytes, bytes, list[tuple[int, int]]]:
    raw = GOODTYPES.read_bytes()
    text = raw.decode("cp1250")
    parts = text.split("[goodtype]")
    changed = []
    out = [parts[0]]
    for blk in parts[1:]:
        m = re.search(r"(?m)^(\s*)type\s+(\d+)\s*$", blk)
        t = int(m.group(2)) if m else -1
        if t in GOOD_TO_LT:
            want = GOOD_TO_LT[t]
            cur = re.search(r"(?m)^\s*landscapetype\s+(\d+)\s*$", blk)
            if not cur or int(cur.group(1)) != want:
                new_blk, n = re.subn(r"(?m)^(\s*landscapetype\s+)\d+(\s*)$",
                                     r"\g<1>%d\g<2>" % want, blk)
                if n:
                    changed.append((t, want))
                    blk = new_blk
        out.append(blk)
    return raw, "[goodtype]".join(out).encode("cp1250"), changed


def patch_cnmx_goods() -> tuple[bytes, bytes, list[tuple[int, int]]]:
    raw = CNMX_GOODS.read_bytes()
    text = raw.decode("cp1250")
    parts = text.split("[modded_good]")
    changed = []
    out = [parts[0]]
    for blk in parts[1:]:
        m = re.search(r"(?m)^\s*good\s+(\d+)\s*$", blk)
        g = int(m.group(1)) if m else -1
        if g in GOOD_TO_LT:
            want = GOOD_TO_LT[g]
            cur = re.search(r"(?m)^\s*landscapetype\s+(\d+)\s*$", blk)
            if not cur or int(cur.group(1)) != want:
                new_blk, n = re.subn(r"(?m)^(\s*landscapetype\s+)\d+(\s*)$",
                                     r"\g<1>%d\g<2>" % want, blk)
                if n:
                    changed.append((g, want))
                    blk = new_blk
        out.append(blk)
    return raw, "[modded_good]".join(out).encode("cp1250"), changed


def stamp() -> str:
    return datetime.datetime.now().strftime("%Y%m%d_%H%M%S")


def cmd_patch() -> int:
    TMP.mkdir(parents=True, exist_ok=True)
    st = stamp()
    cur_txt = TMP / "lt_cur.txt"
    c2t(TYPES_CIF, cur_txt)
    text = cur_txt.read_bytes().decode("cp1250")
    new_text, added = insert_missing_types(text)
    if added:
        bak = TYPES_CIF.with_suffix(TYPES_CIF.suffix + f".bak_s21lt_{st}")
        shutil.copy2(TYPES_CIF, bak)
        print(f"backup: {bak.name}")
        new_txt = TMP / "lt_new.txt"
        new_cif = TMP / "lt_new.cif"
        new_txt.write_bytes(new_text.encode("cp1250"))
        t2c(new_txt, new_cif)
        shutil.copy2(new_cif, TYPES_CIF)
        print(f"zapisano {TYPES_CIF.name} (typy {added} '{LT_NAME}')")
    else:
        print("typy 91..94 juz sa w landscapetypes.cif - pomijam")

    raw, new_bytes, changed = patch_goodtypes()
    if changed:
        bak = GOODTYPES.with_suffix(GOODTYPES.suffix + f".bak_s21lt_{st}")
        shutil.copy2(GOODTYPES, bak)
        print(f"backup: {bak.name}")
        GOODTYPES.write_bytes(new_bytes)
        print(f"goodtypes.ini: landscapetype -> {changed}")
    else:
        print("goodtypes.ini: juz 91..94 - pomijam")

    raw, new_bytes, changed = patch_cnmx_goods()
    if changed:
        bak = CNMX_GOODS.with_suffix(CNMX_GOODS.suffix + f".bak_s21lt_{st}")
        shutil.copy2(CNMX_GOODS, bak)
        print(f"backup: {bak.name}")
        CNMX_GOODS.write_bytes(new_bytes)
        print(f"cnmx_goods.ini: landscapetype -> {changed}")
    else:
        print("cnmx_goods.ini: juz 91..94 - pomijam")

    return cmd_verify()


def cmd_verify() -> int:
    TMP.mkdir(parents=True, exist_ok=True)
    ok = True
    cur_txt = TMP / "lt_ver.txt"
    c2t(TYPES_CIF, cur_txt)
    lt = cur_txt.read_bytes().decode("cp1250")
    for t in sorted(GOOD_TO_LT.values()):
        if has_type(lt, t):
            print(f"  OK  typ {t} w landscapetypes.cif")
        else:
            print(f"  BLAD: brak typu {t} w landscapetypes.cif")
            ok = False
    if not has_type(lt, 1):
        print("  BLAD: brak typu 1 (void)")
        ok = False

    land_txt = TMP / "land_ver.txt"
    c2t(LAND_CIF, land_txt)
    ls = land_txt.read_bytes().decode("cp1250")
    bad = [t for t in sorted(GOOD_TO_LT.values())
           if re.search(r"(?m)^%02%LogicType\s+" + str(t) + r"\s*$", ls)]
    if bad:
        print(f"  BLAD: landscapes.cif ma obiekt LogicType {bad} (bylby zrodlem)")
        ok = False
    else:
        print("  OK  landscapes.cif: brak obiektow LogicType 91..94")

    _, _, changed = patch_goodtypes()
    if changed:
        print(f"  BLAD: goodtypes.ini nadal zle: {changed}")
        ok = False
    else:
        print("  OK  goodtypes.ini: 67->91, 68->92, 69->93, 70->94")

    _, _, changed = patch_cnmx_goods()
    if changed:
        print(f"  BLAD: cnmx_goods.ini nadal zle: {changed}")
        ok = False
    else:
        print("  OK  cnmx_goods.ini: 67->91, 68->92, 69->93, 70->94")

    lgm = LGM.read_bytes().decode("cp1250")
    hits = [t for t in sorted(GOOD_TO_LT.values())
            if re.search(r"(?m)^\s*" + str(t) + r"\s*=\s*\d+", lgm)]
    if hits:
        print(f"  BLAD: landscape_good_map.ini ma wpisy {hits}")
        ok = False
    else:
        print("  OK  landscape_good_map.ini: brak wpisow 91..94")

    print("VERIFY:", "OK" if ok else "BLEDY")
    return 0 if ok else 1


def main() -> int:
    if "--verify" in sys.argv[1:]:
        return cmd_verify()
    return cmd_patch()


if __name__ == "__main__":
    sys.exit(main())
