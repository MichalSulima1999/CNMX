"""Phase 2 / S2-3 - handel 67..126: okno free-barter (127 dobr) + petle handlu AI.

CEL
    Po S2-1 (flagi logicgood 67..126), S2-2 (stride instancji 0x54C -> 0x6D0,
    3 tablice kontenera po 127 B) i S2a/S2a-b (panel handlu + free-barter 1..66)
    handel/UI nadal obsluguje tylko dobra <= 66 w:

    (A) OKNO FREE-BARTER (FUN_004CB396 + handler 0x7EE FUN_004CBE7A):
        obiekt okna po S2a-b ma 0x2B8 B:
            give[g]    = this + 0x78  + g*4   (g=1..66 -> +0x7C..+0x180)
            receive[g] = this + 0x180 + g*4   (g=1..66 -> +0x184..+0x288)
            pola umow  = +0x28C..+0x2B3 (rect1+ptr, rect2+ptr)
            scroll     = +0x2B4 (S2a-b; write-only)
        Dla 126 dobr:
            give[g]    = +0x78  + g*4   -> g=126: +0x270 (koniec +0x274, OK)
            receive[g] = +0x2B8 + g*4   -> g=1: +0x2BC, g=126: +0x4B0 (koniec +0x4B4)
        Wiec przeniesienie receive na +0x2B8 (za pola umow i scroll) + obiekt
        0x4B8. Pola umow (+0x28C..+0x2B3) i scroll (+0x2B4) NIE sa dotykane.
        - builder: init listy 1..126 (0x4CB6B5 0x37->0x7E; przy S2a-b 0x42),
          lea receive disp32 0x180 -> 0x2B8 (0x4CBABC),
          lista dobr na stosie: 126 dwordow = 0x1F8 B, ramka sub esp 0x24c ->
          0x318 (+0xCC), epilog add esp 0x318; odczyty argumentow przez esp
          (po zmianie ramki +0xCC): [esp+0x26C]->[esp+0x338] @0x4CB3F7,
          [esp+0x270]->[esp+0x33C] @0x4CB400 (lista [esp+0x130] konczy sie
          dokladnie na S0: 0x130+0x1F8 = 0x328 = 0x318+0x10).
        - memset buildera: mov ebx,0x244 @0x4CB3DD + push ebx @0x4CB3E2 ->
          cave 0x4F2720: mov ebx,0x444; push ebx; mov ebx,0x244; jmp 0x4CB3E3
          (zero +0x70..+0x4B3 = cale give/receive; ebx=0x244 przywrocone bo te
          same ebx sluza potem 2x operator_new(0x244) @0x4CB500/0x4CB5AE).
        - alokacje obiektu 0x2B8 -> 0x4B8: 0x4A8ED8 (FUN_004A8A1E) i 0x4AADF4
          (FUN_004AAA8B) - jedyne 2 call 0x4CB396 w .text.
        - handler msg 0x7EE: lea esi,[ebx+0x184]->[ebx+0x2BC] (0x4CC09E),
          lea edi,[esi-0x108]->[esi-0x240] (0x4CC0A4; give[1]=0x2BC-0x240=0x7C),
          petla refresh 1..126 (0x4CC0DE 0x37->0x7E; przy S2a-b 0x42).
          Petla sprawdza cmp [slot],0 -> receive[] musi byc wyzerowane (memset).

    (B) HANDEL / TRANSPORT AI (petle po indeksie dobra):
        - FUN_0046733F (wyszukiwarka krajowa A): 0x467608 0x37 -> 0x7E
          (cmp [ebp-8],imm; jle po inc: 0..imm; S2a-b mial 0x43 z 23.11).
        - FUN_00467617 (wyszukiwarka krajowa B): 0x46793C 0x37 -> 0x7E
          (przy S2a-b 0x42).
        - FUN_0046E52E (walidacja barteru, pelny kontener): 0x46E59C 0x42 ->
          0x7F (cmp edi,imm; jl po inc: 1..imm-1; S2a-b mial 0x43).
        - FUN_00467BCC (czyszczenie ofert handlowych): 0x467BFC 0x42 -> 0x7F
          (cmp edi,imm; jl: 0..imm-1; S2a-b mial 0x43).
        - FUN_0046CFD2 (pobranie z kontenera, stan 5): 0x46D07C 0x42 -> 0x7F
          (cmp [ebp-4],imm; jl po inc: 0..imm-1; S2a-b mial 0x43).
        - FUN_0046D0AC (skan nadwyzki w kontenerze, stan 0): 0x46D176 0x42 ->
          0x7F (analogicznie; S2a-b mial 0x43).
        - FUN_0046D265 (wybor dobra w budynku, galaz 2): 0x46D389 0x37 -> 0x7E
          (cmp [ebp-4],imm; jle: 1..imm; wpis 0x6D386 off 3 mial 0x42).
        - FUN_0045FA5C (lista kandydatow z kontenera pojazdu, uzywana przez
          FUN_0046D0AC): imm32 0x45FAFA 0x35A0 -> 0x6730 = 127 rekordow
          goodtypes (krok 0xD0): 0x35A0=66*0xD0, 0x6730=127*0xD0. Wpis
          0x5FAF7 off 3 mial 0x3670 (67 rekordow, good 66 z ery wegla).
          Dwie tablice na stosie po 66 dwordow sa bezpieczne: warunek T2<T3
          wymaga wpisu w kontenerze, a manifest ma limit 21 wpisow (0x15) na
          pojazd, wiec kandydatow <= 21 < 66 (komentarz sprzed S2-2: liczba
          slotow vt <= 49; S2-2 nie zmienia manifestu 21).

    NIE PATCHOWANE (swiadomie, poza S2-3):
        - 0x470CB0 (FUN_00470C50, pętla 0x42 po tablicach planowania osady
          this+0x280 stride 0x28 = 66 wpisow, koniec 0xCD0 w rekordzie 0xCF0):
          wymaga powiekszenia struktury planera (osobny etap, nie handel UI).
        - FUN_00455F86 (planer handlowy osady, 3 petle 0x42/0x35A0): jak wyzej.
        - 0x4C6BF7 (okno dobr jednostki 1..0x41) i 0x4C742F/CB/543 (okno
          towarow jednostki 30..55): inne okna (vtable 0x4F77A8 / 0x4F77F8),
          nie free-barter; wymagaja analizy tablic jednostki (can_produce/stan).
        - 0x4CB711/0x4CB82E/0x4CB9CD (cmp edi,0x38), 0x467417/467706/46E566/
          46E622/46E645, 0x46DB93: membership dobr specjalnych {16..23,56} /
          porownania id - NIE granice petli.

WERYFIKACJA
    python .ai\\scripts\\gen_phase2_s2_3.py            # verify
    python .ai\\scripts\\gen_phase2_s2_3.py --write    # wstaw/aktualizuj blok
"""
import re
import struct
import sys
from pathlib import Path

