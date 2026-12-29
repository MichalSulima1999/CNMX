"""Etap D (D-f, D-a, D-c/D-d, Lsc, D-e, D-v) - generator i weryfikator patchy edytora.

Cel: Edytor podstawowy.exe / Remik's Editor.exe ma obslugiwac dobra i budynki
0..126 (jak gra po S2-3):
  - aktor: rekord 0x4A80 -> 0x7430, pula 0x5D200/0x5D204 -> 0x913C0/0x913C4,
    osie domow A/B: 0x2820 -> 0x4A80, 0x3126 -> 0x5F56 (+ formy 0x2808/0x310E),
  - rekord plemienia: 0x1AE08 -> 0x282F0, koniec tablicy 0x468D50 -> 0x697B60,
    allowhouse 0x515C -> 0x1AE08, needforhouse 0x5B24 -> 0x1AE87,
    per-house 0x14B38/0x14B3C/0x14B40/0x14C08 -> 0x1B87F/0x1B883/0x1B887/0x1B94F,
  - house_type: pula 0x151BC -> 0x30BDC (55 -> 127 rekordow), revmap/prodmap
    jako mapy bajtowe 127, odczyty revmap przez stuby movsx w cave,
  - parser houses.ini: ramka/tablica 0x108 -> 0x1FC w FUN_00456CEF/00471FBF,
    zapisy dword -> byte, rep stosd -> rep stosb,
  - humanjobexperiencetypes.ini: tablica per-job 56 -> 127 rekordow (0x2c),
    imm32 @0x47B060 0x9A0 -> 0x15D4 (bez tego OOB 0x47B2BB przy typie 71/zawodzie 56),
  - guardy 0x37/0x38 -> 0x7E/0x7F, guardy dobr 0x42 -> 0x7F (wrapper + parser
    tribetypes), limity 0x42 -> 0x7F / 0x7E w parserze houses.
  - Etap D / D-a (identyfikatory dobr 0..126):
    * goodgraphics.ini (FUN_00449D5B): tablica ikon 0x108 -> 0x1FC (E1) +
      guard logicgood 0x42 -> 0x7F (E2),
    * odczyt ikon w FUN_0043C663 case 0xA (0x43CAB2): guard 0x42 -> 0x7F
      (bez tego NULL-deref dla dobr 66..126),
    * goodtypes.ini (FUN_0047AA94): alokacja+memset 0x35A0 -> 0x6730 (E3a) +
      guard id dobra 0x42 -> 0x7F (E3b),
    * rozwiazywacz nazwa->id (FUN_00455E54): petla 0x35A0 -> 0x6730 (E4).
  - Etap D / D-c (pojazdy 0..126) + D-d (tradeagreement 1..126):
    * E5/E5b: vehicletype revmap bajtowa 127 B (push 0x7F + rep stosb),
    * E6: logicgood 1..126 (flagi 67..126 w martwej strefie +0xF7..+0x132,
      zapis/odczyt revmap bajtowo przez cave 0x4DE840..0x4DE888),
    * E7: zapis staticobjects.inc dla dobr pojazdu 0..126 (+ cave flagi),
    * E9: etykiety ladunku pojazdu 0..126 (guard max 66 wpisow w local_39c),
    * E8 (D-d): tradeagreement 1..126 (0x430CF0/0x430CFC: 0x37 -> 0x7E).
  - Etap D / Lsc (landscapetypes edytora 0..126):
    * FUN_004742df: alloc+memset 0x35A0 -> 0x4D64 (88 -> 127 rekordow x 0x9C),
      init loop 0x58 -> 0x7F, parser guard uVar4 < 0x58 -> 0x7F.
      Bez tego sterty z LT >= 88 (coal 88, textile 89, saltpeter 90) sa
      niewidoczne w tabeli i nie da sie ich postawic w oknie "Lsc".
  - Etap D / D-e (tribetypes.ini: job 0..56, dobra 0..126):
    * rekord plemienia 0x282F0 -> 0x2A280, pool 0x697B60 -> 0x6EA900;
      ogon: allowjob 57 B, allowgood/allowequip 127 B, allowvehicle 7 B,
      needforjob 57, needforgood/needforequip 127, trainforgood 127,
      prodmap 127 (jobDefaultGood / jobEnablesGood / toProduceGoodNeedHouse);
    * aktor 0x7430 -> 0xC790, pula 0x913C0/0x913C4 -> 0xF9740/0xF9744;
      jobs B + dobra A/A2/B na 0x7430/0x8906/0x9DDC/0xB2B2 (wiersz 0x7F),
      setatomic +0x20 rozszerzone do 57 jobow (init 0x1420 -> 0x147C dwords);
    * parser/konsumenci: granice job 0x38 -> 0x39, dobra 0x42 -> 0x7F,
      stride 0x38/0x42 -> 0x7F, stale plemienia 0x6B82 -> 0xA8A0 i
      pochodne aktora 0x12A0 -> 0x31E4 / 0x12A00 -> 0x31E40 / 0x185EA.
    * celowo bez zmian: FUN_004A112B (0x4A130A/0x4A137D) - bufor 66 entries
      `this+0x71C`; petla dobr 0..65 (pelne 127 byloby OOB).
  - Etap D / D-v (pojazdy typ 1 "Wozek Reczny" i typ 2 "Zaprzeg" w edytorze map):
    * FUN_0042CE1A (0x42CE21 typ 1, 0x42CE2B typ 2): typy 1 i 2 nie sa juz
      odrzucane przed szukaniem w jobgraphics (74 23 / 74 19 -> 90 90), dzieki
      czemu sa na liscie dialogu 152;
    * FUN_0041F4D0 (0x41F550): filtr listy typow {3,5} -> {1,2,3,5} przez cave;
    * FUN_0042CE92 (0x42CEAE): sprawdzenie postawienia dla typow 1 i 2 przez
      cave (teren == 1, jak katapulta, bez petli footprintu bo logicsize 0),
      reszta typow bez zmian -> oryginalny FUN_0042CED2.
    * Typ 2 ("Zaprzeg", wewnetrznie "oxcart") to wlasnie woz z wołem - mapa
      statyczna w grze/edytorze rozwiazuje "oxcart" na indeks 2 (pierwsze
      trafienie w FUN_00455E0E), a typ 2 ma palete jobgraphics "oxcart".
      Typ 6 ("Woz") ma to samo name "oxcart" i jest tylko stanem przejsciowym
      przed transformacja (logictransformvehicleType 2); nie wystawiamy go,
      bo zapis setvehicle nie odroznia go od typu 2.

Wynik: wpisy w etapd/src/patches.h (D-f + D-a + D-c/D-d + Lsc + D-e + D-v, --verify OK).

Uzycie:
  python .ai\\scripts\\gen_editor_df.py            # lista + kontrola bajtow
  python .ai\\scripts\\gen_editor_df.py --write    # zapisz tabele do etapd/src/patches.h
  python .ai\\scripts\\gen_editor_df.py --verify   # naloz tabele i sprawdz kod
"""
import re
import struct
import sys

import capstone
import pefile
from capstone.x86 import X86_OP_IMM, X86_OP_MEM

sys.stdout.reconfigure(encoding='utf-8')

ROOT = r'G:\Games\CnMod 1.2'
EXE = ROOT + r'\Edytor podstawowy.exe'
PATCHES = ROOT + r'\etapd\src\patches.h'
BASE = 0x400000

# Cave: ostatnia strona .text edytora (VA 0x4DE7F4..0x4DF000 = zera, brak refow).
CAVE_A = 0xDE800   # movsx eax, byte [ecx+edx+0x37C]  (0x457C9A)
CAVE_B = 0xDE810   # movsx eax, byte [eax+ecx+0x37C]  (0x4867DF, 0x486823)
CAVE_C = 0xDE820   # movsx eax, byte [ecx+0x38D]       (0x457CBF, revmap[17])
CAVE_D = 0xDE828   # movsx eax, byte [ecx+0x38C]       (0x457CC7, revmap[16])

# Cave D-c: vehicletype revmap bajtowa 127 + flagi 67..126 w +0xF7..+0x132 + E9 guard
CAVE_DC_SETFLAG = 0xDE840  # z 0x45FCCC (5 B jmp)
CAVE_DC_REVMAP  = 0xDE860  # z 0x474A91 (7 B jmp+2nop)
CAVE_DC_REV17   = 0xDE870  # z 0x474AB3 (6 B call+nop)
CAVE_DC_REV16   = 0xDE880  # z 0x474ABB (6 B call+nop)
CAVE_DC_CHKFLAG = 0xDE890  # z 0x46AA35 (5 B jmp)
CAVE_DC_E9GUARD = 0xDE8B0  # z 0x44D2E0 (7 B jmp+2nop)

# Cave D-v: odblokowanie pojazdow typu 1 (Wozek Reczny) i 2 (Zaprzeg) w edytorze map
CAVE_DV_FILTER = 0xDE900  # z 0x41F550 (5 B jmp) - filtr listy {1,2,3,5}
CAVE_DV_CHECK  = 0xDE920  # z 0x42CEAE (5 B call) - sprawdzenie postawienia typow 1 i 2

# --- Etap D / D-e (tribetypes.ini: job 0..56, dobra 0..126, domy 0..126) ---
# Rekord plemienia po D-f ma stride 0x282F0 (pola 0..0x282EF). D-e doklada ogon
# z rozszerzonymi tablicami (job 56 -> 57 wpisow, dobra 66 -> 127 wpisow).
NEW_REC_SIZE   = 0x2A280
NEW_REC_DWORD  = NEW_REC_SIZE // 4            # 0xA8A0 (dawny 0x6B82)
NEW_REC_POOL   = 42 * NEW_REC_SIZE            # 0x6EA900
NEW_ALLOWJOB   = 0x282F0                      # 57 B
NEW_ALLOWGOOD  = 0x2832C                      # 127 B
NEW_ALLOWEQUIP = 0x283AC                      # 127 B
NEW_ALLOWVEHICLE = 0x2842C                    # 7 B (przeniesione z +0x5193)
NEW_NEEDFORJOB = 0x28434                      # 57 * 0x14 = 0x474
NEW_NEEDFORGOOD = 0x288A8                     # 127 * 0x14 = 0x9EC
NEW_NEEDFOREQUIP = 0x29294                    # 127 * 0x14 = 0x9EC
NEW_TRAINFORGOOD = 0x29C80                    # 127 * 4 = 0x1FC
NEW_PRODMAP    = 0x29E7C                      # 127 * 8 = 0x3F8
assert NEW_PRODMAP + 127 * 8 <= NEW_REC_SIZE
# setatomic zostaje na +0x20 (56->57 jobow = 57*0x5c dwordow = 0x147C), a jego
# dawny obszar 0x50A0..0x5210 jest po przeniesieniu allow*/needforjob wolny.

# Aktor: po D-f stride 0x7430 (domy A/B na 0x4A80/0x5F56). D-e przenosi
# jobs B i dobra A/A2/B na ogon, wszystkie wiersze 42*0x7F = 0x14D6 B.
ARR_N = 42
NEW_ROW_STRIDE = 0x7F
ARR_SIZE = ARR_N * NEW_ROW_STRIDE              # 0x14D6
NEW_JOBS_B    = 0x7430
NEW_GOODS_A   = NEW_JOBS_B + ARR_SIZE          # 0x8906
NEW_GOODS_A2  = NEW_GOODS_A + ARR_SIZE         # 0x9DDC
NEW_GOODS_B   = NEW_GOODS_A2 + ARR_SIZE        # 0xB2B2
NEW_ACTOR_SIZE = (NEW_GOODS_B + ARR_SIZE + 15) & ~15  # 0xC790
NEW_ACTOR_DWORD = NEW_ACTOR_SIZE // 4          # 0x31E4
NEW_ACTOR_POOL = 20 * NEW_ACTOR_SIZE           # 0xF9740
assert NEW_ROW_STRIDE == 127

