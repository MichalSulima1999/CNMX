"""Phase 2 / S2-1 - warstwa vehicletype: flagi logicgood dla dobr 67..126.

CEL (PLAN-2026-12-19-S2-PROJEKCJA.md §4a, decyzja S2-0 = opcja B)
    Parser `logicgood` (FUN_00414DE0) po S2a przyjmuje good 1..66 i pisze flage
    `vt+0x2C+good` (bajty 0x2D..0x6E). Dla dobr 67..126 conventionalne miejsce
    na flage jest zajete: +0x70..+0x77 to `stockvector` (ZYWE pole INI `stsv`,
    potwierdzone w parserze: puVar5[0x1C]/[0x1D]) i revmap 0x78..0xF6 (S2a).
    Martwa strefa po S2a: +0xF7..+0x17F (137 B; dawny revmap DWORD-owy).
    Formuła S2-1:  flag(good) = good <= 66 ? vt[0x2C+good] : vt[0xB4+good]
    (dla 67..126: +0xF7..+0x132, 60 B - mieści się w martwej strefie).

    Trzy miejsca w EXE to DOKŁADNIE 5 B (zmieści się E9 jmp rel32 -> cave):
      0x415152  C6 44 30 2C 01  mov BYTE [eax+esi+0x2C],1   (zapis flagi, parser)
      0x4AA454  80 7C 38 2C 00  cmp BYTE [eax+edi+0x2C],0   (odczyt, petla extra)
      0x4AA569  80 7C 30 2C 00  cmp BYTE [eax+esi+0x2C],0   (odczyt, petla zaladowane)
    Trzy range-imm to EDYCJE istniejacych wpisow S2a (precedens S3-B2):
      0x0001514B / 0x000AA4AD / 0x000AA58D:  0x42 -> 0x7E  (1..126)

    Cave'y od 0x4F26B0 (S2a zajete 0x4F26A0..0x4F26AD; .text zera do 0x4F3000):
      A @0x4F26B0 (powrot 0x415157): cmp eax,0x42 / jle old /
        mov byte[esi+eax+0xB4],1 / jmp cont / old: mov byte[esi+eax+0x2C],1 /
        cont: jmp 0x415157
      B @0x4F26D0 (powrot 0x4AA459): cmp edi,0x42 / jle old /
        cmp byte[eax+edi+0xB4],0 / jmp done / old: cmp byte[eax+edi+0x2C],0 /
        done: jmp 0x4AA459   (ZF dla `je 0x4AA459`)
      C @0x4F26F0 (powrot 0x4AA56E): analogicznie z esi (ZF dla `je 0x4AA56E`)

    Strona haka (cnmod_hook, osobno): hook_slot_44b9bd czyta flage z tego samego
    rozgalezienia (56..66 -> 0x2C+good; 67..126 -> 0xB4+good).

    Kamien milowy: dobra 67..70 dostaja sloty 60..63 (licznik logicgood 64 <= 66)
    i mieszczą się w istniejących tablicach kontenera 66 B - S2-1 jest calkowicie
    testowalny bez zmiany stride'u instancji (S2-2 odblokowuje dobra 73+).

WERYFIKACJA
    python .ai\\scripts\\gen_phase2_s2_1.py --verify   # tylko sprawdzenia
    python .ai\\scripts\\gen_phase2_s2_1.py --write    # edytuje imm + dopisuje blok

UWAGA: po --write zaktualizowany zostaje rowniez gen_phase2_s2a.py (SITES:
0x42->0x7E dla trzech imm), zeby jego --write nie cofnal zmian (robione recznie,
spisane w handoffie S2-1).
"""
import re
import struct
import sys
from pathlib import Path

BASE = 0x400000
EXE = Path("CN.PLMOD.exe")
TABLE = Path("etapa_gen/patches_ext.h")

MARK_BEGIN = "/* === PHASE2-S2-1 === */"
MARK_END = "/* === KONIEC PHASE2-S2-1 === */"

# --- skoki E9 (5 B): (VA, orig_hex, cave, opis) -------------------------------
JMP_SITES = [
    (0x0415152, "c644302c01", 0x04F26B0,
     "S2-1: parser logicgood zapis flagi - rozgalezienie 0x2C (<=66) / 0xB4 (67..126)"),
    (0x04AA454, "807c382c00", 0x04F26D0,
     "S2-1: panel 'extra' odczyt flagi - rozgalezienie 0x2C/0xB4 (ZF dla je)"),
    (0x04AA569, "807c302c00", 0x04F26F0,
     "S2-1: panel 'zaladowane' odczyt flagi - rozgalezienie 0x2C/0xB4 (ZF dla je)"),
]

