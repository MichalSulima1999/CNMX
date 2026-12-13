"""Phase 2 / S4a - pula stosow dobr 400 x 0x184 -> 0x278 (spis dobr 66 -> 127).

CEL
    Rekord "stosu dobr na ziemi" (pula `DAT_00512750`, 400 rekordow) ma pole
    `+0x7C` = spis dobr. W stanie po 17.11.2026 spis ma 67 dwordow (stride
    `0x188`), wiec dobro 66 (wegiel) dziala, ale dobro 67+ (smola) trafia
    poza spis. S4a robi spis 127 dwordow (good 0..126):
        record 0x184 -> 0x278        (0x7C + 0x1FC)
        pula   0x25E40 -> 0x62800    (400 x 0x278)
        memset rekordu 0x188 -> 0x278, memset spisu 0x10C -> 0x1FC

DOWODY (disasm `CN.PLMOD.exe`, .ai/docs/RE-2026-11-16-CENSUS-DOBR.md)
    0x4267A9  mov $0x25E40,%ebx           - rozmiar puli (alloc)
    0x4267B9  mov $0x184,%ebp             - stride init pozycji i puli
    66 x      imul r,r,0x184              - adresowanie rekordu
    3 x       add r,0x184                 - iteracja po rekordach
    0x44723B  push $0x184                 - memset calego rekordu
    0x4473BA  push $0x108 + lea 0x7C      - memset spisu
    0x41BC35  imul $0x61,%esi,%esi        - stride w DWORDACH (0x184/4)
    0x41BCB0  imul $0x61,%eax,%eax        - stride w DWORDACH

RAMKA KONSTRUKTORA BUDYNKU (f430FDA)
    `sub esp,0x10C`; 3 x `lea -0x10C(%ebp)`; petla `cmp ebx,0x43; jl`
    (dobra 0..66) oraz `FUN_00452C34` (`push 0x10C`, memset tablicy ilosci
    per dobro). S4a: 0x1FC (508 B), -0x1FC, petla 0x7F (0..126).

DWIE CAVE (imm8 nie miesci 0x9E = 158):
    0x41BC35  11 B  -> E9 rel32 + 6 x 90;  cave 0x4F2650:
                      imul esi,esi,0x9E / add 0x4(%edi),%esi /
                      andl $0,0x7C(%eax,%esi,4) / jmp 0x41BC40
    0x41BCB0  6 B   -> E9 rel32 + 90;       cave 0x4F2670:
                      imul eax,eax,0x9E / lea 0x4(%esi),%ecx / jmp 0x41BCB6

MAPA KRAJOBRAZU (0x510C60) - decyzja uzytkownika 13.12.2026
    Petla `0x412B98` (goodtypes -> `map[landscapetype] = good`) konczy sie na
    rekordzie 55. Podniesienie do 126 z jednoczesnym POMINIECIEM tagow 0 i 1
    (cave 0x4F2680) zostawia `map[0]` i `map[1]` dokladnie takie jak dzis
    (0x37 = dzisiejsze zachowanie dla typu `void`), a dodaje tagi >= 2.
    Bez tego rekordy 57..63/65 (tag 1) nadpisalyby `map[1]` (void -> dobro 65),
    a puste rekordy 68..126 ustawilyby `map[0]` = 126.
    UWAGA: wymaga unikalnych `landscapetype` w danych (56 -> 89, 64 -> 90,
    67 -> 91); bez tego `map[80]` = textile (cadaver_meat), `map[85]` =
    saltpeter (chest_wooden), `map[7]` = tar (drewno!).

UZYCIE
    python .ai\\scripts\\gen_phase2_s4a.py --verify   # tylko sprawdzenia
    python .ai\\scripts\\gen_phase2_s4a.py --write    # przepisz patches_ext.h
"""
import re
import sys
from pathlib import Path

BASE = 0x400000
EXE = Path("CN.PLMOD.exe")
TABLE = Path("etapa_gen/patches_ext.h")