# Mechaniczne podstawienia operandow (imm/disp, 4 B) w calym .text.
MECH = [
    (0x4A80, NEW_ACTOR_SIZE, 180, 'aktor stride 0x4A80 -> 0xC790 (D-e)'),
    (0x5D200, NEW_ACTOR_POOL, 28, 'aktor pool 0x5D200 -> 0xF9740 (D-e)'),
    (0x5D204, NEW_ACTOR_POOL + 4, 5, 'aktor pool end 0x5D204 -> 0xF9744 (D-e)'),
    (0x1AE08, NEW_REC_SIZE, 25, 'tribe record stride 0x1AE08 -> 0x2A280 (D-e)'),
    (0x468D50, NEW_REC_POOL, 2, 'tribe pool end 0x468D50 -> 0x6EA900 (D-e)'),
    (0x2820, 0x4A80, 9, 'aktor house axis A 0x2820 -> 0x4A80'),
    (0x3126, 0x5F56, 7, 'aktor house axis B 0x3126 -> 0x5F56'),
    (0x2808, 0x4A68, 1, 'aktor house axis A (base+0x18) 0x2808 -> 0x4A68'),
    (0x310E, 0x5F3E, 2, 'aktor house axis B (base+0x18) 0x310E -> 0x5F3E'),
    (0x515C, 0x1AE08, 2, 'allowhouse 0x515C -> 0x1AE08'),
    (0x5B24, 0x1AE87, 2, 'needforhouse 0x5B24 -> 0x1AE87'),
    (0x14B38, 0x1B87F, 6, 'per-house job list 0x14B38 -> 0x1B87F'),
    (0x14B3C, 0x1B883, 1, 'per-house good count 0x14B3C -> 0x1B883'),
    (0x14B40, 0x1B887, 1, 'per-house job values 0x14B40 -> 0x1B887'),
    (0x14C08, 0x1B94F, 1, 'per-house good values 0x14C08 -> 0x1B94F'),
    (0x151BC, 0x30BDC, 6, 'house_type pool size 0x151BC -> 0x30BDC'),
]
MECH_TOTALS = {old: cnt for old, _, cnt, _ in MECH}

# Jawne wpisy: (VA instr, off, size, old_hex, new_hex, desc).
# Uwaga: old_hex/new_hex to ciag bajtow pola (size B), nie cala instrukcja.
RAW_SITES = [
    # --- istniejace limity + house 0x37 -> 0x7F (0x7E dla petli 0..126) ---
    (0x41DF9C, 2, 1, '37', '7E', 'editor: house link loop 1 (0..126)'),
    (0x41EDF4, 2, 1, '37', '7E', 'editor: house link loop 2 (0..126)'),
    (0x40A648, 2, 1, '38', '7F', 'editor: field +0x2018 guard (0..126)'),
    (0x456729, 3, 4, '37000000', '7F000000', 'houses.ini: init 127 house_type records'),
    (0x4567ED, 2, 1, '37', '7F', 'houses.ini: house_type index guard 0..126'),
    (0x456C96, 3, 1, '37', '7F', 'houses.ini: house_type loop bound 127 (1)'),
    (0x456CE4, 2, 1, '37', '7F', 'houses.ini: house_type loop bound 127 (2)'),
    (0x4586FE, 2, 1, '37', '7F', 'FUN_004586C1: house axis stride 0x37 -> 0x7F'),
    (0x4602A5, 2, 1, '37', '7F', 'tribetypes: toProduceGoodNeedHouse house guard'),
    (0x460310, 2, 1, '37', '7F', 'tribetypes: allowhouse house guard'),
    (0x460375, 2, 1, '37', '7F', 'tribetypes: per-house good list house guard'),
    (0x4605DE, 2, 1, '37', '7F', 'tribetypes: per-house job list house guard'),
    (0x46065D, 2, 1, '37', '7F', 'tribetypes: jobEnablesHouse house guard'),
    (0x4608AF, 2, 1, '37', '7F', 'tribetypes: needforhouse house guard'),
    (0x463050, 2, 1, '37', '7F', 'FUN_004628DC ctor: house guard'),
    (0x463069, 2, 1, '37', '7F', 'FUN_004628DC ctor: house stride'),
    (0x4631CE, 2, 1, '37', '7F', 'FUN_004628DC ctor: house loop guard'),
    (0x46332E, 2, 1, '37', '7F', 'FUN_00463323: house axis stride 0x37 -> 0x7F'),
    (0x4634A0, 3, 4, '37000000', '7F000000', 'FUN_0046345A: house axis stride init 0x7F'),
    (0x46353A, 2, 1, '37', '7F', 'FUN_0046345A: allowhouse loop 0..126'),
    (0x46369C, 2, 1, '37', '7F', 'FUN_0046345A: allowhouse copy loop 0..126'),
    (0x4636C7, 3, 1, '37', '7F', 'FUN_0046345A: house stride step 0x7F'),
    (0x46D2AA, 2, 1, '37', '7F', 'FUN_0046D291: house axis stride (1)'),
    (0x46D348, 2, 1, '37', '7F', 'FUN_0046D291: house axis stride (2)'),
    (0x47C145, 2, 1, '37', '7F', 'FUN_0047BEF6: house axis A stride'),
    (0x47C385, 2, 1, '37', '7F', 'FUN_0047BEF6: house axis B stride'),
    (0x47C9CD, 2, 1, '37', '7F', 'FUN_0047C7A7: house axis A stride'),
    (0x47CC28, 2, 1, '37', '7F', 'FUN_0047C7A7: house axis B stride'),
    (0x4A13CF, 2, 1, '37', '7F', 'FUN_004A112B: house axis stride 0x37 -> 0x7F'),

    # --- parser houses.ini: mapy bajtowe, rep stosb, limity ---
    (0x456804, 1, 1, '42', '7F', 'houses.ini: revmap init count push 0x7F (pop ecx)'),
    (0x456810, 0, 2, 'F3AB', 'F3AA', 'houses.ini: rep stosd -> rep stosb (revmap/prodmap)'),
    (0x456B4D, 2, 1, '42', '7E', 'houses.ini: logicstock entry good guard <= 0x7E'),
    (0x456B72, 0, 7, '8984BE7C030000', '88843E7C030000',
     'houses.ini: revmap store dword -> byte [esi+edi+0x37C]'),
    (0x456BF2, 2, 1, '42', '7F', 'houses.ini: prodmap good guard < 0x7F'),
    (0x456C0A, 0, 7, '898C86D8040000', '888C06D8040000',
     'houses.ini: prodmap store dword -> byte [esi+eax+0x4D8]'),
    (0x456CF2, 2, 4, '08010000', 'FC010000',
     'FUN_00456CEF: sub esp, 0x108 -> 0x1FC (int[127] per house)'),
    (0x456DE4, 2, 4, 'F8FEFFFF', '04FEFFFF',
     'FUN_00456CEF: lea ecx,[ebp-0x108] -> [ebp-0x1FC]'),
    (0x456E32, 3, 4, 'F8FEFFFF', '04FEFFFF',
     'FUN_00456CEF: lea eax,[ebp+eax*4-0x108] -> -0x1FC'),
    (0x456E97, 3, 4, 'F8FEFFFF', '04FEFFFF',
     'FUN_00456CEF: lea edi,[ebp+ebx*4-0x108] -> -0x1FC'),
    (0x456EC3, 2, 1, '42', '7F', 'FUN_00456CEF: loop good 0x42 -> 0x7F'),
    (0x471FC6, 1, 4, '08010000', 'FC010000',
     'FUN_00471FBF: memset count 0x108 -> 0x1FC'),

    # --- humanjobexperiencetypes.ini: tablica per-job 56 -> 127 rekordow (0x2c) ---
    (0x47B060, 1, 4, 'A0090000', 'D4150000',
     'humanjobexperiencetypes: per-job table 56 -> 127 entries (alloc+memset 0x9A0 -> 0x15D4)'),

    # --- parser tribetypes.ini: guardy dobr 0x42 -> 0x7F ---
    (0x4602AE, 2, 1, '42', '7F', 'tribetypes: toProduceGoodNeedHouse good guard 0..126'),
    (0x46038B, 2, 1, '42', '7F', 'tribetypes: per-house good list good guard 0..126'),
    (0x4604DA, 2, 1, '42', '7F', 'tribetypes: jobDefaultGood good guard 0..126'),

    # --- wrappery dobr: guard 0x42 -> 0x7F ---
    (0x457664, 2, 1, '42', '7F', 'editor: good wrapper guard 1 (0x45765C)'),
    (0x4576F7, 2, 1, '42', '7F', 'editor: good wrapper guard 2 (0x4576EF)'),
    (0x4577A8, 2, 1, '42', '7F', 'editor: good wrapper guard 3 (0x45779B)'),
    (0x4579D0, 4, 1, '42', '7F', 'editor: good wrapper guard 4 (0x4579C4)'),
    (0x457CD0, 4, 1, '42', '7F', 'editor: good wrapper guard 5 (0x457CD0)'),
    (0x457CF7, 4, 1, '42', '7F', 'editor: good wrapper guard 6 (0x457CF7)'),
    (0x457D1E, 4, 1, '42', '7F', 'editor: good wrapper guard 7 (0x457D1E)'),

    # --- Etap D / D-a: identyfikatory dobr (0..126) ---
    (0x43CAB2, 2, 1, '42', '7F', 'D-a E1b: FUN_0043C663 case 0xA icon lookup guard < 0x7F (NULL-deref fix)'),
    (0x449D8B, 1, 4, '08010000', 'FC010000', 'D-a E1: goodgraphics.ini icon table 0x108 -> 0x1FC (127 dwords)'),
    (0x449E4B, 2, 1, '42', '7F', 'D-a E2: goodgraphics.ini logicgood guard < 0x7F (0..126)'),
    (0x455E78, 2, 4, 'A0350000', '30670000', 'D-a E4: FUN_00455E54 name->good id loop 0x35A0 -> 0x6730 (127 records)'),
    (0x47AAC4, 1, 4, 'A0350000', '30670000', 'D-a E3a: goodtypes.ini table alloc+memset 0x35A0 -> 0x6730 (127 x 0xD0)'),
    (0x47AB55, 2, 1, '42', '7F', 'D-a E3b: goodtypes.ini good id guard < 0x7F (1..126)'),

    # --- Etap D / D-c: pojazdy (vehicletype revmap bajtowa 127 + flagi 67..126 + E7 + E9) ---
    (0x45FA93, 1, 1, '42', '7F', 'D-c E5: vehicletypes revmap init push 0x7F (127 B)'),
    (0x45FA9E, 0, 2, 'F3AB', 'F3AA', 'D-c E5b: vehicletypes revmap rep stosd -> rep stosb'),
    (0x45FCC3, 2, 1, '37', '7E', 'D-c E6a: vehicletypes logicgood guard <= 0x7E (1..126)'),
    (0x45FCD4, 0, 4, '894C8678', '884C0678', 'D-c E6c: vehicletypes revmap store dword -> byte [esi+eax+0x78]'),
    (0x46AA70, 2, 1, '37', '7E', 'D-c E7: staticobjects.inc vehicle goods loop <= 0x7E (0..126)'),

    # --- Etap D / D-d: handel (tradeagreement 1..126) ---
    (0x430CF0, 2, 1, '37', '7E', 'D-d E8a: tradeagreement good1 guard <= 0x7E (1..126)'),
    (0x430CFC, 2, 1, '37', '7E', 'D-d E8b: tradeagreement good2 guard <= 0x7E (1..126)'),

    # --- Etap D / Lsc: landscapetypes edytora 0..126 (sterty LT 88..90) ---
    # FUN_004742df: alloc+memset wspolny esi 0x35A0 (88x0x9C) -> 0x4D64 (127x0x9C),
    # petla init 0x58 -> 0x7F, guard parsera uVar4 < 0x58 -> 0x7F.
    (0x474310, 1, 4, 'a0350000', '644d0000',
     'Lsc: landscapetypes alloc/memset 127 x 0x9C (0x4D64)'),
    (0x47432A, 3, 4, '58000000', '7F000000',
     'Lsc: landscapetypes init 127 rekordow'),
    (0x4743F4, 2, 1, '58', '7F',
     'Lsc: landscapetypes parser guard < 0x7F'),
]

