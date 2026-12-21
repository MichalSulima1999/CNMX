"""Phase 2 / S2-2 - rekord INSTANCJI pojazdu 0x54C -> 0x6D0 + remap 3 tablic kontenera.

CEL (PLAN-2026-12-19-S2-PROJEKCJA.md, decyzja S2-0 = opcja B)
    Instancja pojazdu (pula `DAT_00510BE0`, rekord `0x54C`, ZAPISYWANA) trzyma
    3 tablice ilosci na slot (66 B kazda) pod:
        +0x338  tablica #1  (FUN_0044B634 odczyt, 0044B67B suma, 0044B6A3 zapis)
        +0x37A  tablica #2  (FUN_0044B746 odczyt, 0044B772 suma, 0044B7B5 zapis)
        +0x3BC  tablica #3  (FUN_0044B8BC odczyt, 0044B83D suma, 0044B865 zapis)
    a manifest 21x12 B (sub-obiekt od `+0x338`, pola +0xC8/+0xCC/+0xD0 =
    +0x400/+0x404/+0x408) siedzi w `+0x400..+0x4FC`. Po S2a/S2-1 revmap vt ma
    127 wpisow (sloty 0..126), wiec tablice 66 B nie mieszcza slotow 66..119
    (dobra 73+). Obszar `+0x338..+0x3FE` jest gestsy - nie da sie rozszerzyc
    in-place.

    S2-2: rejestr 0x54C -> 0x6D0, 3 tablice przeniesione do nowego ogona:
        T1  +0x338 -> +0x54C  (127 B, koniec +0x5CA)
        T2  +0x37A -> +0x5CB  (127 B, koniec +0x649)
        T3  +0x3BC -> +0x64A  (127 B, koniec +0x6C8)
        +0x6C9..+0x6CF  = 7 B wyrownania (0)
    Prefiks `+0x000..+0x337` i manifest `+0x400..+0x4FC` BEZ ZMIAN; stare
    miejsce tablic `+0x338..+0x3FE` zostaje paddingiem (manifest ma baze `+0x338`
    - wywolania `FUN_0044B910(this+0x338)` @0x44B829 i `FUN_0044B96E(this+0x338)`
    @0x44B72F NIE sa patchowane).

STRIDE (skan capstone .text, 259 instrukcji z 0x54C):
    255 stron right: 246 imul + 7 add + 2 push + 1 mov (0x42360 = 200*0x54C ->
    0x55280 = 200*0x6D0, nowa gra FUN_0040B608).
    WYJATKI (pole +0x54C w strukturze UI, NIE stride):
      0x4C1F3D (FUN_004c1d1e), 0x4C2153 (FUN_004c1ff3),
      0x4C2DFB, 0x4C2E60 (FUN_004c2ace).
    TABELE (disp 0x338/0x37A/0x3BC - 11 stron):
      T1: 0x44B650/0x44B68F/0x44B6EC/0x44B70A
      T2: 0x44B762/0x44B786/0x44B7FE/0x44B81C
      T3: 0x44B851/0x44B892/0x44B8D8
    WYJATKI disp: 0x41A276 (sub esp), 0x4C4FD8 (push - memset UI),
      0x44A771/0x44AF35 (listy UI), 0x44B72F/0x44B829 (wskaznik manifestu).

MIGRACJA STARYCH ZAPISOW (cnmod_hook, wzorzec S4a 0x42688A):
    Naglowek bloku "ahax" (0x18 B) zawiera [count, stride, ...] (this+4..this+0x1B);
    loader FUN_00430d1b czyta stride Z PLIKU i adresuje `baza + stride*i`.
    Hook na FUN_0040B7B1 (loader puli pojazdow) po oryginale: gdy this+8 == 0x54C,
    przenosi rekordy od konca i*0x54C -> i*0x6D0, remapuje 3x66 B tablic na nowe
    offsety (reszta ogona = 0, stare miejsce tablic = 0), this+8 = 0x6D0.
    Alokacja w FUN_0040B7B1/FUN_0040B608 jest juz po nowemu (count*0x6D0).

WERYFIKACJA
    python .ai\\scripts\\gen_phase2_s2_2.py --verify
    python .ai\\scripts\\gen_phase2_s2_2.py --write
"""
import re
import sys
from pathlib import Path

import capstone

import gen_phase2_s2_2_sites as SITES_VA

BASE = 0x400000
EXE = Path("CN.PLMOD.exe")
TABLE = Path("etapa_gen/patches_ext.h")

MARK_BEGIN = "/* === PHASE2-S2-2 === */"
MARK_END = "/* === KONIEC PHASE2-S2-2 === */"

STRIDE_OLD = 0x54C
STRIDE_NEW = 0x6D0
POOL_COUNT = 200
POOL_OLD = STRIDE_OLD * POOL_COUNT   # 0x42360
POOL_NEW = STRIDE_NEW * POOL_COUNT   # 0x55280 (200 x 0x6D0)