# --- 73 wpisy 4-bajtowe (VA miejsca zapisu, rozmiar, oryginal, nowe, rodzaj) --
SITES = [
    (0x0411DEB, 4, "84010000", "78020000", "imul"),
    (0x041B126, 4, "84010000", "78020000", "imul"),
    (0x041B16B, 4, "84010000", "78020000", "imul"),
    (0x041B1D9, 4, "84010000", "78020000", "imul"),
    (0x041B3FB, 4, "84010000", "78020000", "imul"),
    (0x041B625, 4, "84010000", "78020000", "imul"),
    (0x041B66A, 4, "84010000", "78020000", "imul"),
    (0x041B69F, 4, "84010000", "78020000", "imul"),
    (0x041B764, 4, "84010000", "78020000", "imul"),
    (0x041B782, 4, "84010000", "78020000", "imul"),
    (0x041B847, 4, "84010000", "78020000", "imul"),
    (0x041B8C7, 4, "84010000", "78020000", "imul"),
    (0x041BA88, 4, "84010000", "78020000", "imul"),
    (0x041BB6A, 4, "84010000", "78020000", "imul"),
    (0x041BBEE, 4, "84010000", "78020000", "imul"),
    (0x041BC62, 4, "84010000", "78020000", "imul"),
    (0x041BE35, 4, "84010000", "78020000", "imul"),
    (0x041BED7, 4, "84010000", "78020000", "imul"),
    (0x041BF95, 4, "84010000", "78020000", "imul"),
    (0x041C023, 4, "84010000", "78020000", "imul"),
    (0x04201CF, 4, "84010000", "78020000", "imul"),
    (0x0420A83, 4, "84010000", "78020000", "imul"),
    (0x04267AA, 4, "405e0200", "00280600", "pool"),
    (0x04267BA, 4, "84010000", "78020000", "mov"),
    (0x04268E2, 4, "84010000", "78020000", "imul"),
    (0x0426908, 4, "84010000", "78020000", "add"),
    (0x042697B, 4, "84010000", "78020000", "imul"),
    (0x04269C2, 4, "84010000", "78020000", "imul"),
    (0x042978C, 4, "84010000", "78020000", "imul"),
    (0x0429A22, 4, "84010000", "78020000", "imul"),
    (0x0429B31, 4, "84010000", "78020000", "imul"),
    (0x042DCDD, 4, "84010000", "78020000", "imul"),
    (0x042DD30, 4, "84010000", "78020000", "add"),
    (0x0446FF7, 4, "84010000", "78020000", "imul"),
    (0x0447060, 4, "84010000", "78020000", "add"),
    (0x044708A, 4, "84010000", "78020000", "imul"),
    (0x04470F0, 4, "84010000", "78020000", "imul"),
    (0x044716F, 4, "84010000", "78020000", "imul"),
    (0x04471FE, 4, "84010000", "78020000", "imul"),
    (0x044723C, 4, "84010000", "78020000", "push"),
    (0x044730E, 4, "84010000", "78020000", "imul"),
    (0x044734C, 4, "84010000", "78020000", "imul"),
    (0x04473BB, 4, "08010000", "fc010000", "memset"),
    (0x0447C8A, 4, "84010000", "78020000", "imul"),
    (0x0447CA9, 4, "84010000", "78020000", "imul"),
    (0x0447D0A, 4, "84010000", "78020000", "imul"),
    (0x0447D23, 4, "84010000", "78020000", "imul"),
    (0x0447D51, 4, "84010000", "78020000", "imul"),
    (0x0447D86, 4, "84010000", "78020000", "imul"),
    (0x0447FBC, 4, "84010000", "78020000", "imul"),
    (0x0447FDB, 4, "84010000", "78020000", "imul"),
    (0x044803B, 4, "84010000", "78020000", "imul"),
    (0x0448054, 4, "84010000", "78020000", "imul"),
    (0x0448086, 4, "84010000", "78020000", "imul"),
    (0x045F021, 4, "84010000", "78020000", "imul"),
    (0x045F48E, 4, "84010000", "78020000", "imul"),
    (0x047CA3E, 4, "84010000", "78020000", "imul"),
    (0x0483596, 4, "84010000", "78020000", "imul"),
    (0x048367D, 4, "84010000", "78020000", "imul"),
    (0x0483C1B, 4, "84010000", "78020000", "imul"),
    (0x0483C3C, 4, "84010000", "78020000", "imul"),
    (0x0494A7B, 4, "84010000", "78020000", "imul"),
    (0x0494AFC, 4, "84010000", "78020000", "imul"),
    (0x0494CDD, 4, "84010000", "78020000", "imul"),
    (0x0494E2D, 4, "84010000", "78020000", "imul"),
    (0x0494E9D, 4, "84010000", "78020000", "imul"),
    (0x04B4E4F, 4, "84010000", "78020000", "imul"),
    (0x04B553B, 4, "84010000", "78020000", "imul"),
    (0x04B5E21, 4, "84010000", "78020000", "imul"),
    (0x04BD4D3, 4, "84010000", "78020000", "imul"),
    (0x04BD5E1, 4, "84010000", "78020000", "imul"),
    (0x04CD279, 4, "84010000", "78020000", "imul"),
    (0x04CD2D8, 4, "84010000", "78020000", "imul"),
]