# Mostki do stubow revmap: (VA, dlugosc, old_hex, cel cave rva, opis)
BRIDGES = [
    (0x457C9A, 7, '8B84917C030000', CAVE_A, 'reader revmap -> stub A'),
    (0x457CBF, 6, '8B81C0030000', CAVE_C, 'reader revmap slot17 -> stub C'),
    (0x457CC7, 6, '8B81BC030000', CAVE_D, 'reader revmap slot16 -> stub D'),
    (0x4867DF, 7, '8B84887C030000', CAVE_B, 'reader revmap 0x4867DF -> stub B'),
    (0x486823, 7, '8B84887C030000', CAVE_B, 'reader revmap 0x486823 -> stub B'),
    (0x474AB3, 6, '8B80BC000000', CAVE_DC_REV17, 'D-c E6e: vt revmap[17] -> stub'),
    (0x474ABB, 6, '8B80B8000000', CAVE_DC_REV16, 'D-c E6f: vt revmap[16] -> stub'),
]

# Stuby w cave: (rva, bajty, opis)
STUBS = [
    (CAVE_A, bytes.fromhex('0FBE84117C030000'),
     'stub A: movsx eax, byte [ecx+edx+0x37C]'),
    (CAVE_B, bytes.fromhex('0FBE84087C030000'),
     'stub B: movsx eax, byte [eax+ecx+0x37C]'),
    (CAVE_C, bytes.fromhex('0FBE818D030000'),
     'stub C: movsx eax, byte [ecx+0x38D] (revmap[17])'),
    (CAVE_D, bytes.fromhex('0FBE818C030000'),
     'stub D: movsx eax, byte [ecx+0x38C] (revmap[16])'),
    (CAVE_DC_REV17, bytes.fromhex('0FBE8089000000'),
     'D-c stub vt rev17: movsx eax, byte [eax+0x89]'),
    (CAVE_DC_REV16, bytes.fromhex('0FBE8088000000'),
     'D-c stub vt rev16: movsx eax, byte [eax+0x88]'),
]


def _jmp32(from_rva, to_rva):
    return b'\xE9' + struct.pack('<i', to_rva - (from_rva + 5))


def _call32(from_rva, to_rva):
    return b'\xE8' + struct.pack('<i', to_rva - (from_rva + 5))


def _emit_chunked(entries, rva, data, desc):
    off = 0
    part = 1
    total = (len(data) + 7) // 8
    while off < len(data):
        chunk = data[off:off + 8]
        entries.append((rva + off, 0, len(chunk), bytes(len(chunk)), chunk,
                        '%s [%d/%d]' % (desc, part, total)))
        off += len(chunk)
        part += 1


def build_dc_caves():
    """Buduje (site_patches, caves) dla D-c (vehicletype flagi + revmap + E7 + E9)."""
    # 1) CAVE_DC_SETFLAG: z 0x45FCCC (5 B) -> powrot 0x45FCD1
    #    cmp eax,0x42; jg .hi; mov byte [eax+esi+0x2c],1; jmp back
    #    .hi: mov byte [eax+esi+0xb4],1; jmp back
    c_set = bytearray(b'\x83\xF8\x42\x7F\x0A\xC6\x44\x30\x2C\x01')
    c_set += _jmp32(CAVE_DC_SETFLAG + len(c_set), 0x45FCD1 - BASE)
    hi_off = len(c_set)
    assert hi_off == 15
    c_set[4] = hi_off - 5  # jg offset = 10
    c_set += b'\xC6\x84\x30\xB4\x00\x00\x00\x01'
    c_set += _jmp32(CAVE_DC_SETFLAG + len(c_set), 0x45FCD1 - BASE)

    # 2) CAVE_DC_REVMAP: z 0x474A91 (7 B) -> powrot 0x474A98
    #    movsx edx, byte [eax+ecx+0x78]; cmp edx,-1; jmp back
    c_rev = bytearray(b'\x0F\xBE\x54\x08\x78\x83\xFA\xFF')
    c_rev += _jmp32(CAVE_DC_REVMAP + len(c_rev), 0x474A98 - BASE)

    # 3) CAVE_DC_CHKFLAG: z 0x46AA35 (5 B) -> powrot 0x46AA3A
    #    cmp ebx,0x42; jg .hi; cmp byte [eax+ebx+0x2c],0; jmp back
    #    .hi: cmp byte [eax+ebx+0xb4],0; jmp back
    c_chk = bytearray(b'\x83\xFB\x42\x7F\x0A\x80\x7C\x18\x2C\x00')
    c_chk += _jmp32(CAVE_DC_CHKFLAG + len(c_chk), 0x46AA3A - BASE)
    hi_off = len(c_chk)
    assert hi_off == 15
    c_chk[4] = hi_off - 5  # jg offset = 10
    c_chk += b'\x80\xBC\x18\xB4\x00\x00\x00\x00'
    c_chk += _jmp32(CAVE_DC_CHKFLAG + len(c_chk), 0x46AA3A - BASE)

    # 4) CAVE_DC_E9GUARD: z 0x44D2E0 (7 B: inc ebx; cmp ebx,0x42; mov [ebp-4],ebx)
    #    cmp dword [ebp+8], 0x42; jae .full; inc ebx; mov [ebp-4],ebx; cmp ebx,0x7f; jmp 0x44D2E7
    #    .full: jmp 0x44D2E9
    c_e9 = bytearray(b'\x83\x7D\x08\x42\x73\x0C\x43\x89\x5D\xFC\x83\xFB\x7F')
    c_e9 += _jmp32(CAVE_DC_E9GUARD + len(c_e9), 0x44D2E7 - BASE)
    full_off = len(c_e9)
    c_e9[5] = full_off - 6  # jae offset
    c_e9 += _jmp32(CAVE_DC_E9GUARD + len(c_e9), 0x44D2E9 - BASE)

    site_patches = [
        (0x45FCCC - BASE, 0, 5, bytes.fromhex('C644302C01'),
         _jmp32(0x45FCCC - BASE, CAVE_DC_SETFLAG),
         'D-c E6b: vt logicgood set flag -> cave (0..126)'),
        (0x474A91 - BASE, 0, 7, bytes.fromhex('8B54887883FAFF'),
         _jmp32(0x474A91 - BASE, CAVE_DC_REVMAP) + b'\x90\x90',
         'D-c E6d: FUN_00474A88 vt revmap movsx -> cave'),
        (0x46AA35 - BASE, 0, 5, bytes.fromhex('807C182C00'),
         _jmp32(0x46AA35 - BASE, CAVE_DC_CHKFLAG),
         'D-c E7b: staticobjects.inc vt flag check -> cave (0..126)'),
        (0x44D2E0 - BASE, 0, 7, bytes.fromhex('4383FB42895DFC'),
         _jmp32(0x44D2E0 - BASE, CAVE_DC_E9GUARD) + b'\x90\x90',
         'D-c E9: FUN_0044D148 cargo loop 0..126 (guard 66) -> cave'),
    ]
    caves = [
        (CAVE_DC_SETFLAG, bytes(c_set), 'D-c cave: vt logicgood set flag'),
        (CAVE_DC_REVMAP,  bytes(c_rev), 'D-c cave: vt revmap movsx'),
        (CAVE_DC_CHKFLAG, bytes(c_chk), 'D-c cave: vt logicgood check flag'),
        (CAVE_DC_E9GUARD, bytes(c_e9),  'D-c cave: E9 cargo loop 0..126 guard 66'),
    ]
    return site_patches, caves


def build_dv_caves():
    """Buduje (site_patches, caves) dla D-v (typy 1 Wozek Reczny i 2 Zaprzeg)."""
    # 1) CAVE_DV_FILTER: z 0x41F550 (5 B) -> powrot allow 0x41F55A / skip 0x41F5A2
    #    cmp ebx,5; je allow; cmp ebx,3; je allow; cmp ebx,1; je allow;
    #    cmp ebx,2; je allow; jmp skip; allow: jmp 0x41F55A
    c_fil = bytearray(b'\x83\xFB\x05\x74\x14'
                      b'\x83\xFB\x03\x74\x0F'
                      b'\x83\xFB\x01\x74\x0A'
                      b'\x83\xFB\x02\x74\x05')
    assert len(c_fil) == 20
    c_fil += _jmp32(CAVE_DV_FILTER + len(c_fil), 0x41F5A2 - BASE)
    assert len(c_fil) == 25
    c_fil += _jmp32(CAVE_DV_FILTER + len(c_fil), 0x41F55A - BASE)
    assert len(c_fil) == 30

    # 2) CAVE_DV_CHECK: z 0x42CEAE (5 B call) -> powrot 0x42CEB3.
    #    [esp+4]=tile, [esp+8]=typ; typ==1 lub typ==2: teren (FUN_0045AE55)
    #    == 1 -> ret 8, inaczej oryginalny FUN_0042CED2 (jmp).
    c_chk = bytearray(b'\x8B\x44\x24\x08')        # mov eax,[esp+8]
    c_chk += b'\x83\xF8\x01'                       # cmp eax,1
    c_chk += b'\x74\x05'                           # je land (offset 14)
    c_chk += b'\x83\xF8\x02'                       # cmp eax,2
    c_chk += b'\x75\x1D'                           # jne orig (offset 43)
    assert len(c_chk) == 14
    c_chk += b'\xFF\x74\x24\x04'                   # push dword [esp+4] (tile)
    assert len(c_chk) == 18
    c_chk += _call32(CAVE_DV_CHECK + len(c_chk), 0x4537C9 - BASE)
    assert len(c_chk) == 23
    c_chk += b'\x59'                               # pop ecx
    c_chk += b'\x8B\xC8'                           # mov ecx,eax
    assert len(c_chk) == 26
    c_chk += _call32(CAVE_DV_CHECK + len(c_chk), 0x45AE55 - BASE)
    assert len(c_chk) == 31
    c_chk += b'\x83\xF8\x01'                       # cmp eax,1
    c_chk += b'\x0F\x94\xC0'                       # sete al
    c_chk += b'\x0F\xB6\xC0'                       # movzx eax,al
    c_chk += b'\xC2\x08\x00'                       # ret 8
    assert len(c_chk) == 43
    c_chk += _jmp32(CAVE_DV_CHECK + len(c_chk), 0x42CED2 - BASE)
    assert len(c_chk) == 48

    site_patches = [
        (0x42CE21 - BASE, 0, 2, bytes.fromhex('7423'),
         b'\x90\x90',
         'D-v: FUN_0042CE1A typ 1 nie jest odrzucany (jobgraphics lookup)'),
        (0x42CE2B - BASE, 0, 2, bytes.fromhex('7419'),
         b'\x90\x90',
         'D-v: FUN_0042CE1A typ 2 nie jest odrzucany (jobgraphics lookup)'),
        (0x41F550 - BASE, 0, 5, bytes.fromhex('83FB057405'),
         _jmp32(0x41F550 - BASE, CAVE_DV_FILTER),
         'D-v: filtr listy pojazdow {3,5} -> {1,2,3,5} przez cave'),
        (0x42CEAE - BASE, 0, 5, bytes.fromhex('E81F000000'),
         _call32(0x42CEAE - BASE, CAVE_DV_CHECK),
         'D-v: FUN_0042CE92 sprawdzenie typow 1/2 -> cave'),
    ]
    caves = [
        (CAVE_DV_FILTER, bytes(c_fil), 'D-v cave: filtr listy pojazdow {1,2,3,5}'),
        (CAVE_DV_CHECK, bytes(c_chk), 'D-v cave: sprawdzenie postawienia typow 1/2'),
    ]
    return site_patches, caves