TABLES = [
    (SITES_VA.TAB_338_54C, 0x338, 0x54C, "T1"),
    (SITES_VA.TAB_37A_5CB, 0x37A, 0x5CB, "T2"),
    (SITES_VA.TAB_3BC_64A, 0x3BC, 0x64A, "T3"),
]

# 4 strony z 0x54C, ktore NIE sa stride'em (pole +0x54C struktury UI)
UI_FALSE = [0x4C1F3D, 0x4C2153, 0x4C2DFB, 0x4C2E60]

_MD = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)


def le32(b, i):
    return int.from_bytes(b[i:i + 4], "little")


def find_imm4(exe, va, old, kind):
    """Zwraca (off_w_instrukcji, bajty_4) dla pola imm/disp == old."""
    off = va - BASE
    ib = exe[off:off + 20]
    ins = next(_MD.disasm(ib, va))
    ib = ins.bytes
    pat = old.to_bytes(4, "little")
    i = ib.find(pat)
    if i < 0 or ib.find(pat, i + 1) >= 0:
        raise AssertionError("0x%08X: wzorzec 0x%X nie jest unikalny w %s" % (va, old, ib.hex()))
    b0 = ib[0]
    if kind == "imul" and b0 != 0x69:
        raise AssertionError("0x%08X: oczekiwano imul (69), jest %02X" % (va, b0))
    if kind == "add" and b0 != 0x81:
        raise AssertionError("0x%08X: oczekiwano add (81), jest %02X" % (va, b0))
    if kind == "push" and b0 != 0x68:
        raise AssertionError("0x%08X: oczekiwano push (68), jest %02X" % (va, b0))
    if kind == "mov" and b0 != 0xBB:
        raise AssertionError("0x%08X: oczekiwano mov reg,imm32 (BB), jest %02X" % (va, b0))
    if kind == "lea" and b0 != 0x8D:
        raise AssertionError("0x%08X: oczekiwano lea (8D), jest %02X" % (va, b0))
    if kind == "movzx" and (b0 != 0x0F or ib[1] not in (0xB6, 0xB7)):
        raise AssertionError("0x%08X: oczekiwano movzx (0F B6/B7), jest %s" % (va, ib[:4].hex()))
    return i


def build_entries():
    exe = EXE.read_bytes()
    ents = []
    for va in SITES_VA.STRIDE_IMUL:
        i = find_imm4(exe, va, STRIDE_OLD, "imul")
        ents.append((va + i, STRIDE_NEW.to_bytes(4, "little"),
                     "S2-2: imul stride instancji 0x54C->0x6D0"))
    for va in SITES_VA.STRIDE_ADD:
        i = find_imm4(exe, va, STRIDE_OLD, "add")
        ents.append((va + i, STRIDE_NEW.to_bytes(4, "little"),
                     "S2-2: add stride instancji 0x54C->0x6D0"))
    for va in SITES_VA.STRIDE_PUSH:
        i = find_imm4(exe, va, STRIDE_OLD, "push")
        ents.append((va + i, STRIDE_NEW.to_bytes(4, "little"),
                     "S2-2: push 0x54C->0x6D0 (stride/memset rekordu)"))
    for va in SITES_VA.POOL:
        i = find_imm4(exe, va, POOL_OLD, "mov")
        ents.append((va + i, POOL_NEW.to_bytes(4, "little"),
                     "S2-2: pula pojazdow 200 x 0x54C (%X) -> 0x6D0 (%X)" % (POOL_OLD, POOL_NEW)))
    for lst, old, new, tag in TABLES:
        for va in lst:
            # rozpoznaj lea/movzx po pierwszych bajtach
            b0 = exe[va - BASE]
            kind = "lea" if b0 == 0x8D else "movzx"
            i = find_imm4(exe, va, old, kind)
            ents.append((va + i, new.to_bytes(4, "little"),
                         "S2-2: tablica %s pojazdu +0x%X->+0x%X" % (tag, old, new)))
    ents.sort(key=lambda e: e[0])
    return ents


def fmt_entry(va, data, desc):
    b = list(data) + [0] * (8 - len(data))
    bs = ", ".join("0x%02X" % x for x in b[:8])
    return '    { 0x%07X, 0, %d, { %s }, "%s" },' % (va - BASE, len(data), bs, desc)


def read_table():
    raw = TABLE.read_bytes()
    nl = "\r\n" if b"\r\n" in raw else "\n"
    return raw.decode("latin-1"), nl


def patch_ranges(text):
    """Zakresy (rva_start, rva_end) istniejacych wpisow poza blokiem S2-2."""
    out = []
    in_blk = False
    for ln in text.splitlines():
        if MARK_BEGIN in ln:
            in_blk = True
            continue
        if MARK_END in ln:
            in_blk = False
            continue
        if in_blk:
            continue
        m = re.match(r"^\s*\{\s*0x([0-9A-Fa-f]+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,", ln)
        if m:
            rva = int(m.group(1), 16)
            off = int(m.group(2))
            size = int(m.group(3))
            out.append((rva + off, rva + off + size))
    return out


