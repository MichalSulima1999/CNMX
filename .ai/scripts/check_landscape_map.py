"""Kontrola spojnosci mapy krajobrazu i danych dóbr (14.12.2026).

Sprawdza:
  1. symuluje budowe mapy `0x510C60` (landscapetype -> good id):
       - stara petla gry: sloty 0..55 (koniec `cmp 0x37` @0x412B98)
       - nowa petla S4a (cave 0x4F2680): sloty 0..126, zapis tylko dla tag >= 2
     i wypisuje roznice - kazda roznica musi byc zamierzona;
  2. wykrywa KOLIZJE tagow (dwa dobra z tym samym `landscapetype >= 2`):
     kolizja oznacza, ze sterta jednego dobra bedzie oddawac drugie
     (np. map[7] = 67 smoła zamiast map[7] = 5 drewno);
  3. sprawdza, ze kazdy tag >= 2 uzywany przez dobre ma wpis w
     `Data/logic/landscapetypes.cif`;
  4. sprawdza, ze dobra testowe > 66 (obecnie 67 = smoła/tar) sa "martwe":
     `landscapetype` 0 lub 1 (pominiete przez cave) i brak pol `landscapeTo*`;
  5. sprawdza `CN.PLMOD/types/landscape_good_map.ini`: wpis ma istniejac typ
     krajobrazu i odpowiadajac mu good;
  6. sprawdza `CN.PLMOD/types/houses.ini`: brak `logicstock/logicproduction` dla
     wycofanych dóbr testowych (67) i obecność węgla 66 w smolarzu i HQ.

WYJATEK: python .ai\\scripts\\check_landscape_map.py
WYNIK: "OK" albo lista bledow (exit 1).
"""
import re
import subprocess
import sys
from pathlib import Path

CIF2TXT = Path("mapper tools/cif2txt.exe")
GOODTYPES = Path("Data/logic/goodtypes.ini")
TYPES_CIF = Path("Data/logic/landscapetypes.cif")
LAND_CIF = Path("Data/engine2d/inis/landscapes/landscapes.cif")
LGM = Path("CN.PLMOD/types/landscape_good_map.ini")
HOUSES = Path("CN.PLMOD/types/houses.ini")
TMP = Path(".ai/tmp/s4a")

# dobra testowe wycofone z moda (wieksze niz limit silnika 0..66)
DEAD_GOODS = {67: "tar (smoła)"}

# dozwolone roznice mapy "stara -> nowa" (dodane przez moda)
EXPECTED_MAP_DIFF = {88: 66, 89: 56, 90: 64}

# Tryb testowy S2-1 (20.12.2026): dobra testowe 67..70 dostaja unikalne typy
# 91..94 "cnmx_void" (poza typem 1 "void" z mapy!) - patrz
# fix_s21_good67_landscapetype.py. Brak obiektow LogicType 91..94 w
# landscapes.cif, wiec planista nie widzi zadnych zrodel krajobrazowych.
TEST_LT = {91: 67, 92: 68, 93: 69, 94: 70}


def read_cp1250(path):
    return path.read_bytes().decode("cp1250", errors="replace")


def parse_goodtypes():
    """Zwraca {type: (landscapetype, name, {pola})} - ostatni blok wygrywa."""
    txt = read_cp1250(GOODTYPES)
    by_type = {}
    for block in re.split(r"(?=\[goodtype\])", txt):
        m = re.search(r"(?m)^\s*type\s+(\d+)\s*$", block)
        if not m:
            continue
        t = int(m.group(1))
        lm = re.search(r"(?m)^\s*landscapetype\s+(\d+)\s*$", block)
        nm = re.search(r'(?m)^\s*name\s+"([^"]*)"', block)
        fields = dict(re.findall(r"(?m)^\s*([A-Za-z]+)\s+(-?\d+)\s*$", block))
        by_type[t] = (int(lm.group(1)) if lm else 0,
                      nm.group(1) if nm else "?",
                      fields)
    return by_type