# --- ramka konstruktora budynku (VA, rozmiar, oryginal, nowe, opis) --------
FRAME = [
    (0x0430FDF, 4, "08010000", "fc010000", "ramka sub esp"),
    (0x04310D1, 4, "f8feffff", "04feffff", "baza -0x108 (arg 0x452C34)"),
    (0x0431120, 4, "f8feffff", "04feffff", "baza -0x108 (walencja)"),
    (0x0431185, 4, "f8feffff", "04feffff", "baza -0x108 (petla drop)"),
    (0x04311B0, 1, "42",       "7f",       "petla drop 0x42 -> 0x7F"),
    (0x0452C3C, 4, "08010000", "fc010000", "memset tablicy per dobro"),
]

# --- miejsca przeskalowania (patch E9) i cave ---------------------------------
SITE1 = 0x41BC35      # 11 B: imul esi,esi,0x61 / add 0x4(%edi),%esi / andl ...
SITE1_LEN = 11
SITE2 = 0x41BCB0      # 6 B: imul eax,eax,0x61 / lea 0x4(%esi),%ecx
SITE2_LEN = 6
MAP_LOOP = 0x412B89   # 20 B: petla map[tag] = good (cmp $0x37)
MAP_LOOP_LEN = 20

CAVE1 = 0x4F2650
CAVE2 = 0x4F2670
CAVE_MAP = 0x4F2680

# granice blokow w patches_ext.h: poczatek po markerze tekstowym, koniec po VA
# ostatniego wpisu bloku (odporne na zmiany opisow i na powtorne uruchomienie).
MARK_FRAME = "PRZY BUDYNKACH"
FRAME_END_VA = 0x452C3C      # ostatni wpis ramki (memset tablicy per dobro)
MARK_STRIDE = "STOSOW 0x184"
STRIDE_END_VA = 0x4CD2D8     # ostatni wpis stride (imul @004CD2D8)


def hexb(s):
    return bytes.fromhex(s)


def rel32(src_next, dst):
    return (dst - src_next) & 0xFFFFFFFF


def patch_jmp(src, dst, length):
    """E9 rel32 + 0x90 * (length-5)."""
    b = b"\xE9" + rel32(src + 5, dst).to_bytes(4, "little")
    assert len(b) <= length
    return b + b"\x90" * (length - len(b))


