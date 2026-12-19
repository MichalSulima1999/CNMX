"""S2a - test ukladu: revmap bajtowa 127, sloty 0..59, tabela handlu.

Symuluje to, co robi gra po patchach EtapC:
  * parser FUN_00414DE0: init revmap 127 x 0xFF, potem `logicgood` 1..66
    zapisuje slot bajtem i ustawia flage +0x2C+good,
  * czytnik FUN_0044B9BD: movsx bajt (0xFF = -1),
  * panel FUN_004AA3D8: 7 wierszy z tabeli 0x4F6590 filtrowanych flaga,
    potem petla "extra" 1..66 dopisuje brakujace do wiersza 6,
  * lista "zaladowane" FUN_004AA543: 1..66.

Sprawdza tez, ze zapisy nie wychodza poza bezpieczne obszary rekordu
(flagi 56..67 -> 0x64..0x6F, revmap 0..126 -> 0x78..0xF6).

Uzycie: python .ai\\scripts\\test_phase2_s2a_layout.py
"""
import re
import struct
import sys
from pathlib import Path

BASE = 0x400000
EXE = Path("CN.PLMOD.exe")
VT_INI = Path("Data/logic/vehicletypes.ini")
GOODS_INI = Path("Data/text/pol/strings/gameobjects/goods.ini")
GT_INI = Path("Data/logic/goodtypes.ini")

TABLE_VA = 0x4F6590
TABLE_STRIDE = 14
GOODS = list(range(56, 67))
TYPES_WITH_GOODS = {1, 2, 3, 4, 6}
TYPES_WITHOUT_GOODS = {5}

# pola rekordu vehicletype (stride 0x1DC, 7 rekordow)
REC = {
    "name": 0x00,
    "logicsize": 0x20,
    "stockslots": 0x24,
    "good_count": 0x28,
    "flags": 0x2C,       # 0..55, 56..67 -> 0x64..0x6F (wolne)
    "stockvector": 0x70, # 2 dwordy
    "revmap": 0x78,      # mapa bajtowa 127 B -> 0x78..0xF6
    "passengerslots": 0x180,
    "lgps": 0x184,       # 56 B (0..55) -> 0x184..0x1BB
    "logiccommander": 0x1BC,
}

errors = []


def err(msg):
    errors.append(msg)
    print("  BLAD:", msg)


def parse_vt():
    text = VT_INI.read_bytes().decode("cp1250")
    lines = text.split("\r\n") if "\r\n" in text else text.split("\n")
    starts = [i for i, l in enumerate(lines) if l.strip().lower() == "[vehicletype]"]
    out = {}
    for k, i in enumerate(starts):
        end = starts[k + 1] if k + 1 < len(starts) else len(lines)
        typ = None
        goods = []
        lgps = []
        stockslots = None
        for ln in lines[i + 1:end]:
            s = ln.strip()
            low = s.lower()
            if low.startswith("type "):
                typ = int(s.split()[1])
            elif low.startswith("stockslots "):
                stockslots = int(s.split()[1])
            elif low.startswith("logicgood "):
                goods.append(int(s.split()[1]))
            elif low.startswith("logicpassenger "):
                lgps.append(int(s.split()[1]))
        if typ is None:
            err("sekcja bez type w linii %d" % (i + 1))
            continue
        out[typ] = {"goods": goods, "lgps": lgps, "stockslots": stockslots}
    return out


def parse_ini_ids(path, key, value_re):
    """Zbiera wartosci `key N` z pliku (cp1250)."""
    text = path.read_bytes().decode("cp1250", errors="replace")
    return [int(m.group(1)) for m in re.finditer(value_re, text)]