def load_image(path=EXE):
    pe = pefile.PE(path)
    raw = open(path, 'rb').read()
    img = bytearray(pe.OPTIONAL_HEADER.SizeOfImage)
    for s in pe.sections:
        d = raw[s.PointerToRawData:s.PointerToRawData + s.SizeOfRawData]
        a = s.VirtualAddress
        img[a:a + len(d)] = d
    return pe, img


def decode_text(pe, img):
    text = [s for s in pe.sections if s.Name.startswith(b'.text')][0]
    tva = BASE + text.VirtualAddress
    data = bytes(img[text.VirtualAddress:text.VirtualAddress + text.SizeOfRawData])
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    md.detail = True
    md.skipdata = True
    return text, md, list(md.disasm(data, tva))


def build_de_specs():
    """D-e: semantyczne wpisy (VA, 'imm'|'disp', stara, nowa, opis).

    Wartosci sa sprawdzane i offsety liczone przez Capstone w expand_de_spec,
    wiec kazdy wpis wymaga dokladnie zgodnej starej wartosci operandu.
    """
    s = []
    def I(va, old, new, desc): s.append((va, 'imm', old, new, desc))
    def D(va, old, new, desc): s.append((va, 'disp', old, new, desc))

    # --- parser tribetypes.ini (FUN_0045FE97): granice i nowe bazy ---
    I(0x45FF84, 0x1420, 57 * 0x5C, 'D-e parser: setatomic init 57 jobow x 0x5c dword')
    D(0x4602B7, 0x1492C, NEW_PRODMAP + 4, 'D-e parser: prodmap house -> ogon')
    D(0x4602D7, 0x5193, NEW_ALLOWVEHICLE, 'D-e parser: allowvehicle -> ogon')
    I(0x4602EF, 0x38, 0x39, 'D-e parser: allowjob guard 0..56')
    D(0x4602F8, 0x50A0, NEW_ALLOWJOB, 'D-e parser: allowjob -> ogon')
    I(0x460331, 0x42, 0x7F, 'D-e parser: allowgood guard 0..126')
    D(0x46033A, 0x50D8, NEW_ALLOWGOOD, 'D-e parser: allowgood -> ogon')
    I(0x460352, 0x42, 0x7F, 'D-e parser: allowequip guard 0..126')
    D(0x46035B, 0x511A, NEW_ALLOWEQUIP, 'D-e parser: allowequip -> ogon')
    I(0x460427, 0x38, 0x39, 'D-e parser: jobEnablesGood job guard 0..56')
    I(0x460430, 0x42, 0x7F, 'D-e parser: jobEnablesGood good guard 0..126')
    I(0x46047D, 0x38, 0x39, 'D-e parser: jobEnablesEquipment job guard 0..56')
    I(0x460486, 0x37, 0x38, 'D-e parser: jobEnablesEquipment item guard <=0x38')
    I(0x4604D1, 0x38, 0x39, 'D-e parser: jobDefaultGood job guard 0..56')
    D(0x4604EF, 0x14928, NEW_PRODMAP, 'D-e parser: prodmap job -> ogon')
    I(0x46051E, 0x38, 0x39, 'D-e parser: toBuildVehicleNeedJob item guard 0..56')
    I(0x460589, 0x42, 0x7F, 'D-e parser: toBuildVehicleNeedGood item guard 0..126')
    I(0x4605F4, 0x38, 0x39, 'D-e parser: toBuildHouseNeedJob item guard 0..56')
    I(0x460654, 0x38, 0x39, 'D-e parser: jobEnablesHouse job guard 0..56')
    I(0x4606EA, 0x42, 0x7F, 'D-e parser: needforgood guard 0..126')
    D(0x4606FC, 0x55FC, NEW_NEEDFORGOOD, 'D-e parser: needforgood -> ogon')
    I(0x460741, 0x42, 0x7F, 'D-e parser: needforequip guard 0..126')
    D(0x460753, 0x5FFC, NEW_NEEDFOREQUIP, 'D-e parser: needforequip -> ogon')
    I(0x460818, 0x38, 0x39, 'D-e parser: jobEnablesVehicle job guard 0..56')
    I(0x46086A, 0x38, 0x39, 'D-e parser: jobEnablesJob job guard 0..56')
    I(0x460873, 0x38, 0x39, 'D-e parser: jobEnablesJob item job guard 0..56')
    I(0x460942, 0x38, 0x39, 'D-e parser: trainforjob guard 0..56')
    I(0x46096F, 0x42, 0x7F, 'D-e parser: trainforgood guard 0..126')
    D(0x460983, 0x6820, NEW_TRAINFORGOOD, 'D-e parser: trainforgood -> ogon')
    I(0x460A93, 0x38, 0x39, 'D-e parser: needforjob guard 0..56')
    D(0x460AA1, 0x519C, NEW_NEEDFORJOB, 'D-e parser: needforjob -> ogon')

    # --- konsumenci rekordu plemienia ---
    D(0x42D16F, 0x50D1, NEW_ALLOWJOB + 0x31, 'D-e: allowjob[49] odczyt')
    D(0x42D1A0, 0x50A0, NEW_ALLOWJOB, 'D-e: allowjob odczyt')
    I(0x45E168, 0x42, 0x43, 'D-e: stan[] init loop 1..66 (67 dwordow, bez 67+)')
    D(0x45F614, 0x519C, NEW_NEEDFORJOB, 'D-e: needforjob odczyt')
    D(0x45F659, 0x55FC, NEW_NEEDFORGOOD, 'D-e: needforgood odczyt')
    D(0x45F6E3, 0x5FFC, NEW_NEEDFOREQUIP, 'D-e: needforequip odczyt')
    D(0x45F74E, 0x6820, NEW_TRAINFORGOOD, 'D-e: trainforgood odczyt')
    for va in (0x45F718, 0x45F73E, 0x4669E4, 0x475AC5, 0x4872C7):
        I(va, 0x6B82, NEW_REC_DWORD, 'D-e: stride dword rekordu plemienia 0x6b82 -> 0xa8a0')

    # --- kopia plemię -> aktor (FUN_0046345A) ---
    I(0x463482, 0x38, 0x7F, 'D-e kopia: job row init 0x7f')
    I(0x46348F, 0x42, 0x7F, 'D-e kopia: goods row init 0x7f')
    D(0x4634CC, 0x50A0, NEW_ALLOWJOB, 'D-e kopia: allowjob src')
    I(0x4634DF, 0x38, 0x39, 'D-e kopia: allowjob loop 0..56')
    D(0x4634E6, 0x50D8, NEW_ALLOWGOOD, 'D-e kopia: allowgood src')
    D(0x4634F5, 0x1278, NEW_GOODS_A, 'D-e kopia: goods A dst')
    I(0x4634FE, 0x42, 0x7F, 'D-e kopia: allowgood loop 0..126')
    D(0x463505, 0x511A, NEW_ALLOWEQUIP, 'D-e kopia: allowequip src')
    D(0x463512, 0x3C78, NEW_GOODS_B, 'D-e kopia: goods B dst')
    I(0x46351B, 0x42, 0x7F, 'D-e kopia: allowequip loop 0..126')
    D(0x463541, 0x5193, NEW_ALLOWVEHICLE, 'D-e kopia: allowvehicle src')
    D(0x463579, 0x948, NEW_JOBS_B, 'D-e kopia: jobs B blocked check')
    D(0x4635CD, 0x948, NEW_JOBS_B, 'D-e kopia: jobs B dst')
    I(0x4635DA, 0x38, 0x39, 'D-e kopia: blocked jobs loop 0..56')
    D(0x463590, 0x519C, NEW_NEEDFORJOB, 'D-e kopia: needforjob src')
    D(0x46363B, 0x948, NEW_JOBS_B, 'D-e kopia: per-house jobs B check')
    D(0x463662, 0x1D4C, NEW_GOODS_A2, 'D-e kopia: per-house goods A2 check')
    D(0x4636AD, 0x1288, NEW_GOODS_A + 0x10, 'D-e kopia: goods A[16] check')
    D(0x4636B6, 0x1D5C, NEW_GOODS_A2 + 0x10, 'D-e kopia: goods A2[16] set')
    I(0x4636D2, 0x42, 0x7F, 'D-e kopia: goods row increment 0x7f')
    I(0x4636D6, 0x38, 0x7F, 'D-e kopia: job row increment 0x7f')

    # --- FUN_00463323: specjalne dobra domu (A2) ---
    I(0x463342, 0x42, 0x7F, 'D-e 463323: goods stride 1')
    I(0x463354, 0x42, 0x7F, 'D-e 463323: goods stride 2')
    I(0x463365, 0x42, 0x7F, 'D-e 463323: goods stride 3')
    D(0x463345, 0x1D35, NEW_GOODS_A2 - 0x17, 'D-e 463323: goods A2[1]')
    D(0x463357, 0x1D40, NEW_GOODS_A2 - 0x0C, 'D-e 463323: goods A2[12]')
    D(0x46336A, 0x1D49, NEW_GOODS_A2 - 0x03, 'D-e 463323: goods A2[21]')
    D(0x463371, 0x1D3D, NEW_GOODS_A2 - 0x0F, 'D-e 463323: goods A2[9]')
    D(0x463378, 0x1D3E, NEW_GOODS_A2 - 0x0E, 'D-e 463323: goods A2[10]')

    # --- FUN_00456CEF / 0x456F21: odczyt goods A2 ---
    I(0x456F21, 0x42, 0x7F, 'D-e 456cef: goods stride')
    D(0x456F26, 0x1D68, NEW_GOODS_A2 + 0x1C, 'D-e 456cef: goods A2 +0x1c')
    D(0x456F32, 0x1D69, NEW_GOODS_A2 + 0x1D, 'D-e 456cef: goods A2 +0x1d')
    D(0x456F3E, 0x1D5B, NEW_GOODS_A2 + 0x0F, 'D-e 456cef: goods A2 +0x0f')

    # --- ctor aktora / allowedthings (FUN_004628DC) ---
    I(0x462FD4, 0x38, 0x39, 'D-e ctor: job guard 1')
    I(0x462FED, 0x38, 0x7F, 'D-e ctor: job stride 1')
    D(0x462FFB, 0x948, NEW_JOBS_B, 'D-e ctor: jobs B clear')
    I(0x4630CF, 0x42, 0x7F, 'D-e ctor: good guard 1')
    I(0x4630E8, 0x42, 0x7F, 'D-e ctor: good stride 1')
    D(0x4630F2, 0x1278, NEW_GOODS_A, 'D-e ctor: goods A check')
    D(0x4630F9, 0x1D4C, NEW_GOODS_A2, 'D-e ctor: goods A2 clear')
    I(0x46314E, 0x38, 0x39, 'D-e ctor: job guard 2')
    I(0x463167, 0x38, 0x7F, 'D-e ctor: job stride 2')
    D(0x46317B, 0x948, NEW_JOBS_B, 'D-e ctor: jobs B set')
    I(0x463221, 0x42, 0x7F, 'D-e ctor: good guard 2')
    I(0x463234, 0x42, 0x7F, 'D-e ctor: good stride 2')
    D(0x46323E, 0x1278, NEW_GOODS_A, 'D-e ctor: goods A check 2')
    D(0x463247, 0x1D4C, NEW_GOODS_A2, 'D-e ctor: goods A2 set')

    # --- stale/pochodne aktora (0x12a0 = stride/4, 0x12a00 = 4x, 0x185ea) ---
    I(0x42D430, 0x12A00, 4 * NEW_ACTOR_SIZE, 'D-e aktor: limit 4x stride')
    I(0x462A56, 0x12A0, NEW_ACTOR_DWORD, 'D-e aktor: dword stride 1')
    I(0x462ED3, 0x12A0, NEW_ACTOR_DWORD, 'D-e aktor: dword stride 2')
    I(0x462ED9, 0x185EA, 0x116A + 20 * NEW_ACTOR_DWORD, 'D-e aktor: koniec petli 20x')
    I(0x46382A, 0x12A0, NEW_ACTOR_DWORD, 'D-e aktor: dword stride 3')
    I(0x463881, 0x12A0, NEW_ACTOR_DWORD, 'D-e aktor: dword stride 4')
    I(0x46BDAE, 0x12A0, NEW_ACTOR_DWORD, 'D-e aktor: dword stride 5')
    I(0x49B3C9, 0x12A0, NEW_ACTOR_DWORD, 'D-e aktor: dword stride 6')

    # --- aktor: imul 0x38/0x42 -> 0x7F (wiersze job/dobra) ---
    for va in (0x42D58E, 0x46BCEA, 0x46D23F, 0x46D305,
               0x47BA1A, 0x47BA50, 0x47BA7B, 0x47BAEE,
               0x47BB94, 0x47BBE9, 0x47BC24, 0x47BCB0,
               0x47BFDA, 0x47BFFB, 0x47C1A9, 0x47C3F6,
               0x47C5CC, 0x47C632, 0x47C660, 0x47C680, 0x47C6A3, 0x47C6D3, 0x47C6F3,
               0x47C862, 0x47C883, 0x47CA31, 0x47CC9D, 0x47CD8C,
               0x4928A0, 0x49299E, 0x4932F1, 0x49338D, 0x4A1186):
        I(va, 0x38, 0x7F, 'D-e aktor: stride job/goodsB 0x38 -> 0x7f')
    for va in (0x46BD10, 0x46D4D2, 0x46D52D,
               0x47BA9B, 0x47BABE, 0x47BB0E,
               0x47BC4B, 0x47BC7D, 0x47BCD0,
               0x47C071, 0x47C0DA, 0x47C1D7, 0x47C272, 0x47C308, 0x47C422,
               0x47C8F9, 0x47C962, 0x47CA5F, 0x47CB3C, 0x47CB9B, 0x47CCC9,
               0x486E9B, 0x4A11C8, 0x4A1333):
        I(va, 0x42, 0x7F, 'D-e aktor: stride dobr 0x42 -> 0x7f')

    # --- aktor: bazy tablic (przeniesione na ogon) ---
    for va in (0x4634F5, 0x46D4D7,
               0x47BAA0, 0x47BAC3, 0x47BB13,
               0x47BC50, 0x47BC82, 0x47BCD5,
               0x47C076, 0x47C279, 0x47C8FE, 0x47CB41,
               0x486EB0, 0x4A11CB, 0x4A1339, 0x4A1488):
        D(va, 0x1278, NEW_GOODS_A, 'D-e aktor: goods A -> 0x8906')
    for va in (0x463662, 0x46BD1E, 0x46D541,
               0x47C0DF, 0x47C1E6, 0x47C293, 0x47C30D, 0x47C431,
               0x47C967, 0x47CA6E, 0x47CBA1, 0x47CCD8,
               0x486EA7):
        D(va, 0x1D4C, NEW_GOODS_A2, 'D-e aktor: goods A2 -> 0x9ddc')
    for va in (0x463512, 0x47C5D2, 0x47C637, 0x47C685, 0x47C6A8, 0x47C6F8,
               0x47CDA4, 0x4928A5, 0x4929A3, 0x493306,
               0x4933A1, 0x4933E5, 0x49391D, 0x493951):
        D(va, 0x3C78, NEW_GOODS_B, 'D-e aktor: goods B -> 0xb2b2')
    for va in (0x463579, 0x4635CD, 0x46363B, 0x46BCF8, 0x46D319,
               0x47C000, 0x47C1B8, 0x47C405, 0x47C888, 0x47CA40, 0x47CCAC):
        D(va, 0x948, NEW_JOBS_B, 'D-e aktor: jobs B -> 0x7430')

    # dedupe po VA (te same wpisy w roznych grupach)
    seen = set()
    out = []
    for e in s:
        if e[0] in seen:
            continue
        seen.add(e[0])
        out.append(e)
    return out


