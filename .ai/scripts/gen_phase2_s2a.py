"""Phase 2 / S2a - panel handlu: dobra 56..66 (revmap vehicletype jako mapa bajtowa).

CEL
    Panel handlu (FUN_004AA3D8) buduje 7 zakladek z:
      * statycznej tabeli kandydatow DAT_004F6590 (7 grup x 14 dwordow),
      * petli "extra" 1..55 (0x4AA4A9) i listy "zaladowane" 1..55 (0x4AA543).
    Filtr obu petli to flaga `vehicletype+0x2C+good` ustawiana przez parser
    `logicgood` (FUN_00414DE0). Parser przyjmuje tylko good 1..55 i zapisuje
    slot do revmap jako DWORD (`vt+0x78+good*4`, 66 wpisow, init -1).

    S2a robi z revmap MAPE BAJTOWA 127 wpisow (wzorzec S1 w house_type):
      - init: push 0x42 -> 0x7F i rep stosd -> rep stosb (127 x 0xFF),
      - parser: limit good <= 66 (cmp 0x37 -> 0x42), zapis slotu bajtowy,
      - jedyny czytelnik (FUN_0044B9BD): movsx bajtu zamiast mov dword,
      - dwa fallbacki dobr 18..23 czytaja teraz revmap[16]/[17] jako bajty,
      - panel: obie petle 1..55 -> 1..66,
      - 11 dwordow w statycznej tabeli (dobra 56..66 w zakladkach).

DOWODY (disasm CN.PLMOD.exe, .ai/tmp/s4a/*)
    0x414F19  6A 42              push 0x42 (66 dwordow revmap)
    0x414F24  F3 AB              rep stosd (0xFFFFFFFF)
    0x415149  83 F8 37           cmp eax,0x37 (good <= 55)
    0x41515A  89 4C 86 78        mov [esi+eax*4+0x78],ecx
    0x44B9C2  8B 4C 24 04        mov ecx,[esp+4]
    0x44B9C6  8B 54 88 78        mov edx,[eax+ecx*4+0x78]   (4 B, disp8!)
    0x44B9CA  83 FA FF           cmp edx,-1
    0x44B9E8  8B 80 BC 00 00 00  mov eax,[eax+0xBC]  (fallback good 0x14)
    0x44B9F0  8B 80 B8 00 00 00  mov eax,[eax+0xB8]  (fallback 0x12/13/15/16)
    0x4AA4AD  83 FF 37           cmp edi,0x37 (petla extra <= 55)
    0x4AA58D  83 FE 37           cmp esi,0x37 (lista zaladowane <= 55)
    Skan 4836 funkcji: jedyny czytelnik revmap to 0x44B9BD
    (`.ai/tmp/s4a/scan_vt_revmap_sites.py`).
    Pola 0x64..0x6F rekordu vehicletype (flagi good 56..67) sa wolne -
    zero funkcji uzywajacych rekordu pojazdu siega do 0x64..0x72
    (`.ai/tmp/s4a/scan_vt_record_gap.py`).

CODE CAVE (0x4F26A0)
    `mov edx,[eax+ecx*4+0x78]` to 4 bajty, a `movsx edx,byte [eax+ecx+0x78]`
    to 5 bajtow - nie miesci sie na miejscu. Patch E9 (8 B: mov ecx,[esp+4]
    + mov edx) skacze do cave 0x4F26A0, ktory odtwarza obie instrukcje i wraca
    pod 0x44B9CA. Trampolina MinHook kopiuje tylko 5 B `call 0x4374f0`
    i wraca pod 0x44B9C2, wiec skok do cave jest wykonywany.

WERYFIKACJA
    python .ai\\scripts\\gen_phase2_s2a.py --verify   # tylko sprawdzenia
    python .ai\\scripts\\gen_phase2_s2a.py --write    # przepisz patches_ext.h
"""
import re
import struct
import sys
from pathlib import Path

BASE = 0x400000
EXE = Path("CN.PLMOD.exe")
TABLE = Path("etapa_gen/patches_ext.h")

MARK_BEGIN = "/* === PHASE2-S2a === */"
MARK_END = "/* === KONIEC PHASE2-S2a === */"