def main():
    exe = EXE.read_bytes()
    vts = parse_vt()
    print("sekcje vehicletypes.ini: %s" % sorted(vts))

    print("== 1. dane logicgood ==")
    for typ, d in sorted(vts.items()):
        goods = d["goods"]
        print("  type %d: %d logicgood, stockslots=%s, lgps=%d"
              % (typ, len(goods), d["stockslots"], len(d["lgps"])))
        if typ in TYPES_WITH_GOODS:
            if len(goods) != 60:
                err("type %d: %d logicgood (oczekiwano 60)" % (typ, len(goods)))
            for g in GOODS:
                if g not in goods:
                    err("type %d: brak logicgood %d" % (typ, g))
            if len(set(goods)) != len(goods):
                err("type %d: duplikat logicgood" % typ)
        if typ in TYPES_WITHOUT_GOODS and goods:
            err("type %d: nieoczekiwane logicgood %s" % (typ, goods))
        # lgps 56+ nadpisalby logiccommander (+0x1BC): lgps[55]=0x1BB
        bad = [g for g in d["lgps"] if g > 55]
        if bad:
            err("type %d: lgps %s wychodzi poza tablice +0x184" % (typ, bad))

    print("== 2. symulacja parsera: revmap 127 x 0xFF + sloty ==")
    for typ, d in sorted(vts.items()):
        revmap = [0xFF] * 127
        flags = [0] * 128
        slot = 0
        for g in d["goods"]:
            # parser: cmp eax,0x42 / jg -> akceptuje good <= 0x42 (66)
            if 0 < g <= 0x42:
                revmap[g] = slot
                flags[g] = 1
                slot += 1
        print("  type %d: slotow=%d" % (typ, slot))
        if slot > 66:
            err("type %d: slotow %d > 66 (tablice kontenera)" % (typ, slot))
        if typ in TYPES_WITH_GOODS:
            for g in GOODS:
                if revmap[g] == 0xFF:
                    err("type %d: revmap[%d] = -1 po S2a" % (typ, g))
                if not (0 <= revmap[g] < 66):
                    err("type %d: revmap[%d]=%d poza 0..65" % (typ, g, revmap[g]))
            # fallbacki dobr 18..23 czytaja revmap[16]/[17]
            for g in (16, 17):
                if revmap[g] == 0xFF:
                    err("type %d: fallback revmap[%d] = -1" % (typ, g))
            # flagi 56..66 musza byc ustawione (filtr panelu)
            for g in GOODS:
                if not flags[g]:
                    err("type %d: flaga +0x2C+%d nie ustawiona" % (typ, g))

        # zakresy zapisow
        if REC["flags"] + 66 >= REC["stockvector"]:
            err("flaga good 66 (+0x%X) wchodzi na stockvector" % (REC["flags"] + 66))
        if REC["revmap"] + 126 >= REC["passengerslots"]:
            err("revmap[126] (+0x%X) wchodzi na passengerslots" % (REC["revmap"] + 126))

    print("== 3. tabela handlu 0x4F6590 (po patchu S2a) ==")
    table = []
    for g in range(7):
        row = []
        for k in range(TABLE_STRIDE):
            va = TABLE_VA + (g * TABLE_STRIDE + k) * 4
            row.append(struct.unpack_from("<I", exe, va - BASE)[0])
        table.append(row)
    # nakladka S2a
    overrides = {
        (1, 13): 57, (3, 8): 66, (3, 9): 58,
        (4, 10): 61, (4, 11): 62, (4, 12): 63, (4, 13): 56,
        (5, 11): 59, (5, 12): 60, (6, 6): 64, (6, 7): 65,
    }
    for (g, k), v in overrides.items():
        if table[g][k] != 0:
            err("slot tabeli g%d[%d] nie jest wolny (jest %d)" % (g, k, table[g][k]))
        table[g][k] = v

    for typ, d in sorted(vts.items()):
        if typ not in TYPES_WITH_GOODS:
            continue
        flags = set(d["goods"])
        rows = []
        for g in range(7):
            rows.append([x for x in table[g] if x != 0 and x in flags])
        # petla "extra" 1..66: dopisz do wiersza 6, jesli nie ma w zadnym
        present = {x for row in rows for x in row}
        for good in range(1, 67):
            if good in flags and good not in present:
                rows[6].append(good)
                present.add(good)
        seen = [x for row in rows for x in row]
        if len(seen) != len(set(seen)):
            err("type %d: duplikat dobra w wierszach panelu" % typ)
        for g in GOODS:
            if seen.count(g) != 1:
                err("type %d: dobro %d wystepuje %d razy w panelu"
                    % (typ, g, seen.count(g)))
        print("  type %d: wiersze %s" % (typ, [len(r) for r in rows]))

    print("== 4. nazwy UI i rekordy goodtypes ==")
    names = set(parse_ini_ids(GOODS_INI, "stringn", r"stringn (\d+) "))
    for g in GOODS:
        if g not in names:
            err("goods.ini: brak stringn %d (UI dostanie NULL)" % g)
    gt_text = GT_INI.read_bytes().decode("cp1250", errors="replace")
    gt_types = set(int(m.group(1)) for m in re.finditer(r"^type (\d+)\s*$", gt_text, re.M))
    for g in GOODS:
        if g not in gt_types:
            err("goodtypes.ini: brak wpisu type %d" % g)

    print()
    if errors:
        print("WYNIK: %d BLEDOW" % len(errors))
        return 1
    print("WYNIK: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