def build_caves():
    c1 = (b"\x69\xF6\x9E\x00\x00\x00"      # imul esi,esi,0x9E
          b"\x03\x77\x04"                 # add 0x4(%edi),%esi
          b"\x83\x64\xB0\x7C\x00")        # andl $0x0,0x7C(%eax,%esi,4)
    c1 += b"\xE9" + rel32(CAVE1 + len(c1) + 5, 0x41BC40).to_bytes(4, "little")
    c1 += b"\x90" * 0  # bez wypelnienia - dlugosc wynika z kodu

    c2 = (b"\x69\xC0\x9E\x00\x00\x00"      # imul eax,eax,0x9E
          b"\x8D\x4E\x04")                # lea 0x4(%esi),%ecx
    c2 += b"\xE9" + rel32(CAVE2 + len(c2) + 5, 0x41BCB6).to_bytes(4, "little")

    cm = (b"\x8B\x10"                      # mov (%eax),%edx
          b"\x83\xFA\x02"                  # cmp $0x2,%edx
          b"\x72\x07"                      # jb .skip (na inc ecx)
          b"\x89\x0C\x95\x60\x0C\x51\x00"  # mov %ecx,0x510c60(,%edx,4)
          b"\x41"                          # inc %ecx
          b"\x05\xD0\x00\x00\x00"          # add $0xD0,%eax
          b"\x83\xF9\x7F"                  # cmp $0x7F,%ecx
          b"\x7C\xE7"                      # jl -25 (poczatek petli)
          )
    cm += b"\xE9" + rel32(CAVE_MAP + len(cm) + 5, 0x412B9D).to_bytes(4, "little")
    assert len(cm) == 30, len(cm)
    return c1, c2, cm


def entry(va, data, desc):
    """Jeden wpis EtapC (max 8 B)."""
    assert 1 <= len(data) <= 8, len(data)
    return {"va": va, "size": len(data), "bytes": data, "desc": desc}


def chunks(va, data, desc_fmt):
    out = []
    for i in range(0, len(data), 8):
        part = data[i:i + 8]
        out.append(entry(va + i, part, desc_fmt(i, len(data))))
    return out