BASE = 0x400000
EXE = Path("CN.PLMOD.exe")
TABLE = Path("etapa_gen/patches_ext.h")

MARK_BEGIN = "/* === PHASE2-S2-3 === */"
MARK_END = "/* === KONIEC PHASE2-S2-3 === */"

CAVE = 0x4F2720
SITE_MEMSET = 0x4CB3DD
RET_MEMSET = 0x4CB3E3

# --- miejsca patchy: (VA_pola, rozmiar, oryginal_hex, nowe_hex, opis) --------
# VA_pola to adres VA bajtow, ktore podmieniamy (rva w tablicy = VA-BASE, off=0).
SITES = [
    # --- okno free-barter: ramka/list good <= 126 ---
    (0x4CB39D, 4, "4c020000", "18030000",
     "S2-3: builder okna handlu - ramka sub esp 0x24c -> 0x318 (lista 126 dwordow)"),
    (0x4CBE1F, 4, "4c020000", "18030000",
     "S2-3: builder okna handlu - epilog add esp 0x24c -> 0x318"),
    (0x4CB3F7, 4, "6c020000", "38030000",
     "S2-3: builder okna handlu - odczyt arg1 [esp+0x26c] -> [esp+0x338] (+0xCC ramki)"),
    (0x4CB400, 4, "70020000", "3c030000",
     "S2-3: builder okna handlu - odczyt arg2 [esp+0x270] -> [esp+0x33c] (+0xCC ramki)"),
    # --- okno free-barter: obiekt 0x4B8, receive +0x2B8, memset cave ---
    (0x4A8ED8, 4, "b4020000", "b8040000",
     "S2-3: alokacja okna handlu 0x2b4(->0x2b8) -> 0x4b8 (FUN_004A8A1E)"),
    (0x4AADF4, 4, "b4020000", "b8040000",
     "S2-3: alokacja okna handlu 0x2b4(->0x2b8) -> 0x4b8 (FUN_004AAA8B)"),
    (0x4CBABC, 4, "80010000", "b8020000",
     "S2-3: builder - lea receive disp32 +0x180 -> +0x2B8 (lea @0x4CBAB9)"),
    (0x4CC09E, 4, "84010000", "bc020000",
     "S2-3: handler msg 0x7EE - lea esi,[ebx+0x184] -> [ebx+0x2BC] (receive[1])"),
    (0x4CC0A4, 4, "f8feffff", "c0fdffff",
     "S2-3: handler msg 0x7EE - lea edi,[esi-0x108] -> [esi-0x240] (give[1]=+0x7C)"),
    (SITE_MEMSET, 6, "bb4402000053", "e93e73020090",
     "S2-3: builder memset - jmp do cave 0x4F2720 (0x444 B; ebx=0x244 przywrocony)"),
    (CAVE, 8, "0000000000000000", "bb4404000053bb44",
     "S2-3: cave 0x4F2720 - mov ebx,0x444; push ebx; mov ebx,0x244 [1/2]"),
    (CAVE + 8, 8, "0000000000000000", "020000e9b38cfdff",
     "S2-3: cave 0x4F2728 - mov ebx,0x244; jmp 0x4CB3E3 [2/2]"),
    # --- okno free-barter: listy 1..126 ---
    (0x4CB6B5, 1, "37", "7e",
     "S2-3: builder - init listy dobr 1..126 (cmp eax,0x37 @0x4CB6B3 -> 0x7E; nadpisuje S2a-b)"),
    (0x4CC0DE, 1, "37", "7e",
     "S2-3: handler msg 0x7EE - refresh wierszy 1..126 (cmp [ebp+0x14],0x37 -> 0x7E)"),
    # --- handel / transport AI ---
    (0x467608, 1, "37", "7e",
     "S2-3: FUN_0046733F wyszukiwarka A - petla dobr 0..126 (cmp [ebp-8],0x37 -> 0x7E)"),
    (0x46793C, 1, "37", "7e",
     "S2-3: FUN_00467617 wyszukiwarka B - petla dobr 0..126 (cmp [ebp-8],0x37 -> 0x7E)"),
    (0x46E59C, 1, "42", "7f",
     "S2-3: FUN_0046E52E walidacja barteru - petla dobr 1..126 (cmp edi,0x42; jl -> 0x7F)"),
    (0x467BFC, 1, "42", "7f",
     "S2-3: FUN_00467BCC czyszczenie ofert - petla dobr 0..126 (cmp edi,0x42; jl -> 0x7F)"),
    (0x46D07C, 1, "42", "7f",
     "S2-3: FUN_0046CFD2 pobranie z kontenera - petla dobr 0..126 (cmp [ebp-4],0x42; jl -> 0x7F)"),
    (0x46D176, 1, "42", "7f",
     "S2-3: FUN_0046D0AC skan nadwyzki kontenera - petla dobr 0..126 (cmp [ebp-4],0x42; jl -> 0x7F)"),
    (0x46D389, 1, "37", "7e",
     "S2-3: FUN_0046D265 wybor dobra w budynku - petla dobr 1..126 (cmp [ebp-4],0x37; jle -> 0x7E)"),
    (0x45FAFA, 4, "a0350000", "30670000",
     "S2-3: FUN_0045FA5C kandydaci z kontenera - goodtypes 0x35A0(66) -> 0x6730(127 rekordow)"),
]

