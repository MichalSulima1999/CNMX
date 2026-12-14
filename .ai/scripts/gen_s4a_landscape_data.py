"""S4a (13.12.2026) - dane: nowe typy krajobrazu 89/90 + sterty.
(14.12.2026: typ 91 = smoła/tar WYCOFANY - dobro testowe 67 usunięte z moda,
 pozostały tylko 89 (textile) i 90 (saltpeter).)

Po podniesieniu petli mapy krajobrazu (`0x412B98`, cave `0x4F2680`) mapa
`0x510C60[landscapetype]` musi wskazywac realne dobra. W `goodtypes.ini`
kolizje tagow wygladaly tak:

    type 56 textile    -> landscapetype 80  (koliduje z `cadaver_meat`)
    type 64 saltpeter  -> landscapetype 85  (koliduje z `chest_wooden`)
    type 67 tar        -> landscapetype  7  (koliduje z `wood`!)

Po zmianie (56->89, 64->90) tagi sa unikalne, a mapa dostaje:
    map[88] = 66 (wegiel), map[89] = 56 (textile), map[90] = 64 (saltpeter).

Dobro 67 (smoła) po wycofaniu (14.12) ma `landscapetype 1` - tag "void",
ktory cave 0x4F2680 pomija (`cmp $0x2; jb skip`), wiec mapa nie koliduje
z drewnem (map[7] = 5). W razie ponownego wlaczenia dobra 67 TRZEBA
przywrocic mu unikalny tag >= 2 (np. 91) RAZEM z typem w `landscapetypes.cif`
i sterta w `landscapes.cif` - inaczej map[7] = 67 (sterty drewna dalyby
smole). Kontrola: `.ai/scripts/check_landscape_map.py`.

Pliki:
    Data/logic/landscapetypes.cif              - semantyka typu (pole `transition`)
    Data/engine2d/inis/landscapes/landscapes.cif - obiekt graficzny sterty

Nowe typy sa kopiami wzorca typu 88 (wegiel, dziala w grze od 30.10):
`transition 3 <type> 2 -1 <good>` = podniesienie sterty zwraca dobro <good>
(potwierdzone w HANDOFF-2026-10-30-WLASNA-GRAFIKA-WEGLA.md).

Grafika: ZERO nowych assetow - palety i kadry z istniejacych stert
(`goods_leather` 75..79, `goods_stone` 15..19, `goods_wood` 0..4),
boby z `ls_goods.bmd`.

UZYCIE
    python .ai\\scripts\\gen_s4a_landscape_data.py --verify
    python .ai\\scripts\\gen_s4a_landscape_data.py --write
"""
import datetime
import re
import shutil
import subprocess
import sys
from pathlib import Path

CIF2TXT = Path("mapper tools/cif2txt.exe")
TYPES_CIF = Path("Data/logic/landscapetypes.cif")
LAND_CIF = Path("Data/engine2d/inis/landscapes/landscapes.cif")
TMP = Path(".ai/tmp/s4a")

# (typ, nazwa, good, kolor debug, nazwa sterty, paleta, [(valency, frame), ...])
NEW = [
    (89, "textile", 56, (120, 90, 60), "textile pile 01", "goods_leather",
     [(5, 79), (4, 78), (3, 77), (2, 76), (1, 75)]),
    (90, "saltpeter", 64, (190, 190, 140), "saltpeter pile 01", "goods_stone",
     [(5, 19), (4, 18), (3, 17), (2, 16), (1, 15)]),
]

# typy wycofane 14.12.2026 - nie wolno ich odtwarzać
WITHDRAWN = [(91, "tar (smoła)", 67, "tar pile 01")]