def build_entries():
    ents = []
    # 73 wpisy skalarne
    for va, size, orig, new, kind in SITES:
        name = {"imul": "imul r,r,0x184", "add": "add r,0x184",
                "mov": "mov ebp,0x184", "push": "push 0x184",
                "pool": "pula stosow 0x25E40", "memset": "memset spisu 0x108"}[kind]
        if kind == "pool":
            desc = "S4a: pula stosow 0x25E40 -> 0x62800 (400 x 0x278) @%07X" % va
        elif kind == "memset":
            desc = "S4a: memset spisu dobr 0x108 -> 0x1FC (127 dwordow) @%07X" % va
        else:
            desc = "S4a: stride rekordu stosu %s -> 0x278 @%07X" % (name, va)
        ents.append(entry(va, hexb(new), desc))

    # ramka konstruktora
    for va, size, orig, new, what in FRAME:
        if va == 0x4311B0:
            desc = "S4a: f430FDA %s (dobra 0..126)" % what
        elif va in (0x4310D1, 0x431120, 0x431185):
            desc = "S4a: f430FDA %s -0x10C -> -0x1FC" % what
        else:
            desc = "S4a: f430FDA %s 0x10C -> 0x1FC (127 slotow)" % what
        ents.append(entry(va, hexb(new), desc))

    c1, c2, cm = build_caves()

    # patch E9 w miejscach imul 0x61
    ents += chunks(SITE1, patch_jmp(SITE1, CAVE1, SITE1_LEN),
                   lambda i, n: "S4a: skok do cave (imul 0x61 -> 0x9E) @%07X [%d/%d]" % (SITE1 + i, i // 8 + 1, (n + 7) // 8))
    ents += chunks(SITE2, patch_jmp(SITE2, CAVE2, SITE2_LEN),
                   lambda i, n: "S4a: skok do cave (imul 0x61 -> 0x9E) @%07X [%d/%d]" % (SITE2 + i, i // 8 + 1, (n + 7) // 8))

    # petla mapy krajobrazu: 0..126, pomija tagi 0 i 1
    ents += chunks(MAP_LOOP, patch_jmp(MAP_LOOP, CAVE_MAP, MAP_LOOP_LEN),
                   lambda i, n: "S4a: petla mapy 0x412B98 -> cave (0..126, tagi>=2) @%07X [%d/%d]" % (MAP_LOOP + i, i // 8 + 1, (n + 7) // 8))

    ents += chunks(CAVE1, c1, lambda i, n: "S4a cave 0x4F2650: imul esi,esi,0x9E [%d/%d]" % (i // 8 + 1, (n + 7) // 8))
    ents += chunks(CAVE2, c2, lambda i, n: "S4a cave 0x4F2670: imul eax,eax,0x9E [%d/%d]" % (i // 8 + 1, (n + 7) // 8))
    ents += chunks(CAVE_MAP, cm, lambda i, n: "S4a cave 0x4F2680: mapa krajobrazu 0..126, tagi>=2 [%d/%d]" % (i // 8 + 1, (n + 7) // 8))
    return ents


def fmt_entry(e):
    b = list(e["bytes"]) + [0] * (8 - len(e["bytes"]))
    bs = ", ".join("0x%02X" % x for x in b[:8])
    return '    { 0x%07X, 0, %d, { %s }, "%s" },' % (
        e["va"] - BASE, e["size"], bs, e["desc"])


def block_stride():
    ents = build_entries()
    stride = [e for e in ents if "stride rekordu stosu" in e["desc"]
              or "pula stosow 0x25E40" in e["desc"]
              or "memset spisu dobr" in e["desc"]]
    lines = []
    lines.append("    /* ==== S4a 2026-12-13: REKORD STOSOW 0x184 -> 0x278 (spis dobr 66 -> 127) ====")
    lines.append("       Rekord puli 0x512750: naglowek 0x7C + spis dobr. Po 17.11 spis mial")
    lines.append("       67 dwordow (0x10C, rekord 0x188) - dobro 66 dzialalo, 67+ nie.")
    lines.append("       Teraz: spis 127 dwordow (good 0..126), rekord 0x278,")
    lines.append("       pula 400 x 0x278 = 0x62800, memset calego rekordu 0x278,")
    lines.append("       memset spisu 0x1FC. Dwa miejsca licza stride w DWORDACH")
    lines.append("       (0x41BC35, 0x41BCB0): imm8 nie miesci 0x9E (158), wiec")
    lines.append("       patch E9 + code cave (0x4F2650 / 0x4F2670) - patrz sekcja nizej.")
    lines.append("       Dowody: .ai/docs/RE-2026-11-16-CENSUS-DOBR.md,")
    lines.append("               .ai/docs/PROPOZYCJA-2026-11-17-STRIDE-0x188.md (lista 75 miejsc). */")
    for e in sorted(stride, key=lambda x: x["va"]):
        lines.append(fmt_entry(e))
    return lines


def block_frame():
    ents = build_entries()
    frame = [e for e in ents if e["va"] in (0x430FDF, 0x4310D1, 0x431120, 0x431185, 0x4311B0, 0x452C3C)]
    lines = []
    lines.append("    /* --- STOSY PRZY BUDYNKACH: ramka konstruktora f430FDA (2026-11-10, S4a 2026-12-13) ---")
    lines.append("       f430FDA (posadowienie budynku) trzyma na stosie tablice ilosci dobr:")
    lines.append("       `sub esp`, 3 x `lea ...(%ebp)` i petla drop. Po 17.11 bylo 67 slotow")
    lines.append("       (0x10C, petla 0x43); S4a robi 127 slotow (0x1FC, petla 0x7F = 0..126).")
    lines.append("       `FUN_00452C34` (array[good] += walencja) zeruje te tablice - memset")
    lines.append("       musi rosnac razem z ramka, inaczej dobro 67+ pisze poza tablica.")
    lines.append("       Wpis 0x311B0 z sekcji WEGIEL 66 (0x43) jest tu nadpisany na 0x7F. */")
    for e in sorted(frame, key=lambda x: x["va"]):
        lines.append(fmt_entry(e))
    return lines


def block_caves():
    ents = build_entries()
    used = set()
    for e in ents:
        if "cave" in e["desc"] or "skok do cave" in e["desc"] or "petla mapy" in e["desc"]:
            used.add(id(e))
    sel = [e for e in ents if id(e) in used]
    lines = []
    lines.append("")
    lines.append("    /* ==== S4a 2026-12-13: CODE CAVE (0x9E nie miesci sie w imm8) + MAPA KRAJOBRAZU ====")
    lines.append("       (1) 0x41BC35 / 0x41BCB0 licza stride rekordu stosow w dwordach")
    lines.append("           (imul r,r,0x61 = 0x184/4). Nowy stride 0x278 = 0x9E dwordow,")
    lines.append("           a imm8 ma znak - dlatego E9 do cave w .text (0x4F2650/0x4F2670),")
    lines.append("           ktora wykonuje imul z imm32 i wraca w srodek oryginalnego kodu.")
    lines.append("       (2) Petla mapy krajobrazu `0x412B98` (map[landscapetype] = indeks")
    lines.append("           rekordu goodtype) konczyla na rekordzie 55. Cave 0x4F2680 robi")
    lines.append("           0..126, ale POMIJA tagi 0 i 1 (decyzja uzytkownika 13.12.2026):")
    lines.append("           zostawia map[0] i map[1] jak dzis (typ `void`), a dodaje tagi >= 2.")
    lines.append("           Wymaga unikalnych landscapetype w danych: 56->89, 64->90, 67->91")
    lines.append("           (bez tego: map[80]=textile/cadaver_meat, map[85]=saltpeter/chest,")
    lines.append("           map[7]=tar i drewno przestaje dzialac).")
    lines.append("       Weryfikacja bajt-po-bajcie: `python .ai\\scripts\\gen_phase2_s4a.py --verify`. */")
    for e in sel:
        lines.append(fmt_entry(e))
    return lines


ENTRY_RE = re.compile(r"^\s*\{\s*0x([0-9A-Fa-f]+)\s*,\s*(\d+)\s*,\s*(\d+)")


def read_table():
    # latin-1 jest bijekcja bajt<->znak: plik zostaje bajt w bajt, niezaleznie
    # od tego, czy komentarze sa w UTF-8 czy cp1250 (pliki .h w repo = UTF-8/LF).
    raw = TABLE.read_bytes()
    nl = "\r\n" if b"\r\n" in raw else "\n"
    return raw.decode("latin-1"), nl


def find_one(lines, marker, what):
    hits = [i for i, ln in enumerate(lines) if marker in ln]
    if len(hits) != 1:
        raise SystemExit("BLAD: marker %s (%s) wystapil %d razy" % (marker, what, len(hits)))
    return hits[0]


def find_va(lines, va):
    """Linia wpisu EtapC, ktorego adres docelowy (ImageBase + rva + off) = va."""
    hits = []
    for i, ln in enumerate(lines):
        m = ENTRY_RE.match(ln)
        if m and BASE + int(m.group(1), 16) + int(m.group(2)) == va:
            hits.append(i)
    if len(hits) != 1:
        raise SystemExit("BLAD: wpis @%07X wystapil %d razy" % (va, len(hits)))
    return hits[0]


def cmd_verify():
    exe = EXE.read_bytes()
    ok = True
    print("== 1. oryginalne bajty w CN.PLMOD.exe ==")
    checked = 0
    for va, size, orig, new, kind in SITES + [(v, s, o, n, "frame") for v, s, o, n, _ in FRAME]:
        off = va - BASE
        got = exe[off:off + size].hex()
        if got != orig:
            print("  MISMATCH @%07X: jest %s, oczekiwano %s (%s)" % (va, got, orig, kind))
            ok = False
        checked += 1
    print("  sprawdzono %d miejsc, rozbieznosci: %d" % (checked, 0 if ok else 1))

    print("== 2. miejsca pod patch E9 (oryginalne instrukcje) ==")
    for va, ln, want, what in (
            (SITE1, SITE1_LEN, "6bf6610377048364b07c00", "imul esi,esi,0x61 + add + andl"),
            (SITE2, SITE2_LEN, "6bc0618d4e04", "imul eax,eax,0x61 + lea"),
            (MAP_LOOP, MAP_LOOP_LEN, "8b10890c95600c510041" "05d0000000" "83f9377eec",
             "petla map[tag] = good, cmp $0x37")):
        got = exe[va - BASE: va - BASE + ln].hex()
        if got != want:
            print("  MISMATCH @%07X: jest %s, oczekiwano %s (%s)" % (va, got, want, what))
            ok = False
        else:
            print("  OK @%07X  %s" % (va, what))

    print("== 3. code cave: wolne miejsce (zero) i brak kolizji z tabela ==")
    c1, c2, cm = build_caves()
    for cave, data in ((CAVE1, c1), (CAVE2, c2), (CAVE_MAP, cm)):
        got = exe[cave - BASE: cave - BASE + len(data)]
        if got.strip(b"\x00"):
            print("  UWAGA @%07X: w pliku nie ma zer: %s" % (cave, got.hex()))
        else:
            print("  OK @%07X  %d B, w pliku zera" % (cave, len(data)))
    text, _ = read_table()
    ents = [l for l in text.splitlines() if re.match(r"^\s*\{\s*0x", l)]
    ranges = []
    for ln in ents:
        m = re.match(r"^\s*\{\s*0x([0-9A-Fa-f]+)\s*,\s*(\d+)\s*,\s*(\d+)", ln)
        if not m:
            continue
        va = BASE + int(m.group(1), 16) + int(m.group(2))
        ranges.append((va, va + int(m.group(3))))
    for cave, data in ((CAVE1, c1), (CAVE2, c2), (CAVE_MAP, cm)):
        for a, b in ranges:
            if a >= cave and b <= cave + len(data):
                continue  # to sa wlasne wpisy tej cave (po --write)
            if a < cave + len(data) and cave < b:
                print("  KOLIZJA: wpis @%07X..%07X nachodzi na cave @%07X" % (a, b, cave))
                ok = False
    print("  sprawdzono %d wpisow tabeli" % len(ranges))

    print("== 4. generowane wpisy ==")
    allents = build_entries()
    print("  wpisow S4a: %d" % len(allents))
    for e in allents[:3] + allents[-4:]:
        print("   ", fmt_entry(e).strip())
    print()
    print("WYNIK:", "OK" if ok else "BLEDY")
    return 0 if ok else 1


def cmd_write():
    text, nl = read_table()
    lines = text.split(nl)
    fs = find_one(lines, MARK_FRAME, "poczatek ramki")
    fe = find_va(lines, FRAME_END_VA)
    ss = find_one(lines, MARK_STRIDE, "poczatek stride")
    se = find_va(lines, STRIDE_END_VA)
    assert fs < fe < ss < se, (fs, fe, ss, se)
    # stara sekcja cave (przy powtornym uruchomieniu) - usun ja razem z blokiem
    cave_sel = [i for i, ln in enumerate(lines)
                if "S4a cave" in ln or "skok do cave" in ln or "S4a: petla mapy" in ln]
    ce = max(cave_sel) if cave_sel else se
    if ce > se:
        for i in range(se + 1, ce + 1):
            ln = lines[i]
            if ENTRY_RE.match(ln):
                if not ("S4a cave" in ln or "skok do cave" in ln or "S4a: petla mapy" in ln):
                    raise SystemExit("BLAD: wpis @linii %d nie nalezy do sekcji cave" % (i + 1))
    bs = block_stride()
    new = (lines[:fs] + block_frame() + lines[fe + 1:ss]
           + bs + block_caves() + lines[ce + 1:])
    TABLE.write_bytes(nl.join(new).encode("latin-1"))
    print("zapisano %s: %d -> %d linii" % (TABLE, len(lines), len(new)))
    n_old = sum(1 for l in lines[ss:se + 1] if re.match(r"^\s*\{\s*0x", l))
    n_new = sum(1 for l in new if re.match(r"^\s*\{\s*0x", l))
    print("wpisow w tabeli: %d -> %d" % (
        sum(1 for l in lines if re.match(r"^\s*\{\s*0x", l)), n_new))
    print("stary blok stride: %d wpisow" % n_old)


if __name__ == "__main__":
    if "--write" in sys.argv:
        cmd_write()
    else:
        sys.exit(cmd_verify())