def expand_de_spec(img):
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    md.detail = True
    entries = []
    for va, kind, old, new, desc in build_de_specs():
        off = va - BASE
        insns = list(md.disasm(bytes(img[off:off + 16]), va, count=1))
        assert insns, 'D-e: brak dekodu @0x%X (%s)' % (va, desc)
        ins = insns[0]
        found = None
        for op in ins.operands:
            if kind == 'imm' and op.type == X86_OP_IMM and (op.imm & 0xFFFFFFFF) == old:
                found = (ins.imm_offset, ins.imm_size)
                break
            if kind == 'disp' and op.type == X86_OP_MEM and (op.mem.disp & 0xFFFFFFFF) == old:
                found = (ins.disp_offset, ins.disp_size)
                break
        assert found is not None, 'D-e: brak operandu %s 0x%X @0x%X: %s %s (%s)' % (
            kind, old, va, ins.mnemonic, ins.op_str, desc)
        pos, size = found
        if size == 1:
            assert 0 <= new <= 0xFF, ('D-e imm8', hex(va), new)
            oldb, newb = bytes([old]), bytes([new])
        elif size == 2:
            assert 0 <= new <= 0xFFFF, ('D-e imm16', hex(va), new)
            oldb, newb = struct.pack('<H', old), struct.pack('<H', new)
        elif size == 4:
            oldb, newb = struct.pack('<I', old), struct.pack('<I', new)
        else:
            raise AssertionError('D-e: zly rozmiar operandu @0x%X: %d' % (va, size))
        rva = va - BASE + pos
        assert bytes(img[rva:rva + size]) == oldb, (
            'D-e: stare bajty @0x%X niezgodne (%s, %s)' % (
                va, bytes(img[rva:rva + size]).hex(), oldb.hex()))
        entries.append((rva, 0, size, oldb, newb, desc))
    return entries


def build_entries(pe, img):
    entries = []  # (rva, off, size, old, new, desc)
    entries.extend(expand_de_spec(img))
    for va, off, size, old_hex, new_hex, desc in RAW_SITES:
        old = bytes.fromhex(old_hex)
        new = bytes.fromhex(new_hex)
        assert len(old) == size and len(new) == size, (hex(va), size)
        entries.append((va - BASE, off, size, old, new, desc))

    # mostki do stubow
    for va, n, old_hex, cave_rva, desc in BRIDGES:
        old = bytes.fromhex(old_hex)
        assert len(old) == n and n in (6, 7)
        rel = cave_rva - ((va - BASE) + 5)
        new = b'\xE8' + struct.pack('<i', rel) + b'\x90' * (n - 5)
        entries.append((va - BASE, 0, n, old, new,
                        '%s (cel VA 0x%X)' % (desc, BASE + cave_rva)))

    # stuby + ret w cave
    for rva, stub, desc in STUBS:
        assert len(stub) in (7, 8)
        entries.append((rva, 0, len(stub), bytes(len(stub)), stub, desc))
        entries.append((rva + len(stub), 0, 1, b'\x00', b'\xC3', desc + ' + ret'))

    # D-c cave'y i mostki jmp
    dc_sites, dc_caves = build_dc_caves()
    entries.extend(dc_sites)
    for rva, blob, desc in dc_caves:
        _emit_chunked(entries, rva, blob, desc)

    # D-v cave'y (Wozek Reczny typu 1 w edytorze)
    dv_sites, dv_caves = build_dv_caves()
    entries.extend(dv_sites)
    for rva, blob, desc in dv_caves:
        _emit_chunked(entries, rva, blob, desc)

    # mechaniczne podstawienia operandow
    text, md, insns = decode_text(pe, img)
    mech_counts = {old: 0 for old, _, _, _ in MECH}
    mech_targets = {old: new for old, new, _, _ in MECH}
    seen_fields = set()
    for ins in insns:
        if ins.id == 0:
            continue
        for op in ins.operands:
            val = None
            off = size = None
            if op.type == X86_OP_IMM:
                val = op.imm & 0xFFFFFFFF
                off, size = ins.imm_offset, ins.imm_size
            elif op.type == X86_OP_MEM:
                val = op.mem.disp & 0xFFFFFFFF
                off, size = ins.disp_offset, ins.disp_size
            if val not in mech_targets:
                continue
            assert size == 4, (hex(ins.address), ins.mnemonic, ins.op_str, size)
            rva = ins.address - BASE + off
            key = (rva, size)
            if key in seen_fields:
                continue
            seen_fields.add(key)
            old = val.to_bytes(4, 'little')
            new = mech_targets[val].to_bytes(4, 'little')
            assert bytes(img[rva:rva + 4]) == old, (hex(ins.address), old.hex(), img[rva:rva+4].hex())
            mech_counts[val] += 1
            entries.append((rva, 0, 4, old, new,
                            'mech 0x%X -> 0x%X @VA 0x%X (%s %s)' % (
                                val, mech_targets[val], ins.address, ins.mnemonic, ins.op_str)))

    for old, _, want, _ in MECH:
        if mech_counts[old] != want:
            raise AssertionError('mech 0x%X: znaleziono %d, oczekiwano %d' % (
                old, mech_counts[old], want))

    # brak nakladania sie wpisow
    spans = []
    for rva, off, size, old, new, desc in entries:
        start = rva + off
        spans.append((start, start + size, desc))
    spans.sort()
    for i in range(1, len(spans)):
        if spans[i][0] < spans[i - 1][1]:
            raise AssertionError('nakladajace sie wpisy: %s i %s' % (
                spans[i - 1][2], spans[i][2]))

    entries.sort(key=lambda e: (e[0] + e[1], e[1]))
    return entries


def fmt_entry(e):
    rva, off, size, old, new, desc = e
    assert size <= 8
    b = ', '.join('0x%02X' % x for x in new) + ', 0x00' * (8 - size)
    desc = desc.replace('"', "'")
    return '    { 0x%07X, %d, %d, { %s }, "%s" },' % (rva, off, size, b, desc)


def apply_entries(img, entries):
    out = bytearray(img)
    for rva, off, size, old, new, desc in entries:
        cur = bytes(out[rva + off:rva + off + size])
        if cur != old:
            raise AssertionError('old mismatch @rva 0x%X: jest %s, oczekiwano %s (%s)' % (
                rva + off, cur.hex(), old.hex(), desc))
        out[rva + off:rva + off + size] = new
    return out


