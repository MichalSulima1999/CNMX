"""Phase 2 / S2a-b - free-barter 56..66 w oknie handlu + handel krajowy AI.

CEL
    Dwa podsystemy zostaly po zapltzeniu S2a (panel zakladek 1..66) na 55:

    (A) Okno free-barter (FUN_004CB396, galaz else - brak partnera zagranicznego):
        - init listy dobr 1..55 (cmp eax,0x37 @0x4CB6B3),
        - tablice wierszy w obiekcie okna (0x2B4 B):
            give    [good] = this + 0x78 + good*4   (lea @0x4CB90D, disp8)
            receive [good] = this + 0x180 + good*4  (lea @0x4CBAB9, disp32)
        - pole scrolla this+0x288 (STORE @0x4CB4CA; WRITE-ONLY - skan 19 wpisow
          vtable + grep decomp: zero odczytow; vtable[13]/[15] = ret, vtable[18]
          czyta +0x28C - pole galazie umow, nietkniety),
        - pętla odswiezania handlera (msg 0x7EE, FUN_004CBE7A):
            esi = this+0x184 (receive[1]), edi = esi-0x108 (give[1]),
            cmp [ebp+0x14],0x37 @0x4CC0DB.
        Dla good 66: give[66] = +0x180 (slot 0 receive - nieczytany, szkodzi nie),
        receive[66] = +0x288 (KOLIZJA z polem scrolla) -> scroll przeniesiony na
        +0x2B4, obiekt powiekszony 0x2b4 -> 0x2b8 (2 miejsca alokacji: 0x4A8ED7
        w FUN_004A8A1E i 0x4AADF3 w FUN_004AAA8B - jedyne 2 call 0x4cb396 w .text).
        Galaz umow (wykluczajaca sie) uzywa +0x28C..+0x2B4 - brak nakladania.
        Memset buildera (+0x70, 0x244) pokrywa +0x70..+0x2B4 - nowe pole scrolla
        (+0x2B4) nie jest zerowane, ale jest zapisywane przed pierwszym odczytem.
        Lista dobr na stosie: [esp+0x130], 75 dwordow (ramka sub esp,0x24c +
        4 pushi = 0x25C; 66 wpisow = 0x108 B - miesci sie, 9 dwordow zapasu).
        Sortowanie qsort (komparator 0x497EA5 -> GetGoodString): nazwy 56..66
        istnieja w goods.ini + straznik "?" (EtapC 15.12).
        UWAGA: cmp edi,0x38 (@0x4CB711/0x4CB82E/0x4CB9CD) to NIE granica petli -
        to membership dobr "specjalnych" {0x10..0x17, 0x38} (FUN_0042CF8F);
        0x38 = dobro 56 (waniliowa zwierzyna) mapowane na grupe 0x10. Nie patchowac!

    (B) Handel krajowy AI (stanomata handlarza FUN_0046D53A z dispatchera 0x46BAD7):
        - wyszukiwarka A FUN_0046733F: petla 0x467608 JUZ spatchowana 0..66
          (wpis 0x00067608 z 23.11 "carrier FUN_004673xx") - zero zmian,
        - wyszukiwarka B FUN_00467617: cmp [ebp-8],0x37 @0x467939 - nadal 0..55.
          Stary bloker ("nie podnosic przed S2": 0x44B9BD czytało
          vehicletype+0x78+good*4 poza tablica dla good>=56) - ZNIESIONY przez
          S2a (mapa bajtowa 127 + cave movsx 0x4F26A0) -> 1 bajt 0x37->0x42.
        - walidacja FUN_0046E52E (1..0x42) i wykonanie (msg 0x32/0x33 w
          FUN_0043C24E -> FUN_0041C787/FUN_0041CA07, bez granic) - OK.

DOWODY (disasm CN.PLMOD.exe, 19.12.2026)
    0x4CB6B3  83 F8 37           cmp eax,0x37          (init listy 1..55)
    0x4CB4CA  89 86 88 02 00 00  mov [esi+0x288],eax   (scroll, jedyny +0x288)
    0x4CB90D  8D 6C BE 78        lea ebp,[esi+edi*4+0x78]   (give)
    0x4CBAB9  8D AC BE 80 01 00 00  lea ebp,[esi+edi*4+0x180] (receive)
    0x4CC09C  8D B3 84 01 00 00  lea esi,[ebx+0x184]   (receive[1])
    0x4CC0A2  8D BE F8 FE FF FF  lea edi,[esi-0x108]   (give[1])
    0x4CC0DB  83 7D 14 37        cmp [ebp+0x14],0x37   (refresh 1..55)
    0x4A8ED7  68 B4 02 00 00     push 0x2b4            (alokacja 1)
    0x4AADF3  68 B4 02 00 00     push 0x2b4            (alokacja 2)
    0x467939  83 7D F8 37        cmp [ebp-8],0x37      (krajowa B 0..55)
    0x4CB39B  81 EC 4C 02 00 00  sub esp,0x24c         (ramka buildera)
    call 0x4cb396: DOKLADNIE 2 miejsca w .text (0x4A8EEE, 0x4AAE0A).
    Skan vtable okna (0x4F7A70, 19 wpisow): jedynymi czytelnikami +0x78/+0x180
    jest handler (petla 0x7EE); +0x288 write-only; +0x28C czyta vtable[18]
    (0x4CC1DD - galaz umow).

WERYFIKACJA
    python .ai\\scripts\\gen_phase2_s2a_b.py --verify   # tylko sprawdzenia
    python .ai\\scripts\\gen_phase2_s2a_b.py --write    # przepisz patches_ext.h
"""
import re
import struct
import sys
from pathlib import Path