# --- sygnatury strukturalne (VA, hex, opis) - bez zmian w S2-3 --------------
STRUCT = [
    (0x04CB396, "a16892560081ec4c020000", "builder: mov eax,[0x569268]; sub esp,0x24c"),
    (0x04CB3DD, "bb4402000053", "builder: mov ebx,0x244; push ebx (sprzed patcha)"),
    (0x04CB3E3, "8d7e70", "builder: lea edi,[esi+0x70] (cel powrotu cave)"),
    (0x04CB3F4, "8b84246c020000", "builder: mov eax,[esp+0x26c] (arg1)"),
    (0x04CB3FD, "8b842470020000", "builder: mov eax,[esp+0x270] (arg2)"),
    (0x04CB90D, "8d6cbe78", "builder: lea give ebp,[esi+edi*4+0x78] (bez zmian)"),
    (0x04CBAB9, "8dacbe80010000", "builder: lea receive ebp,[esi+edi*4+0x180]"),
    (0x04CB4CA, "898688020000", "builder: mov [esi+0x288],eax (S2a-b -> +0x2B4)"),
    (0x04CB6B3, "83f837", "builder: init listy good <= 0x37"),
    (0x04CC09C, "8db384010000", "handler: lea esi,[ebx+0x184] (receive[1])"),
    (0x04CC0A2, "8dbef8feffff", "handler: lea edi,[esi-0x108] (give[1])"),
    (0x04CC0DB, "837d1437", "handler: refresh good <= 0x37"),
    (0x04A8ED7, "68b4020000", "alokacja okna 1: push 0x2b4 (S2a-b -> 0x2b8)"),
    (0x04AADF3, "68b4020000", "alokacja okna 2: push 0x2b4 (S2a-b -> 0x2b8)"),
    (0x0467605, "837df837", "FUN_0046733F: cmp [ebp-8],0x37; jle (0..55 orig)"),
    (0x0467939, "837df837", "FUN_00467617: cmp [ebp-8],0x37; jle (0..55 orig)"),
    (0x046E59A, "83ff42", "FUN_0046E52E: cmp edi,0x42; jl"),
    (0x0467BFA, "83ff42", "FUN_00467BCC: cmp edi,0x42; jl"),
    (0x046D079, "837dfc42", "FUN_0046CFD2: cmp [ebp-4],0x42; jl"),
    (0x046D173, "837dfc42", "FUN_0046D0AC: cmp [ebp-4],0x42; jl"),
    (0x046D386, "837dfc37", "FUN_0046D265: cmp [ebp-4],0x37; jle"),
    (0x045FAF7, "817dfca0350000", "FUN_0045FA5C: cmp [ebp-4],0x35a0; jl (66 rekordow)"),
    (0x04F2710, "00000000000000000000000000000000", "cave 0x4F2710..0x4F272F wolne (16 B od 0x4F2720)"),
]