def check_raw(pe, img, entries):
    bad = 0
    print('=== kontrola bajtow wzgledem obrazu PE (RVA) ===')
    for rva, off, size, old, new, desc in entries:
        cur = bytes(img[rva + off:rva + off + size])
        if cur != old:
            bad += 1
            print('  ROZBIEZNOSC rva 0x%X: jest %s, oczekiwano %s (%s)' % (
                rva + off, cur.hex(), old.hex(), desc))
    # cave: ogon .text od konca VirtualSize do SizeOfRawData musi byc zerami
    text = [s for s in pe.sections if s.Name.startswith(b'.text')][0]
    tlo = text.VirtualAddress + text.Misc_VirtualSize
    thi = text.VirtualAddress + text.SizeOfRawData
    nz = sum(1 for x in img[tlo:thi] if x)
    for rva, stub, desc in STUBS:
        if not (tlo <= rva and rva + len(stub) + 1 <= thi):
            bad += 1
            print('  ROZBIEZNOSC: stub poza ogonem .text: rva 0x%X (%s)' % (rva, desc))
    _, dc_caves = build_dc_caves()
    for rva, blob, desc in dc_caves:
        if not (tlo <= rva and rva + len(blob) <= thi):
            bad += 1
            print('  ROZBIEZNOSC: cave D-c poza ogonem .text: rva 0x%X (%s)' % (rva, desc))
    _, dv_caves = build_dv_caves()
    for rva, blob, desc in dv_caves:
        if not (tlo <= rva and rva + len(blob) <= thi):
            bad += 1
            print('  ROZBIEZNOSC: cave D-v poza ogonem .text: rva 0x%X (%s)' % (rva, desc))
    if nz:
        bad += 1
        print('  ROZBIEZNOSC: cave 0x%X..0x%X nie jest zerami (%d niezero)' % (tlo, thi, nz))
    print('  wpisow: %d, bledy: %d, ogon .text 0x%X..0x%X (zera: %s)' % (
        len(entries), bad, tlo, thi, 'TAK' if nz == 0 else 'NIE'))
    return bad