BASE = 0x400000
EXE = Path("CN.PLMOD.exe")
TABLE = Path("etapa_gen/patches_ext.h")

MARK_BEGIN = "/* === PHASE2-S2a-B === */"
MARK_END = "/* === KONIEC PHASE2-S2a-B === */"

# --- miejsca patchow: (VA_imm, rozmiar, oryginal_hex, nowe_hex, opis) --------
SITES = [
    (0x04CB6B5, 1, "37", "42",
     "S2a-b: builder okna handlu - init listy dobr 1..55 -> 1..66 (cmp eax,0x37 @0x4CB6B3, imm8 +2)"),
    (0x04A8ED8, 4, "b4020000", "b8020000",
     "S2a-b: alokacja okna handlu 0x2b4 -> 0x2b8 (FUN_004A8A1E, push 0x2b4 @0x4A8ED7)"),
    (0x04AADF4, 4, "b4020000", "b8020000",
     "S2a-b: alokacja okna handlu 0x2b4 -> 0x2b8 (FUN_004AAA8B, push 0x2b4 @0x4AADF3)"),
    (0x04CB4CC, 4, "88020000", "b4020000",
     "S2a-b: pole scrolla okna handlu +0x288 -> +0x2B4 (mov [esi+disp32],eax @0x4CB4CA)"),
    (0x04CC0DE, 1, "37", "42",
     "S2a-b: handler msg 0x7EE - petla odswiezania wierszy 1..55 -> 1..66 (cmp [ebp+0x14],0x37 @0x4CC0DB)"),
    (0x046793C, 1, "37", "42",
     "S2a-b: wyszukiwarka krajowa B FUN_00467617 petla 0..55 -> 0..66 (cmp [ebp-8],0x37 @0x467939)"),
]