# --- membership / stale granice: NIE patchowac ------------------------------
NOT_BOUNDS = [
    (0x04CB711, "83ff38", "builder give: membership 0x38 (dobro 56) != granica petli"),
    (0x04CB82E, "83ff38", "builder receive: membership 0x38 (dobro 56) != granica petli"),
    (0x04CB9CD, "83ff38", "builder refresh: membership 0x38 (dobro 56) != granica petli"),
    (0x046E566, "83ff38", "FUN_0046E52E: membership 0x38 (dobro 56)"),
    (0x0467417, "83ff38", "FUN_0046733F: membership 0x38 (dobro 56)"),
    (0x0467706, "83fe38", "FUN_00467617: membership 0x38 (dobro 56)"),
    (0x0470CB0, "837dfc42", "FUN_00470C50: petla 66 po tablicach planera (osobny etap)"),
]

ENTRY_RE = re.compile(r"^\s*\{\s*0x([0-9A-Fa-f]+)\s*,\s*(\d+)\s*,\s*(\d+)")

# --- symulacja ukladu okna po S2-3 -----------------------------------------
OBJ = 0x4B8
GIVE_BASE = 0x78
RECV_BASE = 0x2B8       # S2-3 (bylo 0x180)
SCROLL = 0x2B4          # S2a-b
MEMSET_START = 0x70
MEMSET_LEN = 0x444
FRAME = 0x318           # sub esp
PUSHES = 0x10           # 4 pushi prologu
LIST_OFF = 0x130
GOODS_MIN, GOODS_MAX = 1, 126
CONTRACT_MIN, CONTRACT_MAX = 0x28C, 0x2B3  # rect1+ptr (0x28C..0x29F), rect2+ptr (0x2A0..0x2B3)