# --- miejsca kodowe (bez E9): (VA, rozmiar, oryginal, nowe, opis) -----------
SITES = [
    (0x0414F19, 2, "6a42", "6a7f",
     "S2a: parser revmap init 0x42 -> 0x7F (127 wpisow)"),
    (0x0414F24, 2, "f3ab", "f3aa",
     "S2a: parser revmap init rep stosd -> rep stosb (mapa bajtowa)"),
    (0x041514B, 1, "37", "7E",
     "S2a+S2-1: parser logicgood przyjmuje good <= 126"),
    (0x041515A, 4, "894c8678", "884c0678",
     "S2a: parser logicgood zapis slotu dword -> bajt"),
    (0x044B9E8, 6, "8b80bc000000", "0fbe40899090",
     "S2a: fallback good 0x14 -> revmap[17] (+0x89)"),
    (0x044B9F0, 6, "8b80b8000000", "0fbe40889090",
     "S2a: fallback good 0x12/13/15/16 -> revmap[16] (+0x88)"),
    (0x04AA4AD, 1, "37", "7E",
     "S2a+S2-1: panel handlu petla 'extra' good <= 126"),
    (0x04AA58D, 1, "37", "7E",
     "S2a+S2-1: panel handlu lista 'zaladowane' good <= 126"),
]

# --- patch E9 + code cave dla czytnika revmap ------------------------------
JUMP_SITE = 0x044B9C2     # 8 B: mov ecx,[esp+4] / mov edx,[eax+ecx*4+0x78]
JUMP_LEN = 8
JUMP_ORIG = "8b4c24048b548878"
JUMP_NEXT = 0x044B9CA
CAVE = 0x04F26A0
# mov ecx,[esp+4] / movsx edx,byte [eax+ecx+0x78] / jmp 0x44B9CA
CAVE_BODY = "8b4c24040fbe540878"

# --- statyczna tabela kandydatow DAT_004F6590 (grupa, indeks, dobro) --------
# Wolne sloty po 2026-12-16: g1:13, g2:7..13, g3:8..13, g4:10..13,
# g5:11..13, g6:6..13 (grupa 0 jest nadpisywana lista "zaladowane").
# Przypisanie wg nazw z goods.ini (56 Zdobycz, 57 Owca, 58 Wol, 59 Wozek
# reczny, 60 Zaprzeg, 61 Drakkar, 62 Karvi, 63 Katapulta, 64 Skrzynia,
# 65 Wszystko, 66 Wegiel); kategorie sa kosmetyczne.
TABLE_SITES = [
    (1, 13, 57),   # Owca        -> zakladka 1
    (3, 8, 66),    # Wegiel      -> zakladka 3
    (3, 9, 58),    # Wol         -> zakladka 3
    (4, 10, 61),   # Drakkar     -> zakladka 4
    (4, 11, 62),   # Karvi
    (4, 12, 63),   # Katapulta
    (4, 13, 56),   # Zdobycz
    (5, 11, 59),   # Wozek reczny -> zakladka 5
    (5, 12, 60),   # Zaprzeg
    (6, 6, 64),    # Skrzynia     -> zakladka 6
    (6, 7, 65),    # Wszystko
]
TABLE_VA = 0x04F6590
TABLE_STRIDE = 14
GOODS = list(range(56, 67))   # 56..66

ENTRY_RE = re.compile(r"^\s*\{\s*0x([0-9A-Fa-f]+)\s*,\s*(\d+)\s*,\s*(\d+)")


def hexb(s):
    return bytes.fromhex(s)


def rel32(src_next, dst):
    return (dst - src_next) & 0xFFFFFFFF


def patch_jmp(src, dst, length):
    b = b"\xE9" + rel32(src + 5, dst).to_bytes(4, "little")
    assert len(b) <= length
    return b + b"\x90" * (length - len(b))


def build_cave():
    body = hexb(CAVE_BODY)
    jmp = b"\xE9" + rel32(CAVE + len(body) + 5, JUMP_NEXT).to_bytes(4, "little")
    data = body + jmp
    assert len(data) == 14, len(data)
    return data


def table_va(group, index):
    return TABLE_VA + (group * TABLE_STRIDE + index) * 4