def block_lines():
    ents = build_entries()
    lines = []
    lines.append("    " + MARK_BEGIN)
    lines.append("       /* S2-2 (20.12.2026): rekord instancji pojazdu 0x54C -> 0x6D0.")
    lines.append("          3 tablice ilosci na slot (66 B) -> 127 B w nowym ogonie rekordu:")
    lines.append("          T1 +0x338->+0x54C, T2 +0x37A->+0x5CB, T3 +0x3BC->+0x64A;")
    lines.append("          manifest +0x400..+0x4FC i baza sub-obiektu +0x338 bez zmian.")
    lines.append("          255 stron stride (246 imul + 7 add + 2 push) + pula 0x42360->0x55280")
    lines.append("          + 11 stron tablic. Wyjatki: UI +0x54C (4C1F3D/4C2153/4C2DFB/4C2E60),")
    lines.append("          manifest (44B72F/44B829). Migracja zapisow: hook 40B7B1 w cnmod_hook.")
    lines.append("          Dowody: PLAN-2026-12-19-S2-PROJEKCJA.md, skan capstone .text. */")
    for va, data, desc in ents:
        lines.append(fmt_entry(va, data, desc))
    lines.append("    " + MARK_END)
    return lines


def cmd_verify():
    ok = True
    exe = EXE.read_bytes()
    ents = build_entries()
    print("== 1. strona skanu ==")
    n = len(SITES_VA.STRIDE_IMUL) + len(SITES_VA.STRIDE_ADD) + len(SITES_VA.STRIDE_PUSH)
    print("  stride 0x54C: %d (imul=%d add=%d push=%d) + pula=%d + tablice=%d = %d wpisow" % (
        n, len(SITES_VA.STRIDE_IMUL), len(SITES_VA.STRIDE_ADD), len(SITES_VA.STRIDE_PUSH),
        len(SITES_VA.POOL), sum(len(t[0]) for t in TABLES), len(ents)))
    if n != 255 or len(ents) != 267:
        print("  BLAD: oczekiwano 255+1+11=267")
        ok = False
    print("  wyjatki UI 0x54C (nie patchowane): %s" % ", ".join("0x%X" % x for x in UI_FALSE))

    print("== 2. oryginalne bajty i nowe wartosci ==")
    for va, data, desc in ents:
        off = va - BASE
        old4 = int.from_bytes(exe[off:off + 4], "little")
        if old4 == int.from_bytes(data, "little"):
            print("  BLAD: 0x%08X juz ma nowa wartosc" % va)
            ok = False
    print("  sprawdzono %d stron (unikalnosc wzorca + opcode)" % len(ents))

    print("== 3. kolizje z istniejaca tabela ==")
    text, _ = read_table()
    ranges = patch_ranges(text)
    for va, data, desc in ents:
        off = va - BASE
        a, b = va - BASE, va - BASE + 4
        for s, e in ranges:
            if s < b and a < e:
                print("  KOLIZJA @%07X z wpisem %07X..%07X (%s)" % (a, s, e, desc))
                ok = False
    print("  sprawdzono %d istniejacych wpisow vs %d nowych" % (len(ranges), len(ents)))

    print("== 4. geometria rekordu ==")
    if 0x54C + 127 != 0x5CB or 0x5CB + 127 != 0x64A or 0x64A + 127 != 0x6C9:
        print("  BLAD: offsety tablic")
        ok = False
    if not (0x64A + 127 <= STRIDE_NEW):
        print("  BLAD: tablice nie mieszcza sie w stride 0x%X" % STRIDE_NEW)
        ok = False
    if not (0x400 + 21 * 0xC == 0x4FC):
        print("  BLAD: manifest")
        ok = False
    print("  prefix 0x000..0x337, padding 0x338..0x3FE, manifest 0x400..0x4FC,")
    print("  stary ogon 0x4FC..0x54C, T1 0x54C..0x5CA, T2 0x5CB..0x649,")
    print("  T3 0x64A..0x6C8, wyrownanie 0x6C9..0x6CF (stride 0x%X)" % STRIDE_NEW)
    if not (STRIDE_NEW - 0x6C9 == 7):
        print("  BLAD: wyrownanie")
        ok = False

    print("== 5. czy blok S2-2 jest juz w tabeli ==")
    has_begin = sum(1 for ln in text.splitlines() if MARK_BEGIN in ln)
    has_end = sum(1 for ln in text.splitlines() if MARK_END in ln)
    print("  markerow: begin=%d end=%d" % (has_begin, has_end))
    if has_begin != has_end:
        print("  BLAD: niekompletny blok")
        ok = False

    print()
    print("WYNIK:", "OK" if ok else "BLEDY")
    return 0 if ok else 1


def cmd_write():
    text, nl = read_table()
    lines = text.split(nl)
    # usun poprzedni blok S2-2 (idempotencja)
    b = [i for i, ln in enumerate(lines) if MARK_BEGIN in ln]
    e = [i for i, ln in enumerate(lines) if MARK_END in ln]
    if b and e and b[0] < e[0]:
        lines = lines[:b[0]] + lines[e[0] + 1:]
    elif b or e:
        raise SystemExit("BLAD: niekompletny blok S2-2")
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