# 32-bit rel32 helper
def s32(v):
    return v - 0x100000000 if v & 0x80000000 else v


def rel32(src_va, next_va, dst_va):
    r = dst_va - next_va
    return struct.pack("<i", r)


def check_cave_encoding():
    errs = []
    site = bytes.fromhex("e93e73020090")
    if site[0] != 0xE9:
        errs.append("site: brak E9")
    rel = struct.unpack_from("<i", site, 1)[0]
    if SITE_MEMSET + 5 + rel != CAVE:
        errs.append("site: rel32 %+d != cel cave 0x%X" % (rel, CAVE))
    if site[5] != 0x90:
        errs.append("site: brak NOP na push ebx")
    c1 = bytes.fromhex("bb4404000053bb44")
    c2 = bytes.fromhex("020000e9b38cfdff")
    cave = c1 + c2
    if len(cave) != 16:
        errs.append("cave: dlugosc %d != 16" % len(cave))
    if cave[0:5] != b"\xbb\x44\x04\x00\x00":
        errs.append("cave: brak mov ebx,0x444")
    if cave[5] != 0x53:
        errs.append("cave: brak push ebx")
    if cave[6:11] != b"\xbb\x44\x02\x00\x00":
        errs.append("cave: brak mov ebx,0x244")
    if cave[11] != 0xE9:
        errs.append("cave: brak E9")
    rel2 = struct.unpack_from("<i", cave, 12)[0]
    if CAVE + 16 + rel2 != RET_MEMSET:
        errs.append("cave: rel32 %+d != powrot 0x%X" % (rel2, RET_MEMSET))
    return errs