# --- edycje imm w ISTNIEJACYCH wpisach S2a: (RVA, old_val, new_val, new_desc) --
IMM_EDITS = [
    (0x0001514B, 0x42, 0x7E,
     "S2a+S2-1: parser logicgood przyjmuje good <= 126"),
    (0x000AA4AD, 0x42, 0x7E,
     "S2a+S2-1: panel handlu petla 'extra' good <= 126"),
    (0x000AA58D, 0x42, 0x7E,
     "S2a+S2-1: panel handlu lista 'zaladowane' good <= 126"),
]

# --- cave'y: (VA, powrot_VA, body_hex) ----------------------------------------
# A: parser write  (eax=good, esi=vt)
CAVE_A = (0x04F26B0, 0x0415157,
          # cmp eax,0x42 ; jle +10 ; mov byte[esi+eax+0xB4],1 ; jmp +5 ;
          # old: mov byte[esi+eax+0x2C],1 ; cont: jmp powrot
          "83f842" "7e0a" "c68406" "b4000000" "01" "eb05" "c64406" "2c" "01")
# B: extra read   (eax=vt, edi=good)
CAVE_B = (0x04F26D0, 0x04AA459,
          "83ff42" "7e0a" "80bc38" "b4000000" "00" "eb05" "807c38" "2c" "00")
# C: zaladowane read (eax=vt, esi=good)
CAVE_C = (0x04F26F0, 0x04AA56E,
          "83fe42" "7e0a" "80bc30" "b4000000" "00" "eb05" "807c30" "2c" "00")
CAVES = [CAVE_A, CAVE_B, CAVE_C]

# layout bajtowy w ciele (do obliczenia skoków wewn.):
#  +0: cmp r,0x42 (3) | +3: jle old (2, disp=10) | +5: mov/cmp nowa flaga (8)
#  +13: jmp cont (2, disp=5) | +15: old (5) | +20: jmp powrot (5) => 25 B
CAVE_LEN = 25

ENTRY_RE = re.compile(r"^(\s*\{\s*0x([0-9A-Fa-f]+)\s*,\s*(\d+)\s*,\s*)(\d+)(\s*,\s*\{)([^}]*)(\}\s*,\s*)\"([^\"]*)\"(\s*\}\,?)")


def rel32(src_next, dst):
    v = dst - src_next
    assert -0x80000000 <= v < 0x80000000, v
    return v & 0xFFFFFFFF


def build_cave(cave_va, ret_va, body_prefix_hex):
    """Buduje 25-B cave: prefiks + obliczone skoki wewnetrzne + E9 powrot."""
    body = bytes.fromhex(body_prefix_hex)
    assert len(body) == 20, len(body)   # 3+2+8+2+5 = 20 (bez E9 powrotu)
    # weryfikacja rozkladow: cmp(3) jle(2) mov/cmp(8) jmp(2) old(5)
    assert body[0:3][0] == 0x83, "cmp r8 imm8"
    assert body[3] == 0x7E and body[4] == 0x0A, "jle +10 -> old @+15"
    assert body[13] == 0xEB and body[14] == 0x05, "jmp +5 -> cont @+20"
    tail = b"\xE9" + rel32(cave_va + CAVE_LEN, ret_va).to_bytes(4, "little")
    data = body + tail
    assert len(data) == CAVE_LEN, len(data)
    return data