# --- dowody strukturalne (VA, hex, opis) ------------------------------------
STRUCT = [
    (0x04CB39B, "81ec4c020000", "prolog buildera: sub esp,0x24c (ramka listy 75 dwordow)"),
    (0x04CB4CA, "898688020000", "store scrolla: mov [esi+0x288],eax ( jedyny +0x288 w builderze)"),
    (0x04CB90D, "8d6cbe78", "lea give: ebp,[esi+edi*4+0x78]"),
    (0x04CBAB9, "8dacbe80010000", "lea receive: ebp,[esi+edi*4+0x180]"),
    (0x04CC09C, "8db384010000", "handler: lea esi,[ebx+0x184] (receive[1])"),
    (0x04CC0A2, "8dbef8feffff", "handler: lea edi,[esi-0x108] (give[1])"),
    (0x0467939, "837df837", "krajowa B: cmp [ebp-8],0x37 (petla 0..55)"),
    (0x04CB6B3, "83f837", "init listy: cmp eax,0x37"),
    (0x04CC0DB, "837d1437", "refresh: cmp [ebp+0x14],0x37"),
]

# --- membership dobr specjalnych {0x10..0x17, 0x38}: NIE patchowac -----------
NOT_BOUNDS = [
    (0x04CB711, "83ff38", "give: membership 0x38 (dobro 56) != granica petli"),
    (0x04CB82E, "83ff38", "receive: membership 0x38 (dobro 56) != granica petli"),
    (0x04CB9CD, "83ff38", "refresh: membership 0x38 (dobro 56) != granica petli"),
]

ENTRY_RE = re.compile(r"^\s*\{\s*0x([0-9A-Fa-f]+)\s*,\s*(\d+)\s*,\s*(\d+)")

# --- symulacja ukladu okna (offsety w obiekcie, po patchach) ----------------
OBJ_OLD = 0x2B4
OBJ_NEW = 0x2B8
GIVE_BASE = 0x78
RECV_BASE = 0x180
SCROLL_OLD = 0x288
SCROLL_NEW = 0x2B4
MEMSET_START = 0x70
MEMSET_LEN = 0x244
LIST_ESP = 0x130
LIST_DWORDS = 75
GOODS_MIN, GOODS_MAX = 1, 66


def hexb(s):
    return bytes.fromhex(s)


def build_entries():
    ents = []
    for va, size, orig, new, desc in SITES:
        data = hexb(new)
        assert len(data) == size, (va, len(data), size)
        ents.append((va, data, desc))
    return ents


def fmt_entry(va, data, desc):
    b = list(data) + [0] * (8 - len(data))
    bs = ", ".join("0x%02X" % x for x in b[:8])
    return '    { 0x%07X, 0, %d, { %s }, "%s" },' % (
        va - BASE, len(data), bs, desc)


def block_lines():
    lines = []
    lines.append("    " + MARK_BEGIN)
    lines.append("    /* S2a-b 2026-12-19: FREE-BARTER 56..66 + HANDEL KRAJOWY AI")
    lines.append("       Okno free-barter (FUN_004CB396 galaz else): init listy 1..66,")
    lines.append("       scroll +0x288 -> +0x2B4 (write-only; receive[66]=+0x288),")
    lines.append("       obiekt 0x2b4 -> 0x2b8 (2 alokacje: 0x4A8ED7/0x4AADF3),")
    lines.append("       refresh msg 0x7EE 1..66. Krajowa B FUN_00467617: petla 0..66")
    lines.append("       (A FUN_0046733F juz miala 0..66 od 23.11; bloker 'przed S2'")
    lines.append("       zniweczony przez mape bajtowa revmap S2a).")
    lines.append("       Uwaga: cmp ...,0x38 @0x4CB711/0x4CB82E/0x4CB9CD to membership")
    lines.append("       dobr specjalnych {16..23,56} - NIE granica, nie patchowac.")
    lines.append("       Dowody: disasm 19.12 (gen_phase2_s2a_b.py STRUCT), skan vtable")
    lines.append("       0x4F7A70: +0x288 write-only, +0x28C = pole galazie umow. */")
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