def verify(pe, img, entries):
    out = apply_entries(img, entries)
    print('=== verify: nalozono %d wpisow ===' % len(entries))

    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    md.detail = True
    fails = []

    def dis(va, n=1):
        rva = va - BASE
        return list(md.disasm(bytes(out[rva:rva + 40]), va))[:n]

    def expect(va, mnem, opsub, note):
        ins = dis(va, 1)
        ok = bool(ins) and ins[0].mnemonic == mnem and opsub.lower() in ins[0].op_str.lower()
        got = ('%s %s' % (ins[0].mnemonic, ins[0].op_str)) if ins else 'BRAK'
        print('  0x%07X  %-45s %-4s (%s)' % (va, got, 'OK' if ok else 'BLAD', note))
        if not ok:
            fails.append('%s @0x%X: %s (oczekiwano %s %s)' % (note, va, got, mnem, opsub))

    def expect_call(va, target, nop_count, note):
        ins = dis(va, nop_count + 1)
        ok = (len(ins) == nop_count + 1 and ins[0].mnemonic == 'call'
              and ins[0].operands and ins[0].operands[0].type == X86_OP_IMM
              and (ins[0].operands[0].imm & 0xFFFFFFFF) == BASE + target
              and all(i.mnemonic == 'nop' for i in ins[1:]))
        got = ' ; '.join('%s %s' % (i.mnemonic, i.op_str) for i in ins)
        print('  0x%07X  %-45s %-4s (%s)' % (va, got, 'OK' if ok else 'BLAD', note))
        if not ok:
            fails.append('%s @0x%X' % (note, va))

    print('--- istniejace limity ---')
    expect(0x41DF9C, 'cmp', 'esi, 0x7e', 'house link loop 1')
    expect(0x41EDF4, 'cmp', 'esi, 0x7e', 'house link loop 2')
    expect(0x40A648, 'cmp', 'eax, 0x7f', 'field +0x2018 guard')

    print('--- parser houses.ini ---')
    expect(0x45670F, 'mov', 'esi, 0x30bdc', 'pula house_type 127 rekordow')
    expect(0x456729, 'mov', 'dword ptr [ebp - 4], 0x7f', 'init 127 rekordow')
    expect(0x4567ED, 'cmp', 'eax, 0x7f', 'house index guard')
    expect(0x456804, 'push', '0x7f', 'revmap init push 0x7f')
    expect(0x456810, 'rep stosb', '', 'rep stosb')
    expect(0x456B4D, 'cmp', 'edi, 0x7e', 'logicstock good guard')
    expect(0x456B72, 'mov', 'byte ptr [esi + edi + 0x37c], al', 'revmap store byte')
    expect(0x456BF2, 'cmp', 'eax, 0x7f', 'prodmap good guard')
    expect(0x456C0A, 'mov', 'byte ptr [esi + eax + 0x4d8], cl', 'prodmap store byte')
    expect(0x456C96, 'cmp', 'dword ptr [ebp - 4], 0x7f', 'pula loop 127 (1)')
    expect(0x456CE4, 'cmp', 'eax, 0x7f', 'pula loop 127 (2)')
    expect(0x456CF2, 'sub', 'esp, 0x1fc', 'FUN_00456CEF ramka 0x1FC')
    expect(0x456DE4, 'lea', 'ecx, [ebp - 0x1fc]', 'FUN_00456CEF tablica 1')
    expect(0x456E32, 'lea', 'eax, [ebp + eax*4 - 0x1fc]', 'FUN_00456CEF tablica 2')
    expect(0x456E97, 'lea', 'edi, [ebp + ebx*4 - 0x1fc]', 'FUN_00456CEF tablica 3')
    expect(0x456EC3, 'cmp', 'ebx, 0x7f', 'FUN_00456CEF loop 127 dobr')
    expect(0x471FC6, 'push', '0x1fc', 'FUN_00471FBF memset 0x1FC')
    expect(0x47B060, 'mov', 'esi, 0x15d4', 'humanjobexperiencetypes per-job table 127 entries')

    print('--- parser tribetypes.ini ---')
    expect(0x45F68C, 'imul', 'edx, edx, 0x2a280', 'needforhouse stride plemienia (D-e)')
    expect(0x45F69E, 'lea', 'eax, [esi + eax*4 + 0x1ae87]', 'needforhouse nowa baza')
    expect(0x4602A5, 'cmp', 'eax, 0x7f', 'toProduceGoodNeedHouse house guard')
    expect(0x4602AE, 'cmp', 'edi, 0x7f', 'toProduceGoodNeedHouse good guard')
    expect(0x4602B7, 'mov', 'dword ptr [esi + edi*8 + 0x29e80], eax', 'prodmap house -> ogon')
    expect(0x4602D7, 'mov', 'byte ptr [eax + esi + 0x2842c], 1', 'allowvehicle -> ogon')
    expect(0x4602EF, 'cmp', 'eax, 0x39', 'allowjob guard 0..56')
    expect(0x4602F8, 'mov', 'byte ptr [eax + esi + 0x282f0], 1', 'allowjob -> ogon')
    expect(0x460310, 'cmp', 'eax, 0x7f', 'allowhouse house guard')
    expect(0x460319, 'mov', 'byte ptr [eax + esi + 0x1ae08], 1', 'allowhouse nowa baza')
    expect(0x460331, 'cmp', 'eax, 0x7f', 'allowgood guard 0..126')
    expect(0x46033A, 'mov', 'byte ptr [eax + esi + 0x2832c], 1', 'allowgood -> ogon')
    expect(0x460352, 'cmp', 'eax, 0x7f', 'allowequip guard 0..126')
    expect(0x46035B, 'mov', 'byte ptr [eax + esi + 0x283ac], 1', 'allowequip -> ogon')
    expect(0x460375, 'cmp', 'edi, 0x7f', 'per-house good list house guard')
    expect(0x46038B, 'cmp', 'eax, 0x7f', 'per-house good list good guard')
    expect(0x46039C, 'lea', 'ecx, [ecx + esi + 0x1b883]', 'per-house good count nowa baza')
    expect(0x4603B5, 'mov', 'dword ptr [esi + ebx*4 + 0x1b94f], eax', 'per-house good values nowa baza')
    expect(0x460427, 'cmp', 'edi, 0x39', 'jobEnablesGood job guard 0..56')
    expect(0x460430, 'cmp', 'eax, 0x7f', 'jobEnablesGood good guard 0..126')
    expect(0x46047D, 'cmp', 'edi, 0x39', 'jobEnablesEquipment job guard 0..56')
    expect(0x460486, 'cmp', 'eax, 0x38', 'jobEnablesEquipment item guard <=0x38')
    expect(0x4604D1, 'cmp', 'edi, 0x39', 'jobDefaultGood job guard 0..56')
    expect(0x4604DA, 'cmp', 'eax, 0x7f', 'jobDefaultGood good guard')
    expect(0x4604EF, 'mov', 'dword ptr [esi + eax*8 + 0x29e7c], edi', 'prodmap job -> ogon')
    expect(0x46051E, 'cmp', 'eax, 0x39', 'toBuildVehicleNeedJob item guard 0..56')
    expect(0x460589, 'cmp', 'eax, 0x7f', 'toBuildVehicleNeedGood item guard 0..126')
    expect(0x4605DE, 'cmp', 'edi, 0x7f', 'per-house job list house guard')
    expect(0x4605F4, 'cmp', 'eax, 0x39', 'per-house job list job guard 0..56')
    expect(0x460605, 'lea', 'ecx, [ecx + esi + 0x1b87f]', 'per-house job list nowa baza')
    expect(0x46061E, 'mov', 'dword ptr [esi + ebx*4 + 0x1b887], eax', 'per-house job values nowa baza')
    expect(0x460654, 'cmp', 'edi, 0x39', 'jobEnablesHouse job guard 0..56')
    expect(0x46065D, 'cmp', 'eax, 0x7f', 'jobEnablesHouse house guard')
    expect(0x4606EA, 'cmp', 'eax, 0x7f', 'needforgood guard 0..126')
    expect(0x4606FC, 'lea', 'edi, [esi + eax*4 + 0x288a8]', 'needforgood -> ogon')
    expect(0x460741, 'cmp', 'eax, 0x7f', 'needforequip guard 0..126')
    expect(0x460753, 'lea', 'edi, [esi + eax*4 + 0x29294]', 'needforequip -> ogon')
    expect(0x460818, 'cmp', 'edi, 0x39', 'jobEnablesVehicle job guard 0..56')
    expect(0x46086A, 'cmp', 'edi, 0x39', 'jobEnablesJob job guard 0..56')
    expect(0x460873, 'cmp', 'eax, 0x39', 'jobEnablesJob item job guard 0..56')
    expect(0x4608AF, 'cmp', 'eax, 0x7f', 'needforhouse house guard')
    expect(0x4608C1, 'lea', 'edi, [esi + eax*4 + 0x1ae87]', 'needforhouse nowa baza')
    expect(0x460942, 'cmp', 'edi, 0x39', 'trainforjob guard 0..56')
    expect(0x46096F, 'cmp', 'edi, 0x7f', 'trainforgood guard 0..126')
    expect(0x460983, 'mov', 'dword ptr [esi + edi*4 + 0x29c80], eax', 'trainforgood -> ogon')
    expect(0x460A93, 'cmp', 'eax, 0x39', 'needforjob guard 0..56')
    expect(0x460AA1, 'lea', 'edi, [esi + eax*4 + 0x28434]', 'needforjob -> ogon')
    expect(0x455D50, 'cmp', 'esi, 0x6ea900', 'tribe pool end (D-e)')
    expect(0x45FEC7, 'mov', 'esi, 0x6ea900', 'tribe pool end init (D-e)')
    expect(0x42D16F, 'cmp', 'byte ptr [eax + ecx + 0x28321], 0', 'allowjob[49] odczyt')
    expect(0x42D1A0, 'mov', 'al, byte ptr [eax + ecx + 0x282f0]', 'allowjob odczyt')
    expect(0x45F614, 'lea', 'eax, [esi + eax*4 + 0x28434]', 'needforjob odczyt')
    expect(0x45F659, 'lea', 'eax, [esi + eax*4 + 0x288a8]', 'needforgood odczyt')
    expect(0x45F6E3, 'lea', 'eax, [esi + eax*4 + 0x29294]', 'needforequip odczyt')
    expect(0x45F74E, 'cmp', 'ecx, dword ptr [edx + eax*4 + 0x29c80]', 'trainforgood odczyt')
    for va in (0x45F718, 0x45F73E, 0x4669E4, 0x475AC5, 0x4872C7):
        expect(va, 'imul', '0xa8a0', 'tribe dword stride 0xa8a0')

    print('--- D-e: rekord plemienia (ogon) i kopia do aktora ---')
    expect(0x4634CC, 'cmp', 'byte ptr [ecx + eax + 0x282f0], 0', 'kopia allowjob src')
    expect(0x4634DF, 'cmp', 'eax, 0x39', 'kopia allowjob loop 0..56')
    expect(0x4634F5, 'mov', 'byte ptr [edx + eax + 0x8906], 1', 'kopia goods A dst')
    expect(0x4634FE, 'cmp', 'eax, 0x7f', 'kopia allowgood loop 0..126')
    expect(0x463512, 'mov', 'byte ptr [edx + eax + 0xb2b2], 1', 'kopia goods B dst')
    expect(0x46351B, 'cmp', 'eax, 0x7f', 'kopia allowequip loop 0..126')
    expect(0x463541, 'cmp', 'byte ptr [ecx + eax + 0x2842c], 0', 'kopia allowvehicle src')
    expect(0x463579, 'cmp', 'byte ptr [edx + eax + 0x7430], 0', 'kopia jobs B check')
    expect(0x4635DA, 'cmp', 'eax, 0x39', 'kopia blocked jobs loop 0..56')
    expect(0x463590, 'lea', 'esi, [ecx + esi + 0x28434]', 'kopia needforjob src')
    expect(0x463662, 'cmp', 'byte ptr [esi + ebx + 0x9ddc], 0', 'kopia goods A2 check')
    expect(0x4636AD, 'cmp', 'byte ptr [eax + 0x8916], 0', 'kopia goods A[16]')
    expect(0x4636B6, 'mov', 'byte ptr [eax + 0x9dec], 1', 'kopia goods A2[16]')
    expect(0x4636D2, 'add', 'dword ptr [ebp - 0x10], 0x7f', 'kopia goods row increment')
    expect(0x4636D6, 'add', 'esi, 0x7f', 'kopia job row increment')
    expect(0x463342, 'imul', 'esi, esi, 0x7f', '463323 goods stride 1')
    expect(0x463345, 'mov', 'byte ptr [esi + ecx + 0x9dc5], 1', '463323 goods A2[1]')
    expect(0x46336A, 'mov', 'byte ptr [eax + 0x9dd9], 1', '463323 goods A2[21]')
    expect(0x456F21, 'imul', 'ecx, ecx, 0x7f', '456cef goods stride')
    expect(0x456F26, 'mov', 'cl, byte ptr [eax + 0x9df8]', '456cef goods A2 +0x1c')
    expect(0x456F3E, 'mov', 'al, byte ptr [eax + 0x9deb]', '456cef goods A2 +0x0f')
    expect(0x462FD4, 'cmp', 'eax, 0x39', 'ctor job guard 1')
    expect(0x462FED, 'imul', 'edi, edi, 0x7f', 'ctor job stride 1')
    expect(0x462FFB, 'and', 'byte ptr [eax + 0x7430], 0', 'ctor jobs B clear')
    expect(0x4630CF, 'cmp', 'eax, 0x7f', 'ctor good guard 1')
    expect(0x4630E8, 'imul', 'edi, edi, 0x7f', 'ctor good stride 1')
    expect(0x4630F2, 'and', 'byte ptr [eax + 0x8906], 0', 'ctor goods A check')
    expect(0x4630F9, 'and', 'byte ptr [eax + 0x9ddc], 0', 'ctor goods A2 clear')
    expect(0x46314E, 'cmp', 'eax, 0x39', 'ctor job guard 2')
    expect(0x463167, 'imul', 'edi, edi, 0x7f', 'ctor job stride 2')
    expect(0x46317B, 'mov', 'byte ptr [eax + 0x7430], 1', 'ctor jobs B set')
    expect(0x463221, 'cmp', 'eax, 0x7f', 'ctor good guard 2')
    expect(0x463234, 'imul', 'edi, edi, 0x7f', 'ctor good stride 2')
    expect(0x46323E, 'cmp', 'byte ptr [eax + 0x8906], 0', 'ctor goods A check 2')
    expect(0x463247, 'mov', 'byte ptr [eax + 0x9ddc], 1', 'ctor goods A2 set')
    expect(0x47C0DF, 'lea', 'eax, [eax + edx + 0x9ddc]', '47bef6 goods A2')
    expect(0x47C5D2, 'cmp', 'byte ptr [eax + edi + 0xb2b2], 0', '47bef6 goods B')
    expect(0x47C000, 'lea', 'eax, [eax + ecx + 0x7430]', '47bef6 jobs B')
    expect(0x486EA7, 'cmp', 'byte ptr [eax + 0x9ddc], 0', '486e7d goods A2')
    expect(0x4928A0, 'imul', 'esi, esi, 0x7f', '4927f5 goods B stride')
    expect(0x4932F1, 'imul', 'esi, esi, 0x7f', '493242 goods B stride')
    expect(0x4A1186, 'imul', 'eax, eax, 0x7f', '4a112b jobs stride')
    expect(0x4A11CB, 'lea', 'eax, [eax + ecx + 0x8906]', '4a112b goods A')
    expect(0x4A137D, 'cmp', 'ebx, 0x42', '4a112b loop dobr 0..65 bez zmian (bufor 66)')
    expect(0x42D430, 'cmp', 'dword ptr [ebp - 4], 0x31e40', 'aktor limit 4x stride')
    expect(0x462A56, 'imul', 'edi, edi, 0x31e4', 'aktor dword stride 1')
    expect(0x462ED3, 'add', 'edi, 0x31e4', 'aktor dword stride 2')
    expect(0x462ED9, 'cmp', 'edi, 0x3f73a', 'aktor dword stride end')
    expect(0x47C5CC, 'imul', 'eax, eax, 0x7f', '47bef6 goods B stride')
    expect(0x47C64A, 'cmp', 'eax, 0x37', '47bef6 petla dobr 43..55 bez zmian')

    print('--- D-a: identyfikatory dobr (0..126) ---')
    expect(0x43CAB2, 'cmp', 'eax, 0x7f', 'D-a E1b: FUN_0043C663 icon lookup guard')
    expect(0x449D8B, 'mov', 'esi, 0x1fc', 'D-a E1: goodgraphics icon table 127 dwords')
    expect(0x449E4B, 'cmp', 'ebx, 0x7f', 'D-a E2: goodgraphics logicgood guard')
    expect(0x455E78, 'cmp', 'esi, 0x6730', 'D-a E4: name->good id loop 127 records')
    expect(0x47AAC4, 'mov', 'esi, 0x6730', 'D-a E3a: goodtypes alloc+memset 127 x 0xD0')
    expect(0x47AB55, 'cmp', 'eax, 0x7f', 'D-a E3b: goodtypes good id guard')
    expect(0x474310, 'mov', 'esi, 0x4d64', 'Lsc: landscapetypes alloc/memset 127 x 0x9C')
    expect(0x47432A, 'mov', 'dword ptr [ebp - 4], 0x7f', 'Lsc: landscapetypes init 127 rekordow')
    expect(0x4743F4, 'cmp', 'eax, 0x7f', 'Lsc: landscapetypes parser guard < 0x7F')
    expect(0x4A130A, 'cmp', 'dword ptr [ebp - 0x18], 0x35a0', 'FUN_004A112B bez zmian (allowgood 66 B)')

    print('--- D-c/D-d: pojazdy i handel (0..126) ---')
    expect(0x45FA93, 'push', '0x7f', 'D-c E5: vt revmap init push 0x7f')
    expect(0x45FA9E, 'rep stosb', '', 'D-c E5b: vt revmap rep stosb')
    expect(0x45FCC3, 'cmp', 'eax, 0x7e', 'D-c E6a: vt logicgood guard <= 0x7e')
    expect(0x45FCCC, 'jmp', hex(BASE + CAVE_DC_SETFLAG), 'D-c E6b: vt set flag -> cave')
    expect(0x45FCD4, 'mov', 'byte ptr [esi + eax + 0x78], cl', 'D-c E6c: vt revmap store byte')
    expect(0x474A91, 'jmp', hex(BASE + CAVE_DC_REVMAP), 'D-c E6d: vt revmap read -> cave')
    expect_call(0x474AB3, CAVE_DC_REV17, 1, 'D-c E6e: vt revmap[17]')
    expect_call(0x474ABB, CAVE_DC_REV16, 1, 'D-c E6f: vt revmap[16]')
    expect(0x46AA35, 'jmp', hex(BASE + CAVE_DC_CHKFLAG), 'D-c E7b: staticobjects vt flag -> cave')
    expect(0x46AA70, 'cmp', 'ebx, 0x7e', 'D-c E7: staticobjects vehicle goods <= 0x7e')
    expect(0x44D2E0, 'jmp', hex(BASE + CAVE_DC_E9GUARD), 'D-c E9: cargo loop 0..126 guard 66 -> cave')
    expect(0x430CF0, 'cmp', 'edx, 0x7e', 'D-d E8a: tradeagreement good1 <= 0x7e')
    expect(0x430CFC, 'cmp', 'eax, 0x7e', 'D-d E8b: tradeagreement good2 <= 0x7e')
    # kontrola disasm cave D-c
    for rva, blob, desc in build_dc_caves()[1]:
        c_ins = list(md.disasm(bytes(out[rva:rva + len(blob)]), BASE + rva))
        consumed = sum(i.size for i in c_ins)
        ok = (consumed == len(blob))
        print('  0x%07X  cave %-40s %-4s (%d/%d B, %d ins)' % (
            BASE + rva, desc, 'OK' if ok else 'BLAD', consumed, len(blob), len(c_ins)))
        if not ok:
            fails.append('%s @0x%X: disasm %d != %d B' % (desc, BASE + rva, consumed, len(blob)))

    print('--- D-v: Wozek Reczny (typ 1) i Zaprzeg (typ 2) w edytorze ---')
    expect(0x42CE21, 'nop', '', 'D-v: FUN_0042CE1A typ 1 przepuszczony do lookup')
    expect(0x42CE2B, 'nop', '', 'D-v: FUN_0042CE1A typ 2 przepuszczony do lookup')
    expect(0x41F550, 'jmp', hex(BASE + CAVE_DV_FILTER), 'D-v: filtr listy pojazdow -> cave')
    expect_call(0x42CEAE, CAVE_DV_CHECK, 0, 'D-v: sprawdzenie postawienia typow 1/2 -> cave')
    expect(BASE + CAVE_DV_FILTER + 10, 'cmp', 'ebx, 1', 'D-v cave: filtr zawiera typ 1')
    expect(BASE + CAVE_DV_FILTER + 15, 'cmp', 'ebx, 2', 'D-v cave: filtr zawiera typ 2')
    expect(BASE + CAVE_DV_CHECK, 'mov', 'eax, dword ptr [esp + 8]', 'D-v cave: typ z arg2')
    expect(BASE + CAVE_DV_CHECK + 4, 'cmp', 'eax, 1', 'D-v cave: sprawdzany typ 1')
    expect(BASE + CAVE_DV_CHECK + 9, 'cmp', 'eax, 2', 'D-v cave: sprawdzany typ 2')
    expect_call(BASE + CAVE_DV_CHECK + 18, 0x4537C9 - BASE, 0, 'D-v cave: tile -> komorka')
    expect_call(BASE + CAVE_DV_CHECK + 26, 0x45AE55 - BASE, 0, 'D-v cave: komorka -> teren')
    expect(BASE + CAVE_DV_CHECK + 34, 'sete', 'al', 'D-v cave: teren == 1')
    expect(BASE + CAVE_DV_CHECK + 40, 'ret', '8', 'D-v cave: ret 8')
    expect(BASE + CAVE_DV_CHECK + 43, 'jmp', hex(0x42CED2), 'D-v cave: inne typy -> oryginal')
    for rva, blob, desc in build_dv_caves()[1]:
        c_ins = list(md.disasm(bytes(out[rva:rva + len(blob)]), BASE + rva))
        consumed = sum(i.size for i in c_ins)
        ok = (consumed == len(blob))
        print('  0x%07X  cave %-40s %-4s (%d/%d B, %d ins)' % (
            BASE + rva, desc, 'OK' if ok else 'BLAD', consumed, len(blob), len(c_ins)))
        if not ok:
            fails.append('%s @0x%X: disasm %d != %d B' % (desc, BASE + rva, consumed, len(blob)))

    print('--- wrappery dobr ---')
    expect(0x457664, 'cmp', 'ecx, 0x7f', 'wrapper guard 1')
    expect(0x4576F7, 'cmp', 'ecx, 0x7f', 'wrapper guard 2')
    expect(0x4577A8, 'cmp', 'ecx, 0x7f', 'wrapper guard 3')
    expect(0x4579D0, 'cmp', 'dword ptr [esp + 4], 0x7f', 'wrapper guard 4')
    expect(0x457CD0, 'cmp', 'dword ptr [esp + 4], 0x7f', 'wrapper guard 5')
    expect(0x457CF7, 'cmp', 'dword ptr [esp + 4], 0x7f', 'wrapper guard 6')
    expect(0x457D1E, 'cmp', 'dword ptr [esp + 4], 0x7f', 'wrapper guard 7')

    print('--- revmap: mostki i stuby ---')
    expect_call(0x457C9A, CAVE_A, 2, 'mostek A')
    expect_call(0x457CBF, CAVE_C, 1, 'mostek C')
    expect_call(0x457CC7, CAVE_D, 1, 'mostek D')
    expect_call(0x4867DF, CAVE_B, 2, 'mostek B (1)')
    expect_call(0x486823, CAVE_B, 2, 'mostek B (2)')
    for rva, stub, desc in STUBS:
        ins = dis(BASE + rva, 2)
        want_op = {
            CAVE_A: 'byte ptr [ecx + edx + 0x37c]',
            CAVE_B: 'byte ptr [eax + ecx + 0x37c]',
            CAVE_C: 'byte ptr [ecx + 0x38d]',
            CAVE_D: 'byte ptr [ecx + 0x38c]',
            CAVE_DC_REV17: 'byte ptr [eax + 0x89]',
            CAVE_DC_REV16: 'byte ptr [eax + 0x88]',
        }[rva]
        ok = (len(ins) == 2 and ins[0].mnemonic == 'movsx'
              and ins[0].op_str.startswith('eax, ' + want_op)
              and ins[1].mnemonic == 'ret')
        got = ' ; '.join('%s %s' % (i.mnemonic, i.op_str) for i in ins)
        print('  0x%07X  %-45s %-4s (%s)' % (BASE + rva, got, 'OK' if ok else 'BLAD', desc))
        if not ok:
            fails.append('%s @0x%X' % (desc, BASE + rva))

    print('--- mechaniczne offsety (kluczowe) ---')
    expect(0x4586F1, 'imul', 'ecx, ecx, 0xc790', 'aktor stride w FUN_004586C1 (D-e)')
    expect(0x4586FE, 'imul', 'edx, edx, 0x7f', 'house axis stride')
    expect(0x458705, 'cmp', 'byte ptr [eax + 0x4a68], 0', 'actor house axis A (base+0x18)')
    expect(0x45870E, 'cmp', 'byte ptr [eax + 0x5f3e], 0', 'actor house axis B (base+0x18)')
    expect(0x463336, 'mov', 'byte ptr [esi + ecx + 0x5f3e], 1', 'FUN_00463323 house axis B')
    expect(0x463073, 'and', 'byte ptr [eax + 0x4a80], 0', 'ctor axis A')
    expect(0x46307A, 'and', 'byte ptr [eax + 0x5f56], 0', 'ctor axis B')
    expect(0x4630D8, 'imul', 'ecx, ecx, 0xc790', 'ctor actor stride 1 (D-e)')
    expect(0x463157, 'imul', 'ecx, ecx, 0xc790', 'ctor actor stride 2 (D-e)')
    expect(0x4631D3, 'imul', 'edi, edi, 0xc790', 'ctor actor stride 3 (D-e)')
    expect(0x463228, 'imul', 'ecx, ecx, 0xc790', 'ctor actor stride 4 (D-e)')
    expect(0x463522, 'cmp', 'byte ptr [ecx + eax + 0x1ae08], 0', 'allowhouse odczyt nowa baza')
    expect(0x463531, 'mov', 'byte ptr [edx + eax + 0x4a80], 1', 'FUN_0046345A axis A zapis')
    expect(0x4635EF, 'cmp', 'byte ptr [eax + edx + 0x4a80], 0', 'FUN_0046345A axis A odczyt')
    expect(0x4635FD, 'cmp', 'byte ptr [eax + edx + 0x5f56], 0', 'FUN_0046345A axis B odczyt')
    expect(0x463613, 'lea', 'esi, [ecx + eax + 0x1b87f]', 'per-house kopia nowa baza')
    expect(0x4636CB, 'add', 'dword ptr [ebp - 0x20], 0x2a280', 'tribe stride krok (D-e)')
    expect(0x4636EC, 'add', 'ebx, 0xc790', 'actor stride krok (D-e)')
    expect(0x46D2AA, 'imul', 'ecx, ecx, 0x7f', 'FUN_0046D291 house stride 1')
    expect(0x46D2AF, 'lea', 'eax, [ecx + esi + 0x4a80]', 'FUN_0046D291 axis A')
    expect(0x46D348, 'imul', 'edx, edx, 0x7f', 'FUN_0046D291 house stride 2')
    expect(0x46D34D, 'cmp', 'byte ptr [edx + eax + 0x5f56], 0', 'FUN_0046D291 axis B')
    expect(0x47BF64, 'imul', 'edx, edx, 0x2a280', 'FUN_0047BEF6 tribe stride 1 (D-e)')
    expect(0x47C145, 'imul', 'ecx, ecx, 0x7f', 'FUN_0047BEF6 house stride 1')
    expect(0x47C385, 'imul', 'eax, eax, 0x7f', 'FUN_0047BEF6 house stride 2')
    expect(0x47C9CD, 'imul', 'ecx, ecx, 0x7f', 'FUN_0047C7A7 house stride 1')
    expect(0x47CC28, 'imul', 'ecx, ecx, 0x7f', 'FUN_0047C7A7 house stride 2')
    expect(0x47C22E, 'cmp', 'dword ptr [ebp - 0x14], 0x30bdc', 'FUN_0047BEF6 pula house_type')
    expect(0x47CAB6, 'cmp', 'dword ptr [ebp - 0x14], 0x30bdc', 'FUN_0047C7A7 pula house_type')
    expect(0x4A14C8, 'cmp', 'dword ptr [ebp - 4], 0x30bdc', 'FUN_004A112B pula house_type 1')
    expect(0x4A1500, 'cmp', 'edi, 0x30bdc', 'FUN_004A112B pula house_type 2')
    expect(0x4A13D2, 'lea', 'edx, [edx + ecx + 0x4a80]', 'FUN_004A112B axis A nowa baza')
    expect(0x455DE8, 'cmp', 'esi, 0x30bdc', 'FUN_00455DBF find house_type')
    expect(0x455D50, 'cmp', 'esi, 0x6ea900', 'tribe pool end (D-e)')
    expect(0x45FEC7, 'mov', 'esi, 0x6ea900', 'tribe pool end init (D-e)')
    expect(0x4628E4, 'push', '0xf9744', 'aktor pool memset (D-e)')
    expect(0x42D41E, 'push', '0xc790', 'aktor ctor push stride (D-e)')
    expect(0x42D4C6, 'cmp', 'dword ptr [ebp - 4], 0xf9740', 'aktor pool loop end (D-e)')
    expect(0x463BBA, 'cmp', 'ebx, 0xf9740', 'aktor pool guard (D-e)')

    print()
    # kontrola koncowych wartosci operandow mechanicznych
    print('--- mechaniczne: liczniki koncowe ---')
    text = [s for s in pe.sections if s.Name.startswith(b'.text')][0]
    tva = BASE + text.VirtualAddress
    data = bytes(out[text.VirtualAddress:text.VirtualAddress + text.SizeOfRawData])
    md2 = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    md2.detail = True
    md2.skipdata = True
    for old, new, cnt, desc in MECH:
        n = 0
        for ins in md2.disasm(data, tva):
            if ins.id == 0:
                continue
            for op in ins.operands:
                v = None
                if op.type == X86_OP_IMM:
                    v = op.imm & 0xFFFFFFFF
                elif op.type == X86_OP_MEM:
                    v = op.mem.disp & 0xFFFFFFFF
                if v == new:
                    n += 1
        ok = (n == cnt)
        print('  0x%-6X -> 0x%-6X  %3d  %-4s (%s)' % (old, new, n, 'OK' if ok else 'BLAD', desc))
        if not ok:
            fails.append('mech 0x%X -> 0x%X: wystapien %d, oczekiwano %d' % (old, new, n, cnt))

    # sprawdzenie ze stare wartosci mechaniczne nie zostaly w operandach (poza celami innych podstawien)
    allowed_final = {0x4A80, 0x1AE08}  # 0x2820 -> 0x4A80; 0x515C -> 0x1AE08
    print('--- mechaniczne: brak pozostalych starych wartosci ---')
    for old, new, cnt, desc in MECH:
        if old in allowed_final:
            continue
        n = 0
        for ins in md2.disasm(data, tva):
            if ins.id == 0:
                continue
            for op in ins.operands:
                v = None
                if op.type == X86_OP_IMM:
                    v = op.imm & 0xFFFFFFFF
                elif op.type == X86_OP_MEM:
                    v = op.mem.disp & 0xFFFFFFFF
                if v == old:
                    n += 1
        ok = (n == 0)
        print('  stara 0x%-6X pozostalo %d  %s' % (old, n, 'OK' if ok else 'BLAD'))
        if not ok:
            fails.append('stara wartosc 0x%X pozostala %d razy' % (old, n))

    print()
    if fails:
        print('WYNIK: BLAD (%d)' % len(fails))
        for f in fails:
            print('  -', f)
        return 1
    print('WYNIK: OK - wszystkie kontrole spelnione')
    return 0