def sim_layout():
    probs = []
    # 1. give[1..126] i receive[1..126] w obiekcie, bez kolizji z polami umow
    give_first = GIVE_BASE + GOODS_MIN * 4
    give_last = GIVE_BASE + GOODS_MAX * 4
    recv_first = RECV_BASE + GOODS_MIN * 4
    recv_last = RECV_BASE + GOODS_MAX * 4
    if give_first != 0x7C:
        probs.append("give[1] = +0x%X != +0x7C" % give_first)
    if give_last != 0x270:
        probs.append("give[126] = +0x%X != +0x270" % give_last)
    if give_last + 4 > CONTRACT_MIN:
        probs.append("give[126] +4 = +0x%X wchodzi na pola umow (+0x%X)"
                     % (give_last + 4, CONTRACT_MIN))
    if recv_first != 0x2BC:
        probs.append("receive[1] = +0x%X != +0x2BC" % recv_first)
    if recv_last != 0x4B0:
        probs.append("receive[126] = +0x%X != +0x4B0" % recv_last)
    if recv_last + 4 > OBJ:
        probs.append("receive[126] +4 = +0x%X poza obiektem 0x%X" % (recv_last + 4, OBJ))
    if RECV_BASE <= SCROLL + 4 - 1 and SCROLL + 4 > RECV_BASE:
        probs.append("receive naklada sie na scroll +0x%X" % SCROLL)
    if RECV_BASE < CONTRACT_MAX + 1:
        probs.append("receive base +0x%X wchodzi na pola umow (+0x28C..+0x%X)"
                     % (RECV_BASE, CONTRACT_MAX))
    # 2. scroll +0x2B4..0x2B7 nie koliduje z receive ani polami umow
    if SCROLL < CONTRACT_MAX + 1:
        probs.append("scroll +0x%X koliduje z polami umow" % SCROLL)
    if SCROLL + 4 != RECV_BASE:
        probs.append("scroll konczy sie na +0x%X, receive base +0x%X (oczekiwane styk)" % (SCROLL + 4, RECV_BASE))
    # 3. memset +0x70..+0x70+0x444-1 pokrywa receive[126]
    m_end = MEMSET_START + MEMSET_LEN
    if m_end != OBJ - 4:
        probs.append("memset konczy sie na +0x%X, oczekiwane +0x%X (0x4B4)" % (m_end, OBJ - 4))
    if recv_last + 4 > m_end:
        probs.append("receive[126]+4 = +0x%X poza memset (+0x%X)" % (recv_last + 4, m_end))
    if SCROLL + 4 > m_end:
        probs.append("scroll poza memset")
    # 4. lista dobr w ramce buildera: 126 dwordow konczy sie na S0
    total = FRAME + PUSHES
    list_end = LIST_OFF + (GOODS_MAX - GOODS_MIN + 1) * 4
    if list_end != total:
        probs.append("lista: 0x%X + %d*4 = 0x%X != ramka+push 0x%X"
                     % (LIST_OFF, GOODS_MAX - GOODS_MIN + 1, list_end, total))
    # 5. odczyty argumentow: stare offsety + (0x318-0x24c)=+0xCC
    if 0x26C + 0xCC != 0x338 or 0x270 + 0xCC != 0x33C:
        probs.append("bledny shift odczytow argumentow")
    # 6. handler: give/receive dla probek
    for g in (GOODS_MIN, 55, 66, 67, GOODS_MAX):
        b_give = GIVE_BASE + g * 4
        b_recv = RECV_BASE + g * 4
        h_give = (RECV_BASE + (g - 1) * 4) - (RECV_BASE - GIVE_BASE)  # esi - 0x240
        # esi(g) = RECV_BASE + g*4; edi = esi-0x240; dla g=1: 0x2BC-0x240=0x7C
        h_give = (RECV_BASE + g * 4) - 0x240
        h_recv = RECV_BASE + g * 4
        if h_give != b_give:
            probs.append("handler give[%d] = +0x%X != builder +0x%X" % (g, h_give, b_give))
        if h_recv != b_recv:
            probs.append("handler receive[%d] = +0x%X != builder +0x%X" % (g, h_recv, b_recv))
    if GIVE_BASE + 1 * 4 != (RECV_BASE + 1 * 4) - 0x240:
        probs.append("handler: esi-0x240 dla g=1 != give[1]")
    # 7. init listy 1..0x7E = 126 wpisow = GOODS_MAX
    if 0x7E != GOODS_MAX:
        probs.append("imm listy 0x7E != GOODS_MAX")
    return probs


def read_table():
    raw = TABLE.read_bytes()
    nl = "\r\n" if b"\r\n" in raw else "\n"
    return raw.decode("latin-1"), nl


def parse_entries(text):
    pat = re.compile(r"\{\s*0x([0-9A-Fa-f]+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*\{([^}]*)\}\s*,\s*\"((?:[^\"\\\\]|\\\\.)*)\"")
    out = []
    for m in pat.finditer(text):
        rva = int(m.group(1), 16)
        off = int(m.group(2))
        size = int(m.group(3))
        by = bytes(int(x, 16) for x in re.findall(r"0x([0-9A-Fa-f]{2})", m.group(4)))
        out.append((rva + off, size, by[:size], m.group(5)))
    return out


def entry_count(text):
    return sum(1 for l in text.splitlines() if ENTRY_RE.match(l))