def build_entries():
    """Wpisy EtapC: kod, E9+cave, 11 dwordow tabeli."""
    ents = []
    for va, size, orig, new, desc in SITES:
        data = hexb(new)
        assert len(data) == size, (va, len(data), size)
        ents.append((va, data, desc))

    jmp = patch_jmp(JUMP_SITE, CAVE, JUMP_LEN)
    ents.append((JUMP_SITE, jmp,
                 "S2a: skok do cave (odczyt revmap movsx bajt) @%07X" % JUMP_SITE))
    cave = build_cave()
    # cave w porcjach po 8 B
    for i in range(0, len(cave), 8):
        part = cave[i:i + 8]
        ents.append((CAVE + i, part,
                     "S2a cave 0x4F26A0: mov ecx,[esp+4]; movsx edx,byte [eax+ecx+0x78] [%d/%d]"
                     % (i // 8 + 1, (len(cave) + 7) // 8)))

    for group, index, good in TABLE_SITES:
        va = table_va(group, index)
        ents.append((va, good.to_bytes(4, "little"),
                     "S2a: tabela handlu g%d[%d] = dobro %d" % (group, index, good)))
    return ents


def fmt_entry(va, data, desc):
    b = list(data) + [0] * (8 - len(data))
    bs = ", ".join("0x%02X" % x for x in b[:8])
    return '    { 0x%07X, 0, %d, { %s }, "%s" },' % (
        va - BASE, len(data), bs, desc)


def block_lines():
    lines = []
    lines.append("    " + MARK_BEGIN)
    lines.append("    /* S2a 2026-12-18: PANEL HANDLU - DOBRA 56..66")
    lines.append("       revmap vehicletype (+0x78) staje sie mapa BAJTOWA 127 wpisow")
    lines.append("       (wzorzec S1 w house_type): init 0x7F x 0xFF (rep stosb),")
    lines.append("       parser logicgood przyjmuje good <= 66 i zapisuje slot bajtem,")
    lines.append("       jedyny czytelnik FUN_0044B9BD czyta movsx (0xFF = -1),")
    lines.append("       fallbacki dobr 18..23 -> revmap[16]/[17] (+0x88/+0x89),")
    lines.append("       obie petle panelu 1..55 -> 1..66 oraz 11 dwordow w tabeli")
    lines.append("       kandydatow 0x4F6590. Flagi good 56..66 trafiaja w wolne")
    lines.append("       bajty rekordu 0x64..0x6E (skan: zero uzyc 0x64..0x72).")
    lines.append("       Czytnik revmap: `mov edx,[eax+ecx*4+0x78]` to 4 bajty, a movsx")
    lines.append("       bajtu 5 B -> patch E9 @0x44B9C2 + code cave 0x4F26A0.")
    lines.append("       Dowody: .ai/tmp/s4a/scan_vt_revmap_sites.py,")
    lines.append("               .ai/tmp/s4a/scan_vt_record_gap.py, s2a_bytes.py. */")
    for va, data, desc in build_entries():
        lines.append(fmt_entry(va, data, desc))
    lines.append("    " + MARK_END)
    return lines


def read_table():
    raw = TABLE.read_bytes()
    nl = "\r\n" if b"\r\n" in raw else "\n"
    return raw.decode("latin-1"), nl


def patch_ranges(text):
    out = []
    for ln in text.splitlines():
        m = ENTRY_RE.match(ln)
        if m:
            va = BASE + int(m.group(1), 16) + int(m.group(2))
            out.append((va, va + int(m.group(3))))
    return out


def cmd_verify():
    exe = EXE.read_bytes()
    ok = True

    print("== 1. oryginalne bajty w CN.PLMOD.exe ==")
    for va, size, orig, new, desc in SITES:
        got = exe[va - BASE: va - BASE + size].hex()
        if got != orig:
            print("  MISMATCH @%07X: jest %s, oczekiwano %s (%s)"
                  % (va, got, orig, desc))
            ok = False
    got = exe[JUMP_SITE - BASE: JUMP_SITE - BASE + JUMP_LEN].hex()
    if got != JUMP_ORIG:
        print("  MISMATCH @%07X: jest %s, oczekiwano %s (skok do cave)"
              % (JUMP_SITE, got, JUMP_ORIG))
        ok = False
    print("  sprawdzono %d miejsc kodu + skok do cave" % len(SITES))

    print("== 2. code cave 0x%X: wolne miejsce w pliku ==" % CAVE)
    cave = build_cave()
    raw = exe[CAVE - BASE: CAVE - BASE + len(cave)]
    if raw.strip(b"\x00"):
        print("  UWAGA: w pliku nie ma zer: %s" % raw.hex())
    else:
        print("  OK: %d B zer w pliku" % len(cave))

    print("== 3. tabela kandydatow 0x4F6590: wolne sloty ==")
    for group, index, good in TABLE_SITES:
        va = table_va(group, index)
        cur = struct.unpack_from("<I", exe, va - BASE)[0]
        if cur != 0:
            print("  MISMATCH g%d[%d] @%07X: jest %d, oczekiwano 0"
                  % (group, index, va, cur))
            ok = False
    print("  sprawdzono %d slotow tabeli" % len(TABLE_SITES))

    print("== 4. dobra 56..66: dokladnie raz w tabeli ==")
    assign = sorted(good for _, _, good in TABLE_SITES)
    if assign != GOODS:
        print("  BLAD: przypisane dobra %s != %s" % (assign, GOODS))
        ok = False
    else:
        print("  OK: %d dobr, bez duplikatow" % len(assign))

    print("== 5. brak kolizji z istniejacymi wpisami patches_ext.h ==")
    text, _ = read_table()
    # pomijamy wlasny blok S2a (po --write jest juz w tabeli)
    in_s2a = False
    others = []
    for ln in text.splitlines():
        if MARK_BEGIN in ln:
            in_s2a = True
        if not in_s2a:
            others.append(ln)
        if MARK_END in ln:
            in_s2a = False
    ranges = patch_ranges("\n".join(others))
    for va, data, desc in build_entries():
        for a, b in ranges:
            if a < va + len(data) and va < b:
                print("  KOLIZJA @%07X z wpisem %07X..%07X (%s)"
                      % (va, a, b, desc))
                ok = False
    print("  sprawdzono %d wpisow tabeli" % len(ranges))

    print("== 6. generowane wpisy ==")
    allents = build_entries()
    print("  wpisow S2a: %d" % len(allents))
    for va, data, desc in allents[:2] + allents[4:6] + allents[-2:]:
        print("   ", fmt_entry(va, data, desc).strip())
    print()
    print("WYNIK:", "OK" if ok else "BLEDY")
    return 0 if ok else 1


def cmd_write():
    text, nl = read_table()
    lines = text.split(nl)

    # usun poprzednia wersje bloku S2a (idempotencja)
    begin = [i for i, ln in enumerate(lines) if MARK_BEGIN in ln]
    end = [i for i, ln in enumerate(lines) if MARK_END in ln]
    if begin and end and begin[0] < end[0]:
        lines = lines[:begin[0]] + lines[end[0] + 1:]
    elif begin or end:
        raise SystemExit("BLAD: niekompletny blok S2a w patches_ext.h")

    # wstaw przed ostatnim `};` (koniec tablicy PATCHES)
    pc = [i for i, ln in enumerate(lines) if ln.startswith("#define PATCH_COUNT")]
    if len(pc) != 1:
        raise SystemExit("BLAD: #define PATCH_COUNT wystapil %d razy" % len(pc))
    closes = [i for i in range(pc[0]) if lines[i].startswith("};")]
    if not closes:
        raise SystemExit("BLAD: brak `};` przed PATCH_COUNT")
    at = closes[-1]          # przed zamknieciem tablicy PATCHES

    new = lines[:at] + block_lines() + lines[at:]
    TABLE.write_bytes(nl.join(new).encode("latin-1"))
    n_old = sum(1 for l in lines if re.match(r"^\s*\{\s*0x", l))
    n_new = sum(1 for l in new if re.match(r"^\s*\{\s*0x", l))
    print("zapisano %s: %d -> %d linii" % (TABLE, len(lines), len(new)))
    print("wpisow w tabeli: %d -> %d" % (n_old, n_new))


if __name__ == "__main__":
    if "--write" in sys.argv:
        cmd_write()
    else:
        sys.exit(cmd_verify())