def cif_text(cif):
    TMP.mkdir(parents=True, exist_ok=True)
    out = TMP / ("chk_%s.txt" % cif.stem)
    r = subprocess.run([str(CIF2TXT), "C", str(cif), str(out)],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit("cif2txt C(%s) blad: %s%s" % (cif, r.stdout, r.stderr))
    return out.read_bytes().decode("cp1250")


def main():
    errors = []
    by_type = parse_goodtypes()

    # Tryb testowy S2-1 (19.12.2026): tymczasowe dane dobr testowych 67..70.
    # Rejestr CN.PLMOD\types\cnmx_goods.ini zawiera marker "TEST S2-1" - gdy
    # jest, kontrola martwych dobr (DEAD_GOODS) dla dobr testowych jest
    # zawieszona. Po wycofaniu danych (S2-4) marker zniknie i kontrola
    # wroci do pelni.
    reg_path = HOUSES.parent / "cnmx_goods.ini"
    test_mode = reg_path.exists() and "TEST S2-1" in read_cp1250(reg_path)
    TEST_GOODS = {67, 68, 69, 70}
    expected = dict(EXPECTED_MAP_DIFF)
    if test_mode:
        expected.update(TEST_LT)

    # --- 1. mapa: stara (0..55) vs nowa (0..126, tag >= 2) ---
    old = {}
    for slot in range(0, 0x38):
        tag = by_type.get(slot, (0, ""))[0]
        old[tag] = slot
    new = {}
    for slot in range(0, 0x7F):
        tag = by_type.get(slot, (0, ""))[0]
        if tag >= 2:
            new[tag] = slot

    diff = {}
    for tag in sorted(set(old) | set(new)):
        if tag < 2:
            continue
        if old.get(tag) != new.get(tag):
            diff[tag] = (old.get(tag), new.get(tag))
    print("== mapa krajobrazu 0x510C60 ==")
    for tag in sorted(diff):
        a, b = diff[tag]
        nm = by_type.get(b, (0, "?"))[1] if b is not None else "-"
        print("   map[%3d]: stara=%s -> nowa=%s (%s)" % (tag, a, b, nm))
    for tag, good in sorted(expected.items()):
        if diff.get(tag, (None, None))[1] != good:
            errors.append("map[%d] powinno wskazywac good %d, jest %s"
                          % (tag, good, diff.get(tag, (None, None))[1]))
    for tag, (a, b) in diff.items():
        if tag not in expected:
            errors.append("niezamierzona zmiana mapy: map[%d] %s -> %s" % (tag, a, b))

    # --- 2. kolizje tagow ---
    print()
    print("== kolizje landscapetype (tag >= 2) ==")
    seen = {}
    collisions = 0
    for t in sorted(by_type):
        tag = by_type[t][0]
        if tag < 2:
            continue
        if tag in seen:
            collisions += 1
            print("   KOLIZJA tag %d: good %d (%s) vs good %d (%s)"
                  % (tag, seen[tag][0], seen[tag][1], t, by_type[t][1]))
            errors.append("kolizja landscapetype %d: good %d i %d" % (tag, seen[tag][0], t))
        else:
            seen[tag] = (t, by_type[t][1])
    if not collisions:
        print("   brak (kazdy tag >= 2 nalezy do jednego dobra)")

    # --- 3. typy krajobrazu w .cif ---
    print()
    print("== Data/logic/landscapetypes.cif ==")
    lt = cif_text(TYPES_CIF)
    lt_types = set(int(m) for m in re.findall(r"(?m)^%02%type\s+(\d+)\s*$", lt))
    for tag in sorted(new):
        if tag not in lt_types:
            errors.append("good %d uzywa landscapetype %d, brak takiego typu w .cif"
                          % (new[tag], tag))
    for dead, name in DEAD_GOODS.items():
        if test_mode and dead in TEST_GOODS:
            # w trybie testowym S2-1 dobro testowe ma unikalny typ 91..94
            # (cnmx_void, brak obiektow na mapie) - sprawdzamy to nizej
            want = TEST_LT.get(by_type.get(dead, (0, "", {}))[0])
            if want != dead:
                errors.append("test good %d nie ma unikalnego typu z TEST_LT %s"
                              % (dead, sorted(TEST_LT.items())))
            continue
        if dead in by_type:
            tag = by_type[dead][0]
            if tag >= 2:
                errors.append("good %d (%s) nie jest martwy: landscapetype %d >= 2"
                              % (dead, name, tag))
            for f in ("landscapeToHarvest", "landscapeToPickup", "landscapeToStore"):
                if f in by_type[dead][2]:
                    errors.append("good %d (%s) ma pole %s - nie jest wycofany"
                                  % (dead, name, f))
    for tag in sorted(expected):
        if tag not in lt_types:
            errors.append("landscapetype %d uzywany przez mape nie istnieje w .cif" % tag)
    print("   typow w .cif: %d (89=%s 90=%s 91=%s 92=%s 93=%s 94=%s)"
          % (len(lt_types), 89 in lt_types, 90 in lt_types, 91 in lt_types,
             92 in lt_types, 93 in lt_types, 94 in lt_types))
    print("   TEST_LT (cnmx_void) obecne w .cif: %s (tryb testowy=%s)"
          % (all(t in lt_types for t in TEST_LT), test_mode))

    # --- 4. sterty (.cif) ---
    print()
    print("== Data/engine2d/inis/landscapes/landscapes.cif ==")
    ls = cif_text(LAND_CIF)
    piles = re.findall(r'(?m)^%02%EditName\s+"([^"]*)"\s*$', ls)
    tar_piles = [p for p in piles if p.lower().startswith("tar ")]
    print("   stert: %d, z 'tar': %s (oczekiwano: brak)" % (len(piles), tar_piles or "brak"))
    if tar_piles:
        errors.append("w landscapes.cif sa nadal sterty smoły: %s" % tar_piles)
    ls_types = set(int(m) for m in re.findall(r"(?m)^%02%LogicType\s+(\d+)\s*$", ls))
    if 91 in ls_types:
        errors.append("w landscapes.cif jest obiekt z LogicType 91 (sterta smoły)")
    if test_mode:
        for t, g in sorted(TEST_LT.items()):
            if t in ls_types:
                errors.append("w landscapes.cif jest obiekt LogicType %d (typ testowy dobra %d)" % (t, g))
    for tag in sorted(EXPECTED_MAP_DIFF):
        if tag not in ls_types:
            errors.append("brak sterty dla landscapetype %d" % tag)

    # --- 5. landscape_good_map.ini ---
    print()
    print("== %s ==" % LGM)
    for ln in read_cp1250(LGM).splitlines():
        ln = ln.strip()
        if not ln or ln.startswith(";") or ln.startswith("["):
            continue
        m = re.match(r"^(\d+)\s*=\s*(\d+)$", ln)
        if not m:
            continue
        tag, good = int(m.group(1)), int(m.group(2))
        if tag not in lt_types:
            errors.append("landscape_good_map: tag %d nie istnieje w .cif" % tag)
        if good in DEAD_GOODS:
            errors.append("landscape_good_map: wpis %d = %d (%s) - dobro wycofane"
                          % (tag, good, DEAD_GOODS[good]))
        if good in by_type and by_type[good][0] != tag:
            errors.append("landscape_good_map: %d = %d, ale good %d ma landscapetype %d"
                          % (tag, good, good, by_type[good][0]))
        print("   %s (good %d: %s)" % (ln, good, by_type.get(good, (0, "?"))[1]))

    # --- 6. houses.ini (CN.PLMOD) ---
    print()
    print("== %s ==" % HOUSES)
    houses = read_cp1250(HOUSES)
    if test_mode:
        print("   TEST MODE S2-1 (marker w cnmx_goods.ini) - kontrola dead-goods %s zawieszona"
              % sorted(TEST_GOODS))
    for dead in DEAD_GOODS:
        if test_mode and dead in TEST_GOODS:
            continue
        for pat in ("logicstock %d " % dead, "logicproduction %d" % dead):
            if pat in houses:
                errors.append("houses.ini zawiera `%s` (dobro %d wycofane)" % (pat, dead))
    if "logicproduction 66" not in houses:
        errors.append("houses.ini: brak `logicproduction 66` (wegiel w smolarzu)")
    if "logicstock 66 15 0" not in houses:
        errors.append("houses.ini: brak `logicstock 66 15 0` (magazyn wegla w smolarzu)")
    if "logicstock 66 150 1" not in houses:
        errors.append("houses.ini: brak slotu wegla 66 w HQ")
    print("   smolarz: logicproduction 66=%s, logicstock 66 15 0=%s"
          % ("logicproduction 66" in houses, "logicstock 66 15 0" in houses))
    print("   HQ: logicstock 66 150 1=%s, slot 67 obecny=%s"
          % ("logicstock 66 150 1" in houses, "logicstock 67 150 1" in houses))

    print()
    if errors:
        print("BLEDY (%d):" % len(errors))
        for e in errors:
            print("   - %s" % e)
        print()
        print("WYNIK: BLEDY")
        return 1
    print("WYNIK: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