def sim_layout():
    """Symulacja ukladu okna po patchach; zwraca liste problemow."""
    probs = []
    # give[good] = GIVE_BASE + good*4, receive[good] = RECV_BASE + good*4
    give_end = GIVE_BASE + GOODS_MAX * 4          #exclusive
    recv_last = RECV_BASE + GOODS_MAX * 4         #exclusive
    # 1. receive[66] nie moze wchodzac na pole umow (+0x28C..)
    if recv_last > 0x28C:
        probs.append("receive[66] = +0x%X wchodzi na pola umow (+0x28C)" % recv_last)
    # 2. nowy scroll (+0x2B4) w obiekcie 0x2B8 i poza tabelami/umowami
    if SCROLL_NEW + 4 > OBJ_NEW:
        probs.append("scroll +0x%X poza obiektem 0x%X" % (SCROLL_NEW + 4, OBJ_NEW))
    if SCROLL_NEW < recv_last:
        probs.append("scroll +0x%X naklada sie z receive (koniec +0x%X)" % (SCROLL_NEW, recv_last))
    if SCROLL_NEW < 0x28C:
        probs.append("scroll +0x%X naklada sie z polami umow (+0x28C..)" % SCROLL_NEW)
    # 3. give[66] trafia w slot 0 receive (+0x180) - nieczytany (receive od good=1)
    if GIVE_BASE + GOODS_MAX * 4 != RECV_BASE:
        probs.append("give[66] = +0x%X != base receive +0x%X (oczekiwane rowne - slot 0)"
                     % (give_end, RECV_BASE))
    # 4. memset buildera covering +0x70..+0x2B4: wszystko poza nowym scroll (zapis przed odczytem)
    if MEMSET_START + MEMSET_LEN != SCROLL_NEW:
        probs.append("memset konczy sie na +0x%X, a scroll jest na +0x%X"
                     % (MEMSET_START + MEMSET_LEN, SCROLL_NEW))
    # 5. lista dobr: 66 wpisow w 75 dwordow ramki
    if GOODS_MAX > LIST_DWORDS:
        probs.append("lista %d dobr > %d dwordow ramki" % (GOODS_MAX, LIST_DWORDS))
    # 6. handler: give[good] = (this+0x184+(good-1)*4) - 0x108 == builder give[good]
    for g in (1, 55, 66):
        h = 0x184 + (g - 1) * 4 - 0x108
        if h != GIVE_BASE + g * 4:
            probs.append("handler give[%d] = +0x%X != builder +0x%X" % (g, h, GIVE_BASE + g * 4))
    return probs