def write_table(entries):
    block = ['static const Patch PATCHES_ED[] = {']
    block += [fmt_entry(e) for e in entries]
    block.append('};')
    block = '\n'.join(block) + '\n'

    txt = open(PATCHES, 'rb').read().decode('utf-8')
    pat = re.compile(r'static const Patch PATCHES_ED\[\] = \{.*?\n\};', re.S)
    if not pat.search(txt):
        print('BLAD: brak tabeli PATCHES_ED w patches.h')
        return 1
    txt2 = pat.sub(lambda m: block, txt, count=1)
    open(PATCHES, 'wb').write(txt2.encode('utf-8'))
    print('zapisano %s (%d wpisow)' % (PATCHES, len(entries)))
    return 0


def main():
    pe, img = load_image()
    entries = build_entries(pe, img)
    print('=== wpisy Etap D (D-f/D-a/D-c/D-d/Lsc/D-e/D-v): %d ===' % len(entries))
    if '--verify' in sys.argv:
        return verify(pe, img, entries)
    bad = check_raw(pe, img, entries)
    if '--list' in sys.argv:
        for e in entries:
            print(fmt_entry(e))
    print('podsumowanie mechaniczne:')
    for old, new, cnt, desc in MECH:
        print('  0x%-6X -> 0x%-6X  x%-3d  %s' % (old, new, cnt, desc))
    print()
    if '--write' in sys.argv:
        if bad:
            print('UWAGA: %d bledow - nie zapisuje' % bad)
            return 1
        return write_table(entries)
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