def block_lines():
    lines = []
    lines.append("    " + MARK_BEGIN)
    lines.append("    /* S2-3 2026-12-21: HANDEL 67..126 - okno free-barter 127 dobr + petle AI")
    lines.append("       (A) okno free-barter (FUN_004CB396 + handler 0x7EE): receive")
    lines.append("       +0x180 -> +0x2B8 (za polami umow +0x28C..+0x2B3 i scrollem")
    lines.append("       +0x2B4), obiekt 0x4B8, give 1..126 (+0x7C..+0x270), receive")
    lines.append("       1..126 (+0x2BC..+0x4B0); ramka listy sub esp 0x24c -> 0x318")
    lines.append("       (+ korekta 2 odczytow arg [esp+0x26C/0x270] -> [0x338/0x33C]),")
    lines.append("       memset 0x244 -> 0x444 przez cave 0x4F2720 (ebx=0x244 przywrocony")
    lines.append("       dla 2x operator_new(0x244)), init/refresh list 1..126;")
    lines.append("       (B) petle handlu/transportu AI: FUN_0046733F, 00467617, 0046E52E,")
    lines.append("       00467BCC, 0046CFD2, 0046D0AC, 0046D265, 0045FA5C (goodtypes 127).")
    lines.append("       Nie patchowane: 0x470CB0/FUN_00455F86 (planer osady, wymaga")
    lines.append("       powiekszenia struktur), okna jednostki 0x4C6BF7/0x4C742F (inne")
    lines.append("       okna), stale 0x38 (membership dobr specjalnych {16..23,56}).")
    lines.append("       Dowody: .ai/tmp/s23/*, plan S2 par. 5.2; gen_phase2_s2_3.py. */")
    for va, size, orig, new, desc in SITES:
        data = bytes.fromhex(new)
        assert len(data) == size, (va, len(data), size)
        b = list(data) + [0] * (8 - len(data))
        bs = ", ".join("0x%02X" % x for x in b[:8])
        lines.append('    { 0x%07X, 0, %d, { %s }, "%s" },' % (
            va - BASE, size, bs, desc))
    lines.append("    " + MARK_END)
    return lines