def cif_to_txt(cif, txt):
    r = subprocess.run([str(CIF2TXT), "C", str(cif), str(txt)],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit("cif2txt C zakonczyl sie bledem: %s%s" % (r.stdout, r.stderr))
    return txt


def txt_to_cif(txt, cif):
    r = subprocess.run([str(CIF2TXT), "T", str(txt), str(cif)],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit("cif2txt T zakonczyl sie bledem: %s%s" % (r.stdout, r.stderr))
    return cif


def read_lines(path):
    raw = path.read_bytes()
    return raw.decode("cp1250"), raw


def type_block(spec):
    t, name, good, color, _pile, _pal, _frames = spec
    return [
        "%01%landscapetype",
        "%%02%%type %d" % t,
        '%%02%%name "%s"' % name,
        "%02%allowedonland 1",
        "%02%maximumValency 6",
        "%%02%%transition 3 %d 2 -1 %d" % (t, good),
        "%%02%%transition 4 %d 2 +1 0" % t,
        "%%02%%debugcolor %d %d %d" % color,
    ]


def pile_block(spec):
    t, _name, _good, _color, pile, palette, frames = spec
    out = [
        "%01%GfxLandscape",
        '%%02%%EditName "%s"' % pile,
        '%02%EditGroups "goods all" "good piles all" "good piles build"',
        "%%02%%LogicType %d" % t,
        "%02%LogicMaximumValency 5",
        "%02%LogicIsWorkable 1",
        "%02%logicispileableonmap 1",
        "%02%LogicWorkArea 1 0 0 1",
        '%02%GfxBobLibs "data\\engine2d\\bin\\bobs\\ls_goods.bmd" '
        '"data\\engine2d\\bin\\bobs\\ls_goods_s.bmd"',
        '%%02%%GfxPalette "%s"' % palette,
    ]
    for val, frame in frames:
        out.append("%%02%%GfxFrames %d %d" % (val, frame))
    out += [
        "%02%GfxStatic 1",
        "%02%GfxLoopAnimation 0",
        "%02%GfxShadingFactor 0.600000",
        "%02%GfxUserFXMatrix 0",
        "%02%GfxDynamicBackground 0",
        "%02%gfxdrawvoidever 0",
        '%%02%%GfxTransition 3 "%s"' % pile,
        '%%02%%GfxTransition 4 "%s"' % pile,
    ]
    return out


HDR_RE = re.compile(r"^(<CULTURES_CIF_BEGIN><03FD>)<([0-9A-Fa-f]{8})>(.*)$")


def insert_blocks(text, blocks):
    lines = text.split("\r\n")
    end = [i for i, ln in enumerate(lines) if ln.startswith("<CULTURES_CIF_END>")]
    if len(end) != 1:
        raise SystemExit("BLAD: znaleziono %d linii END" % len(end))
    i = end[0]
    # naglowek: licznik = liczba linii body (bez naglowka i linii END)
    m = HDR_RE.match(lines[0])
    if not m:
        raise SystemExit("BLAD: nierozpoznany naglowek: %r" % lines[0][:80])
    old_count = int(m.group(2), 16)
    new_lines = lines[:i] + blocks + lines[i:]
    # realnych linii = elementy bez ostatniego pustego (za koncem pliku)
    real = [ln for ln in new_lines]
    while real and real[-1] == "":
        real.pop()
    count = len(real) - 2          # minus naglowek i END
    new_lines[0] = "%s<%08X>%s" % (m.group(1), count, m.group(3))
    print("   naglowek: %s -> %08X (bylo %08X, +%d linii)"
          % (m.group(1), count, old_count, count - old_count))
    return "\r\n".join(new_lines)


def backup(path):
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    dst = path.with_suffix(path.suffix + ".bak_s4a_" + stamp)
    shutil.copy2(path, dst)
    return dst


def build(cif_path, block_fn, tag):
    """Zwraca (nowy tekst, opis zmian). Bloki juz obecne sa pomijane
    (idempotencja --write: 13.12 skrypt byl jednorazowy)."""
    TMP.mkdir(parents=True, exist_ok=True)
    cur_txt = TMP / ("%s_cur.txt" % tag)
    cif_to_txt(cif_path, cur_txt)
    text = cur_txt.read_bytes().decode("cp1250")
    blocks = []
    for spec in NEW:
        t, name, _good, _c, pile, _p, _f = spec
        key = ("%%02%%type %d" % t) if tag == "lt" else ('%%02%%EditName "%s"' % pile)
        if key in text:
            print("   typ %d (%s) juz jest w pliku - pomijamy" % (t, name))
            continue
        blocks += block_fn(spec)
    if not blocks:
        return text, text, cur_txt
    new_text = insert_blocks(text, blocks)
    return text, new_text, cur_txt


def cmd_verify():
    ok = True
    for cif_path, block_fn, tag in ((TYPES_CIF, type_block, "lt"),
                                    (LAND_CIF, pile_block, "ls")):
        old, new, cur = build(cif_path, block_fn, tag)
        added = len(new.split("\r\n")) - len(old.split("\r\n"))
        print("== %s ==" % cif_path)
        print("   blokow do dodania: %d, linii do dodania: %d" % (len(NEW), added))
        # round-trip: obecny .cif -> .txt -> .cif musi byc identyczny
        rt = TMP / ("%s_rt.cif" % tag)
        txt_to_cif(cur, rt)
        same = rt.read_bytes() == cif_path.read_bytes()
        print("   round-trip C->T->C identyczny: %s" % ("TAK" if same else "NIE"))
        if not same:
            ok = False
        # czy docelowe typy/objekty juz istnieja?
        for spec in NEW:
            t, name, good, _c, pile, _p, _f = spec
            key = ("%%02%%type %d" % t) if tag == "lt" else ('EditName "%s"' % pile)
            found = key in old
            print("   typ %d (%s, good %d) %s w obecnym pliku" % (
                t, name, good, "JEST" if found else "brak -> dodajemy"))
        # typy wycofane 14.12.2026 - nie moga juz wystepowac
        for t, name, _good, pile in WITHDRAWN:
            key = ("%%02%%type %d" % t) if tag == "lt" else ('EditName "%s"' % pile)
            if key in old:
                print("   BLAD: typ %d (%s) jest w pliku - powinien byc wycofany"
                      % (t, name))
                ok = False
        print()
    print("WYNIK:", "OK" if ok else "BLEDY")
    return 0 if ok else 1


def cmd_write():
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    for cif_path, block_fn, tag in ((TYPES_CIF, type_block, "lt"),
                                    (LAND_CIF, pile_block, "ls")):
        old, new, cur = build(cif_path, block_fn, tag)
        # 1) kopia zapasowa zywego pliku
        bak = cif_path.with_suffix(cif_path.suffix + ".bak_s4a_" + stamp)
        shutil.copy2(cif_path, bak)
        # 2) nowy tekst -> .cif (cif2txt sam liczy naglowek)
        new_txt = TMP / ("%s_new.txt" % tag)
        new_txt.write_bytes(new.encode("cp1250"))
        out_cif = TMP / ("%s_new.cif" % tag)
        txt_to_cif(new_txt, out_cif)
        # 3) weryfikacja round-trip nowego pliku
        chk = TMP / ("%s_chk.txt" % tag)
        cif_to_txt(out_cif, chk)
        if chk.read_bytes() != new_txt.read_bytes():
            raise SystemExit("BLAD: round-trip nowego %s rozjezdza sie" % tag)
        # 4) podmiana zywego pliku
        shutil.copy2(out_cif, cif_path)
        print("%s: zapisano (%d B), backup %s" % (cif_path, cif_path.stat().st_size,
                                                  bak.name))


if __name__ == "__main__":
    if "--write" in sys.argv:
        cmd_write()
    else:
        sys.exit(cmd_verify())