def build_entries():
    ents = []
    for va, orig, cave_va, desc in JMP_SITES:
        jmp = b"\xE9" + rel32(va + 5, cave_va).to_bytes(4, "little")
        ents.append((va, jmp, desc))
    for cave_va, ret_va, body in CAVES:
        data = build_cave(cave_va, ret_va, body)
        # porcjami po 8 B (format bytes[8])
        for i in range(0, len(data), 8):
            part = data[i:i + 8]
            ents.append((cave_va + i, part,
                         "S2-1 cave 0x%X (c.d. %d/%d)" %
                         (cave_va, i // 8 + 1, (len(data) + 7) // 8)))
    return ents


def fmt_entry(va, data, desc):
    b = list(data) + [0] * (8 - len(data))
    bs = ", ".join("0x%02X" % x for x in b[:8])
    return '    { 0x%07X, 0, %d, { %s }, "%s" },' % (
        va - BASE, len(data), bs, desc)


def block_lines():
    lines = ["    " + MARK_BEGIN]
    # konwencja patches_ext.h: plik zapisywany jako latin-1, wiec opisy tylko ASCII
    lines.append("    /* S2-1 2026-12-19: FLAGI logicgood 67..126 w martwej strefie vt")
    lines.append("       +0xF7..+0x132 (formule 0xB4+good); +0x70..+0x77 = stockvector")
    lines.append("       (ZYWE - parser stsv), wiec flagi nie moga tam rec. Trzy miejsca")
    lines.append("       5-B (zapis 0x415152, odczyty 0x4AA454/0x4AA569) -> E9 do cave'ow")
    lines.append("       0x4F26B0/D0/F0 (25 B kazdy, rozgalezienie good<=66 ? 0x2C+g : 0xB4+g).")
    lines.append("       Range-imm 0x41514B/0x4AA4AD/0x4AA58D: 0x42->0x7E (edycja wpisow S2a).")
    lines.append("       Dowody: PLAN-2026-12-19-S2-PROJEKCJA.md §4a, parser FUN_00414DE0. */")
    for va, data, desc in build_entries():
        lines.append(fmt_entry(va, data, desc))
    lines.append("    " + MARK_END)
    for ln in lines:
        ln.encode("latin-1")   # twardy warunek konwencji (zapis latin-1)
    return lines


def read_table():
    raw = TABLE.read_bytes()
    nl = "\r\n" if b"\r\n" in raw else "\n"
    return raw.decode("latin-1"), nl


def patch_ranges(text, skip_block=None):
    out = []
    in_skip = False
    for ln in text.splitlines():
        if skip_block:
            if skip_block[0] in ln:
                in_skip = True
            if not in_skip:
                m = ENTRY_RE.match(ln)
                if m:
                    va = BASE + int(m.group(2), 16) + int(m.group(3))
                    out.append((va, va + int(m.group(4))))
            if skip_block[1] in ln:
                in_skip = False
        else:
            m = ENTRY_RE.match(ln)
            if m:
                va = BASE + int(m.group(2), 16) + int(m.group(3))
                out.append((va, va + int(m.group(4))))
    return out


def cmd_verify():
    exe = EXE.read_bytes()
    ok = True

    print("== 1. oryginalne bajty miejsc E9 w CN.PLMOD.exe ==")
    for va, orig, cave_va, desc in JMP_SITES:
        got = exe[va - BASE: va - BASE + 5].hex()
        if got != orig:
            print("  MISMATCH @%07X: jest %s, oczekiwano %s (%s)" % (va, got, orig, desc))
            ok = False
    print("  sprawdzono %d miejsc E9" % len(JMP_SITES))

    print("== 2. strefy cave'ow: zera w pliku ==")
    for cave_va, ret_va, body in CAVES:
        data = build_cave(cave_va, ret_va, body)
        raw = exe[cave_va - BASE: cave_va - BASE + len(data)]
        if raw.strip(b"\x00"):
            print("  UWAGA: 0x%X nie zera: %s" % (cave_va, raw.hex()))
            ok = False
        else:
            print("  OK: 0x%X..0x%X zera (%d B)" % (cave_va, cave_va + len(data) - 1, len(data)))
        # nie nachodza na siebie ani na S2a (0x4F26A0..0x4F26AD)
        if cave_va < 0x04F26AE:
            print("  BLAD: 0x%X nachodzi na S2a" % cave_va)
            ok = False

    print("== 3. rozklady skokow wewnetrznych cave'ow ==")
    for cave_va, ret_va, body in CAVES:
        data = build_cave(cave_va, ret_va, body)
        # jle @+3 -> +15 ; jmp @+13 -> +20 ; E9 @+20 -> ret
        assert data[4] == 0x0A and 15 - 5 == 10
        assert data[14] == 0x05 and 20 - 15 == 5
        jmp_ret = struct.unpack_from("<i", data, 21)[0]
        expect = ret_va - (cave_va + CAVE_LEN)
        if jmp_ret != expect:
            print("  BLAD: E9 powrot w ciele A: %d != %d" % (jmp_ret, expect))
            ok = False
        print("  OK: 0x%X: jle +10, jmp +5, E9 -> 0x%X" % (cave_va, ret_va))

    print("== 4. formuła flag: 67..126 -> 0xF7..0x132 w martwej strefie ==")
    lo, hi = 67 + 0xB4, 126 + 0xB4
    if not (0x00F7 <= lo and hi <= 0x017F):
        print("  BLAD: flagi 0x%X..0x%X poza martwa strefa 0xF7..0x17F" % (lo, hi))
        ok = False
    else:
        print("  OK: flagi 67..126 = +0x%X..+0x%X (strefa 0xF7..0x17F, 60/137 B)" % (lo, hi))
    # kolizje z sasiadami: stockvector 0x70..0x77, revmap 0x78..0xF6
    if lo <= 0xF6:
        print("  BLAD: flagi nachodza na revmap/stockvector")
        ok = False

    print("== 5. imm-edicje: wpisy S2a (przed --write: 0x42, po: 0x7E) ==")
    text, _ = read_table()
    lines = text.splitlines()
    for rva, old_v, new_v, new_desc in IMM_EDITS:
        hits_old = [i for i, ln in enumerate(lines)
                    if re.match(r"^\s*\{\s*0x%07X\s*,\s*0\s*,\s*1\s*,\s*\{\s*0x%02X\s*," % (rva, old_v), ln)]
        hits_new = [i for i, ln in enumerate(lines)
                    if re.match(r"^\s*\{\s*0x%07X\s*,\s*0\s*,\s*1\s*,\s*\{\s*0x%02X\s*," % (rva, new_v), ln)]
        if len(hits_old) == 1 and not hits_new:
            print("  OK (przed --write): RVA 0x%07X: 0x%02X -> docelowo 0x%02X" % (rva, old_v, new_v))
        elif len(hits_new) == 1 and not hits_old:
            print("  OK (po --write): RVA 0x%07X: juz 0x%02X" % (rva, new_v))
        else:
            print("  BLAD: RVA 0x%07X: stare=%d nowe=%d (oczekiwano dokladnie jednego stanu)"
                  % (rva, len(hits_old), len(hits_new)))
            ok = False

    print("== 6. kolizje nowych wpisow z cala tabela (poza wlasnym blokiem) ==")
    # imm-edicje NIE sa nowymi wpisami (edytowane w miejscu) i ich RVA
    # (0x1514B/0xAA4AD/0xAA58D) nie pokrywaja sie z nowymi (0x415152/0x4AA454/
    # 0x4AA569/cave) - wiec wystarczy standardowy skan kolizji bez wyjatkow.
    ranges_all = patch_ranges(text, skip_block=(MARK_BEGIN, MARK_END))
    n_new = 0
    for va, data, desc in build_entries():
        n_new += 1
        for a, b in ranges_all:
            if a < va + len(data) and va < b:
                print("  KOLIZJA @%07X z wpisem %07X..%07X (%s)" % (va, a, b, desc))
                ok = False
    print("  sprawdzono %d istniejacych wpisow vs %d nowych" % (len(ranges_all), n_new))

    print("== 7. generowane wpisy ==")
    allents = build_entries()
    print("  wpisow S2-1: %d (3 E9 + %d chunkow cave)" % (len(allents), len(allents) - 3))
    for va, data, desc in allents[:3]:
        print("   ", fmt_entry(va, data, desc).strip())
    print()
    print("WYNIK:", "OK" if ok else "BLEDY")
    return 0 if ok else 1


def cmd_write():
    text, nl = read_table()
    lines = text.split(nl)

    # usun poprzednia wersje bloku S2-1 (idempotencja)
    begin = [i for i, ln in enumerate(lines) if MARK_BEGIN in ln]
    end = [i for i, ln in enumerate(lines) if MARK_END in ln]
    if begin and end and begin[0] < end[0]:
        lines = lines[:begin[0]] + lines[end[0] + 1:]
    elif begin or end:
        raise SystemExit("BLAD: niekompletny blok S2-1 w patches_ext.h")

    # imm-edicje w wpisach S2a (na miejscu)
    for rva, old_v, new_v, new_desc in IMM_EDITS:
        pat = re.compile(r"^(\s*\{\s*0x%07X\s*,\s*0\s*,\s*1\s*,\s*\{\s*)0x%02X(\s*,.*?\}\s*,\s*)\"[^\"]*\"(\s*\}\,?)$" % (rva, old_v))
        done = 0
        for i, ln in enumerate(lines):
            m = pat.match(ln)
            if m:
                lines[i] = m.group(1) + "0x%02X" % new_v + m.group(2) + '"%s"' % new_desc + m.group(3)
                done += 1
        if done != 1:
            raise SystemExit("BLAD: imm-edit RVA 0x%07X: znaleziono %d (oczekiwano 1)" % (rva, done))
        print("imm-edit: 0x%07X 0x%02X -> 0x%02X" % (rva, old_v, new_v))

    # wstaw blok S2-1 przed ostatnim `};` przed PATCH_COUNT
    pc = [i for i, ln in enumerate(lines) if ln.startswith("#define PATCH_COUNT")]
    if len(pc) != 1:
        raise SystemExit("BLAD: #define PATCH_COUNT wystapil %d razy" % len(pc))
    closes = [i for i in range(pc[0]) if lines[i].startswith("};")]
    if not closes:
        raise SystemExit("BLAD: brak `};` przed PATCH_COUNT")
    at = closes[-1]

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
