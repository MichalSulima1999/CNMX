"""add_coal_pile.py — dodaje stertę węgla do palety edytora (okno "Lsc").

Kontekst (27.12.2026): okno "Wstawianie elementów otoczenia" (DLG 135, toolbar
0x8022) wypełnia się z `random_groups_landscapes_edit_external.cif` (sekcje
`rndGfxLandscapeCategoryNames` + `rndGfxLandscapes`). Obiekt "coal pile 01"
(LogicType 88) istnieje w `landscapes.cif` (EditGroups "goods all"/"good piles all"),
ale nie był wpisany do palety -> węgiel niewidoczny w oknie "Lsc".

Skrypt dokłada wpis palety wzorem innych stert towarów (Mead/Food/Shoes:
CategoryMain 2 = Goods, CategorySub 4, GroupName + 5 GroupItem "coal pile 01" 1..5 1),
przebudowuje .cif przez `mapper tools/cif2txt.exe` (T) i weryfikuje wynik.

Format .cif: nagłówek `<CULTURES_CIF_BEGIN><03FD><%08X>` gdzie licznik = liczba linii
body (bez nagłówka i linii `<CULTURES_CIF_END>`). CRLF, cp1250. Wzorzec:
gen_s4a_landscape_data.py::insert_blocks.

Użycie:
  python .ai\\scripts\\add_coal_pile.py           # dry-run (build + weryfikacja w tmp)
  python .ai\\scripts\\add_coal_pile.py --write    # + backup obu kopii i podmiana
"""
import argparse
import datetime
import re
import shutil
import subprocess
import sys
from pathlib import Path

GAME = Path(__file__).resolve().parents[2]
CIF2TXT = GAME / "mapper tools" / "cif2txt.exe"
TMP = GAME / ".ai" / "tmp"

# Dwie identyczne kopie pliku palety (MD5 zalezny od editora; aktualizujemy obie).
COPIES = [
    GAME / "Data/Edit/randomgroups/random_groups_landscapes_edit_external.cif",
    GAME / "Data/randomgroups/random_groups_landscapes_edit_external.cif",
]

COAL_BLOCK = [
    "%01%rndGfxLandscapes",
    "%02%CategoryMain 2",
    "%02%CategorySub 4",
    '%02%GroupName "Coal"',
    '%02%GroupItem "coal pile 01" 1 1',
    '%02%GroupItem "coal pile 01" 2 1',
    '%02%GroupItem "coal pile 01" 3 1',
    '%02%GroupItem "coal pile 01" 4 1',
    '%02%GroupItem "coal pile 01" 5 1',
]
HDR_RE = re.compile(r"^(<CULTURES_CIF_BEGIN><03FD>)<([0-9A-Fa-f]{8})>(.*)$")


def cif2txt(mode, src, dst):
    r = subprocess.run([str(CIF2TXT), mode, str(src), str(dst)],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit("cif2txt %s blad: %s%s" % (mode, r.stdout, r.stderr))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true",
                    help="zapisz (backup + podmiana obu kopii); domyslnie dry-run")
    args = ap.parse_args()
    TMP.mkdir(parents=True, exist_ok=True)

    for c in COPIES:
        if not c.is_file():
            raise SystemExit("BLAD: brak pliku %s" % c)

    # 1. dekoduj swiezo z pliku zrodlowego
    src_txt = TMP / "coal_src.txt"
    cif2txt("C", COPIES[0], src_txt)
    text = src_txt.read_bytes().decode("cp1250")
    if "\r\n" not in text:
        raise SystemExit("BLAD: plik nie ma CRLF")
    lines = text.split("\r\n")

    # 2. idempotentnosc
    if any("coal pile 01" in ln for ln in lines):
        print("coal pile 01 juz w palecie - nic do dodania.")
        return 0
    end_idx = [i for i, ln in enumerate(lines) if ln.startswith("<CULTURES_CIF_END>")]
    if len(end_idx) != 1:
        raise SystemExit("BLAD: znaleziono %d linii END" % len(end_idx))
    i = end_idx[0]
    new_lines = lines[:i] + COAL_BLOCK + lines[i:]

    # 3. naglowek: licznik = liczba linii body (bez naglowka i END)
    m = HDR_RE.match(new_lines[0])
    if not m:
        raise SystemExit("BLAD: nierozpoznany naglowek: %r" % new_lines[0][:80])
    old_count = int(m.group(2), 16)
    real = list(new_lines)
    while real and real[-1] == "":
        real.pop()
    count = len(real) - 2
    new_lines[0] = "%s<%08X>%s" % (m.group(1), count, m.group(3))
    print("naglowek: %08X -> %08X (+%d linii body)" % (old_count, count, count - old_count))

    out_txt = TMP / "coal_new.txt"
    out_txt.write_bytes("\r\n".join(new_lines).encode("cp1250"))

    # 4. koduj tekst -> .cif
    new_cif = TMP / "coal_new.cif"
    cif2txt("T", out_txt, new_cif)
    print("zakodowano: %s (%d B; bylo %d B)"
          % (new_cif.name, new_cif.stat().st_size, COPIES[0].stat().st_size))

    # 5. weryfikacja: dekoduj nowy .cif, sprawdz spelnicie wpisu + brak uszkodzen
    ver_txt = TMP / "coal_verify.txt"
    cif2txt("C", new_cif, ver_txt)
    vt = ver_txt.read_bytes().decode("cp1250")
    vlines = vt.split("\r\n")
    vm = HDR_RE.match(vlines[0])
    vcount = int(vm.group(2), 16) if vm else -1
    checks = {
        "GroupName \"Coal\"": 'GroupName "Coal"' in vt,
        "coal pile 01 x5": vt.count("coal pile 01") == 5,
        "licznik naglowka zgadza sie": vcount == count,
        "mead pile 01 nietknięty": "mead pile 01" in vt,
        "food simple pile 01 nietknięty": "food simple pile 01" in vt,
        "linia END obecna": "<CULTURES_CIF_END>" in vt,
    }
    print("== weryfikacja ==")
    allok = True
    for k, v in checks.items():
        print("   [%s] %s" % ("OK" if v else "BLAD", k))
        allok = allok and v
    if not allok:
        raise SystemExit("WERYFIKACJA NIEUDANA - nie podmieniam plikow.")
    print("WERYFIKACJA: OK")

    if not args.write:
        print("DRY-RUN — nie podmieniono. Uzyj --write, aby zapisac.")
        return 0

    # 6. backup + podmiana obu kopii
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    for c in COPIES:
        bak = c.with_name(c.name + ".bak_coalpalette_" + stamp)
        shutil.copy2(c, bak)
        shutil.copy2(new_cif, c)
        print("backup: %s" % bak.name)
        print("podmieniono: %s" % c)
    print("WYNIK: OK — paleta edytora zawiera 'coal pile 01'. Zrestartuj edytor i sprawdz.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