def cmd_verify():
    exe = EXE.read_bytes()
    ok = True

    print("== 1. oryginalne bajty w CN.PLMOD.exe ==")
    for va, size, orig, new, desc in SITES:
        got = exe[va - BASE: va - BASE + size].hex()
        if got != orig:
            print("  MISMATCH @%07X: jest %s, oczekiwano %s (%s)" % (va, got, orig, desc))
            ok = False
    print("  sprawdzono %d miejsc patchow" % len(SITES))

    print("== 2. dowody strukturalne (bez zmian) ==")
    for va, hexs, desc in STRUCT:
        got = exe[va - BASE: va - BASE + len(hexs) // 2].hex()
        if got != hexs:
            print("  MISMATCH @%07X: jest %s, oczekiwano %s (%s)" % (va, got, hexs, desc))
            ok = False
    for va, hexs, desc in NOT_BOUNDS:
        got = exe[va - BASE: va - BASE + len(hexs) // 2].hex()
        if got != hexs:
            print("  MISMATCH @%07X: jest %s, oczekiwano %s (%s)" % (va, got, hexs, desc))
            ok = False
    print("  sprawdzono %d sygnatur + %d membership (nie patchowac)" % (len(STRUCT), len(NOT_BOUNDS)))

    print("== 3. dyspozycja: dokladnie 2 call 0x4cb396, oba z push 0x2b4 przed ==")
    call_sites = []
    # skan .text: e8 rel32 z celem 0x4CB396
    text_start = 0x1000  # .text offset w pliku (RVA==offset dla tej aplikacji wg konwencji)
    # znajdz granice .text z naglowka PE
    pe = struct.unpack_from("<I", exe, 0x3C)[0]
    nsec = struct.unpack_from("<H", exe, pe + 6)[0]
    opt = struct.unpack_from("<H", exe, pe + 20)[0]
    sec_off = pe + 24 + opt
    text_off = text_rva = text_va = None
    for i in range(nsec):
        s = sec_off + i * 40
        name = exe[s:s + 8].rstrip(b"\x00").decode()
        va = struct.unpack_from("<I", exe, s + 12)[0]
        vs = struct.unpack_from("<I", exe, s + 8)[0]
        ra = struct.unpack_from("<I", exe, s + 20)[0]
        rs = struct.unpack_from("<I", exe, s + 16)[0]
        if name == ".text":
            text_off, text_rva, text_va, text_size = ra, va, vs, rs
    if text_off is None:
        print("  BLAD: nie znaleziono .text")
        return 1
    for i in range(text_size - 5):
        if exe[text_off + i] == 0xE8:
            rel = struct.unpack_from("<i", exe, text_off + i + 1)[0]
            tgt = BASE + text_rva + i + 5 + rel
            if tgt == 0x4CB396:
                va = BASE + text_rva + i
                call_sites.append(va)
    expect = [0x04A8EEE, 0x04AAE0A]
    if sorted(call_sites) != expect:
        print("  MISMATCH: call 0x4cb396 = %s, oczekiwano %s"
              % ([hex(x) for x in call_sites], [hex(x) for x in expect]))
        ok = False
    else:
        # push 0x2b4 przed kazdym call (w promieniu 0x20)
        for va in call_sites:
            window = exe[va - BASE - 0x20: va - BASE]
            if b"\x68\xb4\x02\x00\x00" not in window:
                print("  MISMATCH: brak push 0x2b4 przed call @%07X" % va)
                ok = False
        print("  OK: 2 call/sites, oba z push 0x2b4")

    print("== 4. symulacja ukladu okna po patchach ==")
    probs = sim_layout()
    if probs:
        for p in probs:
            print("  PROBLEM:", p)
        ok = False
    else:
        print("  OK: give[1..66]=+0x7C..+0x180, receive[1..66]=+0x184..+0x28C,")
        print("      scroll=+0x2B4 (obiek 0x2B8), pola umow +0x28C..+0x2B4 nietkniete,")
        print("      memset +0x70..+0x2B4, lista 66<=75 dwordow, handler give zgodny")

    print("== 5. brak kolizji z istniejacymi wpisami patches_ext.h ==")
    text, _ = read_table()
    in_own = False
    others = []
    for ln in text.splitlines():
        if MARK_BEGIN in ln:
            in_own = True
        if not in_own:
            others.append(ln)
        if MARK_END in ln:
            in_own = False
    ranges = patch_ranges("\n".join(others))
    for va, data, desc in build_entries():
        for a, b in ranges:
            if a < va + len(data) and va < b:
                print("  KOLIZJA @%07X z wpisem %07X..%07X (%s)" % (va, a, b, desc))
                ok = False
    print("  sprawdzono %d wpisow tabeli" % len(ranges))

    print("== 6. generowane wpisy ==")
    allents = build_entries()
    print("  wpisow S2a-b: %d" % len(allents))
    for va, data, desc in allents:
        print("   ", fmt_entry(va, data, desc).strip())
    print()
    print("WYNIK:", "OK" if ok else "BLEDY")
    return 0 if ok else 1


def cmd_write():
    text, nl = read_table()
    lines = text.split(nl)

    begin = [i for i, ln in enumerate(lines) if MARK_BEGIN in ln]
    end = [i for i, ln in enumerate(lines) if MARK_END in ln]
    if begin and end and begin[0] < end[0]:
        lines = lines[:begin[0]] + lines[end[0] + 1:]
    elif begin or end:
        raise SystemExit("BLAD: niekompletny blok S2a-b w patches_ext.h")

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
