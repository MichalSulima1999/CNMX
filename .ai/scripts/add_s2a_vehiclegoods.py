"""S2a - dopisz `logicgood 56..66` do sekcji vehicletypes.ini (typy 1,2,3,4,6).

DLACZEGO
    Panel handlu (FUN_004AA3D8) pokazuje dobro tylko wtedy, gdy flaga
    `vehicletype+0x2C+good` jest ustawiona przez parser `logicgood`
    (FUN_00414DE0). S2a podnosi limit parsera do 66, wiec dane musza
    zawierac wpisy 56..66. Slot kazdego dobra to licznik `logicgood`
    (0..59) - miesci sie w mapie bajtowej revmap (127 B) i w tablicach
    kontenera (66 B).

    Typ 5 (catapult) ma `stockslots 0` i zero `logicgood` - nie ruszamy.

NAGLOWEK
    Plik jest opakowany w <CULTURES_CIF_BEGIN><03FD><NNNNNNNN>; liczba
    NNNNNNNN = liczba linii miedzy wrapperami (sprawdzone na goods.ini:
    141 linii - 2 = 139 = 0x8B). Po dodaniu 55 linii naglowek rosnie
    0x1A0 -> 0x1D7.

UZYCIE
    python .ai\\scripts\\add_s2a_vehiclegoods.py            # dry-run
    python .ai\\scripts\\add_s2a_vehiclegoods.py --write    # zapis + backup
"""
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

INI = Path("Data/logic/vehicletypes.ini")
TYPES = {1, 2, 3, 4, 6}
GOODS = list(range(56, 67))
HEADER_RE = re.compile(r"^(<CULTURES_CIF_BEGIN><[0-9A-Fa-f]+><)([0-9A-Fa-f]{8})(>.*)$")


def parse_sections(lines):
    """Zwraca [(start, end, type)] - zakresy linii sekcji [vehicletype]."""
    out = []
    starts = [i for i, ln in enumerate(lines) if ln.strip().lower() == "[vehicletype]"]
    for k, i in enumerate(starts):
        end = starts[k + 1] if k + 1 < len(starts) else len(lines)
        typ = None
        for ln in lines[i + 1:end]:
            s = ln.strip()
            if s.lower().startswith("type "):
                try:
                    typ = int(s.split()[1])
                except (IndexError, ValueError):
                    typ = None
                break
        out.append((i, end, typ))
    return out


def main(write):
    raw = INI.read_bytes()
    text = raw.decode("cp1250")
    nl = "\r\n" if "\r\n" in text else "\n"
    lines = text.split(nl)
    trailing = bool(lines) and lines[-1] == ""
    if trailing:
        lines.pop()

    m = HEADER_RE.match(lines[0])
    if not m:
        raise SystemExit("BLAD: brak naglowka CIF w %s" % INI)
    old_count = int(m.group(2), 16)
    content = len(lines) - 2
    if old_count != content:
        raise SystemExit("BLAD: naglowek %d != linii content %d" % (old_count, content))

    sections = parse_sections(lines)
    print("sekcji [vehicletype]: %d" % len(sections))
    inserts = []
    for start, end, typ in sections:
        last_lg = None
        has66 = False
        for i in range(start + 1, end):
            s = lines[i].strip().lower()
            if s.startswith("logicgood "):
                last_lg = i
                if s == "logicgood 66":
                    has66 = True
        print("  type %-3s linie %d..%d, logicgood=%s, 66=%s"
              % (typ, start + 1, end, "tak" if last_lg else "nie", has66))
        if typ in TYPES:
            if has66:
                print("    -> juz ma logicgood 66, pomijam")
                continue
            if last_lg is None:
                raise SystemExit("BLAD: type %s bez logicgood" % typ)
            inserts.append(last_lg + 1)

    if not inserts:
        print("Nic do zrobienia (dane juz po S2a).")
        return 0

    add = []
    for good in GOODS:
        add.append("logicgood %d" % good)

    # wstaw od konca, zeby indeksy pozostaly wazne
    new = list(lines)
    for at in sorted(inserts, reverse=True):
        new[at:at] = add

    new_content = len(new) - 2
    new[0] = m.group(1) + ("%08X" % new_content) + m.group(3)
    print("linie: %d -> %d, naglowek %08X -> %08X"
          % (len(lines), len(new), old_count, new_content))
    print("dodanych wpisow: %d (%d sekcji x %d dobr)"
          % (len(inserts) * len(add), len(inserts), len(add)))

    if not write:
        print("DRY-RUN: nic nie zapisano (--write aby zapisac)")
        return 0

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    bak = INI.with_name(INI.name + ".bak_s2a_" + stamp)
    shutil.copy2(INI, bak)
    print("backup: %s" % bak)

    blob = nl.join(new) + (nl if trailing else "")
    INI.write_bytes(blob.encode("cp1250"))
    print("zapisano %s (%d B)" % (INI, INI.stat().st_size))
    return 0


if __name__ == "__main__":
    sys.exit(main("--write" in sys.argv))