def cmd_verify():
    exe = EXE.read_bytes()
    ok = True

    print("== 1. oryginalne bajty w CN.PLMOD.exe ==")
    for va, size, orig, new, desc in SITES:
        got = exe[va - BASE: va - BASE + size].hex()
        if got != orig:
            print("  MISMATCH @%07X: jest %s, oczekiwano %s (%s)" % (va, got, orig, desc))
            ok = False
    print("  sprawdzono %d miejsc (oryginal)" % len(SITES))

    print("== 2. dowody strukturalne (bez zmian) ==")
    for va, hexs, desc in STRUCT:
        n = len(hexs) // 2
        got = exe[va - BASE: va - BASE + n].hex()
        if got != hexs:
            print("  MISMATCH @%07X: jest %s, oczekiwano %s (%s)" % (va, got, hexs, desc))
            ok = False
    for va, hexs, desc in NOT_BOUNDS:
        n = len(hexs) // 2
        got = exe[va - BASE: va - BASE + n].hex()
        if got != hexs:
            print("  MISMATCH @%07X (nie-patchowac): jest %s, oczekiwano %s (%s)"
                  % (va, got, hexs, desc))
            ok = False
    print("  sprawdzono %d sygnatur + %d nie-patchowac" % (len(STRUCT), len(NOT_BOUNDS)))

    print("== 3. cave 0x4F2720: kod i skoki ==")
    errs = check_cave_encoding()
    for e in errs:
        print("  PROBLEM:", e)
        ok = False
    if not errs:
        print("  OK: site E9->0x4F2720 + NOP; cave mov ebx,0x444; push ebx; mov ebx,0x244; jmp 0x4CB3E3")

    print("== 4. symulacja ukladu okna po patchach (1..126) ==")
    probs = sim_layout()
    for p in probs:
        print("  PROBLEM:", p)
        ok = False
    if not probs:
        print("  OK: give[1..126]=+0x7C..+0x270, receive[1..126]=+0x2BC..+0x4B0,")
        print("      pola umow +0x28C..+0x2B3 i scroll +0x2B4 nietkniete, obiekt 0x4B8,")
        print("      memset +0x70..+0x4B3 (0x444), lista 126 dwordow konczy sie na S0,")
        print("      arg [esp+0x338/0x33C], handler give/receive zgodny z builderem")

    print("== 5. tabela patches_ext.h: efektywne bajty po nalozeniu ==")
    text, _ = read_table()
    ents = parse_entries(text)
    img = bytearray(exe)
    for a, s, b, d in ents:
        img[a:a + s] = b[:s]
    n_before = entry_count(text)
    has_own = MARK_BEGIN in text
    for va, size, orig, new, desc in SITES:
        got = img[va - BASE: va - BASE + size].hex()
        if got != new:
            print("  EFEKT MISMATCH @%07X: jest %s, oczekiwane %s (%s)" % (va, got, new, desc))
            if not has_own:
                print("             (blok S2-3 jeszcze nie wpisany - --write)")
            ok = False
    print("  wpisow w tabeli: %d (blok S2-3 %s)" % (n_before, "obecny" if has_own else "brak"))
    print("  pokrycie: %d miejsc S2-3" % len(SITES))

    print("== 6. nadpisywane wczesniejsze wpisy (kolejnosc = pozniejszy wygrywa) ==")
    n_own = len(SITES) if has_own else 0
    ents_prev = ents[:-n_own] if n_own else ents
    # kazdy wpis S2-3 jest na koncu tabeli (przed `};`), wiec ents[-n_own:] = S2-3
    for va, size, orig, new, desc in SITES:
        r = va - BASE
        prev_hits = []
        for a, s, b, d in ents_prev:
            if a < r + size and r < a + s:
                prev_hits.append((hex(a), s, b.hex(), d[:70]))
        if prev_hits:
            print("  @%07X:" % va)
            for h in prev_hits:
                print("     wczesniej: rva=%s size=%d bytes=%s '%s'" % h)

    print("== 7. kolizje z pozostalymi wpisami (poza celowymi nadpisaniami) ==")
    allowed_prev = {
        (0xCB6B5, 1), (0xCC0DE, 1), (0x67608, 1), (0x6793C, 1),
        (0x6E59C, 1), (0x67BFC, 1), (0x6D07C, 1), (0x6D176, 1),
        (0x6D389, 1), (0x5FAFA, 4), (0xA8ED8, 4), (0xAADF4, 4),
    }
    for a, s, b, d in ents_prev:
        for va, size, _, _, desc in SITES:
            r = va - BASE
            if a < r + size and r < a + s:
                if (a, s) not in allowed_prev:
                    print("  KOLIZJA @%07X z wpisem %07X..%07X (%s)" % (va, a, a + s, desc))
                    ok = False
    # kolizje wewnatrz bloku S2-3 (poza 2 kolejnymi polowkami cave)
    own = ents[-n_own:] if n_own else []
    for i in range(len(own)):
        for j in range(i + 1, len(own)):
            ai, si = own[i][0], own[i][1]
            aj, sj = own[j][0], own[j][1]
            if ai < aj + sj and aj < ai + si:
                print("  KOLIZJA WEWN. S2-3: %07X..%07X vs %07X..%07X"
                      % (ai, ai + si, aj, aj + sj))
                ok = False
    print("  sprawdzono %d wpisow tabeli" % len(ents))

    print("== 8. generowane wpisy S2-3 (%d) ==" % len(SITES))
    for va, size, orig, new, desc in SITES:
        print("    { 0x%07X, 0, %d, { %s }, \"%s\" }" % (
            va - BASE, size,
            ", ".join("0x%02X" % x for x in (list(bytes.fromhex(new)) + [0] * 8)[:8]),
            desc))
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
        raise SystemExit("BLAD: niekompletny blok S2-3 w patches_ext.h")

    pc = [i for i, ln in enumerate(lines) if ln.startswith("#define PATCH_COUNT")]
    if len(pc) != 1:
        raise SystemExit("BLAD: #define PATCH_COUNT wystapil %d razy" % len(pc))
    closes = [i for i in range(pc[0]) if lines[i].startswith("};")]
    if not closes:
        raise SystemExit("BLAD: brak `};` przed PATCH_COUNT")
    at = closes[-1]

    new = lines[:at] + block_lines() + lines[at:]
    TABLE.write_bytes(nl.join(new).encode("latin-1"))
    n_old = entry_count("\n".join(lines))
    n_new = entry_count("\n".join(new))
    print("zapisano %s: %d -> %d linii" % (TABLE, len(lines), len(new)))
    print("wpisow w tabeli: %d -> %d" % (n_old, n_new))


if __name__ == "__main__":
    if "--write" in sys.argv:
        cmd_write()
    else:
        sys.exit(cmd_verify())
