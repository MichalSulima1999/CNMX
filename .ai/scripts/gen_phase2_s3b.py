"""Phase 2 / S3-B1 - tabela statusow dobr 0..126 w rekordzie `unit`.

POMOCE DOWODOWE (.ai/docs/PLAN-2026-11-29-S3B-TABELA-STATUSOW.md):

  1) Obalone 29.11: ogon `+0xB8C..+0xC57` (osadzony obiekt 0xD0 B),
     `+0x328..+0x367` (tablice per-dobro), `+0x03C..+0x0D7` (zywe pole).
     "Zawsze zero w zapisach" != "wolne miejsce".

  2) Nowa lokalizacja: zapasowe bajty 1..3 dwordow `stan[]`
     (`unit+0x21C+4g`, g=0..66) - dowod: 1298 rekordow z 3 zapisow,
     bajty 1..3 zawsze zerowe, wartosci statusow 0x00..0x0E.
       status(g <= 66)  = bajt 0 dworda g      (BEZ ZMIAN - stare zapisy OK)
       status(67..126)  = unit+0x21D+4*(g-67)  (60 B, pojemnosc zapasu 67 B)

  3) KLUCZOWE: wanilia operuje na `stan[]` jako DWORODY (9 zapisow, 11 odczytow,
     2 RMW). Zapis dword zeruje bajty 1..3 (zniszczylby ogon), a odczyt dword
     zwraca `status | (ogon<<8)` (cichy blad predykatow `cmp ...,0xB`).
     => KAZDE z 22 miejsc dostepu musi byc bajtowe + dispatcher (code cave).
     Po tej zmianie w .text nie ma ani jednego dwordowego odczytu stan[].

  4) Dispatcher (code cave 0x4F241C, wolne 3045 B od 0x4F241B):
       g <= 66      -> unit+0x21C+4*g
       67 <= g<=126 -> unit+0x21D+4*(g-67)
       g > 126      -> eax = 0 (NULL) - odrzut, bez crashu.
       UWAGA: zapis pod NULL bylby bladem (access violation), a .text nie
       jest zapisywalny po patchu, wiec komorka "null" w .text jest
       niedopuszczalna. Kazda sciezka zapisu w cave sprawdza eax != 0
       przed `mov [eax],...` (kontrola: test_phase2_s3b_layout.py).

Uzycie:
  python .ai\\scripts\\gen_phase2_s3b.py            # pokaz + kontrola bajtow
  python .ai\\scripts\\gen_phase2_s3b.py --write    # zapisz do patches_ext.h
  python .ai\\scripts\\gen_phase2_s3b.py --verify   # naloz tabele i sprawdz
"""
import re
import struct
import sys

import capstone

sys.stdout.reconfigure(encoding='utf-8')

ROOT = r'G:\Games\CnMod 1.2'
EXE = ROOT + r'\CN.PLMOD.exe'
PATCHES = ROOT + r'\etapa_gen\patches_ext.h'
BASE = 0x400000

CAVE = 0x4F241C          # VA pierwszego bajtu code cave S3-B
CAVE_RVA = CAVE - BASE

F_GATE_DB20 = 0x42DB20   # bramka: can_produce && dobro w prodmap (ret 4)
F_GATE_DA65 = 0x42DA65   # bramka: "pozwalaj" (ret 4)

BEGIN = ('/* === PHASE2-S3b: tabela statusow dobr 0..126 w rekordzie unit ===\n'
         '   stan[g] = unit+0x21C+4*g dla g<=66 (bez zmian),\n'
         '             unit+0x21D+4*(g-67) dla 67<=g<=126 (ogon w zapasowych bajtach).\n'
         '   Wszystkie 22 dostepy do stan[] zamienione na bajtowe + dispatcher. */')
END = '/* === KONIEC PHASE2-S3b === */'
ANCHOR = '}; // === SPRITE RENDERER BOUND CHECK REMOVED ==='


# ---------------------------------------------------------------- assembler
class Asm:
    """Mini-asembler x86 z etykietami i fixupami (call/jmp/jcc)."""

    def __init__(self, base_va):
        self.base = base_va
        self.buf = bytearray()
        self.labels = {}
        self.fix = []

    @property
    def va(self):
        return self.base + len(self.buf)

    def label(self, name):
        assert name not in self.labels, name
        self.labels[name] = self.base + len(self.buf)

    def db(self, *vals):
        for v in vals:
            if isinstance(v, int):
                self.buf.append(v & 0xFF)
            else:
                self.buf.extend(v)
        return self

    def call(self, label):
        self.fix.append((len(self.buf) + 1, label, 'rel32'))
        self.buf.extend(b'\xE8\x00\x00\x00\x00')
        return self

    def call_abs(self, va):
        rel = va - (self.base + len(self.buf) + 5)
        self.buf.extend(b'\xE8' + struct.pack('<i', rel))
        return self

    def jmp(self, label):
        self.fix.append((len(self.buf) + 1, label, 'rel32'))
        self.buf.extend(b'\xE9\x00\x00\x00\x00')
        return self

    def jcc(self, cond, label):
        # cond: 0=o,2=b,4=e,5=ne,7=a,8=s,9=ns,12=l,13=ge,14=le,15=g
        self.fix.append((len(self.buf) + 1, label, 'rel8'))
        self.buf.extend(bytes([0x70 | cond, 0x00]))
        return self

    def resolve(self):
        for off, label, kind in self.fix:
            target = self.labels[label]
            if kind == 'rel32':
                rel = target - (self.base + off + 4)
                self.buf[off:off + 4] = struct.pack('<i', rel)
            else:
                rel = target - (self.base + off + 1)
                assert -128 <= rel <= 127, (label, rel)
                self.buf[off] = rel & 0xFF
        return bytes(self.buf)


def build_cave():
    """Buduje code cave S3-B. Zwraca (bajty, etykiety).

    Konwencja: `st_addr` zwraca adres bajtu statusu, a dla good > 126
    zwraca eax = 0 (NULL). KAZDA sciezka zapisu musi sprawdzic eax przed
    `mov [eax],...` - zapis pod NULL to access violation, a .text nie jest
    zapisywalny po patchu (w tym miejscu nie mozna uzyc komorki "null").
    """
    a = Asm(CAVE)

    # ---- st_addr: ecx=unit, eax=good -> eax=adres bajtu statusu ----------
    #      g > 126 -> eax = 0 (NULL); odczyt z NULL jest niedozwolony,
    #      wiec kazdy caller musi to sprawdzic.
    a.label('st_addr')
    a.db(0x83, 0xF8, 0x42).jcc(7, 'addr_tail')          # cmp eax,0x42 ; ja
    a.db(0x8D, 0x84, 0x81, 0x1C, 0x02, 0x00, 0x00)       # lea eax,[ecx+eax*4+0x21C]
    a.db(0xC3)
    a.label('addr_tail')
    a.db(0x83, 0xF8, 0x7E).jcc(7, 'addr_null')          # cmp eax,0x7E ; ja
    a.db(0x83, 0xE8, 0x43)                              # sub eax,0x43
    a.db(0x8D, 0x84, 0x81, 0x1D, 0x02, 0x00, 0x00)       # lea eax,[ecx+eax*4+0x21D]
    a.db(0xC3)
    a.label('addr_null')
    a.db(0x31, 0xC0)                                    # xor eax,eax (NULL)
    a.db(0xC3)

    # ---- st_get: ecx=unit, eax=good -> eax=status (0 dla g>126) ----------
    a.label('st_get')
    a.call('st_addr')
    a.db(0x85, 0xC0).jcc(4, 'get_zero')                 # test eax,eax ; je
    a.db(0x0F, 0xB6, 0x00)                              # movzx eax,byte [eax]
    a.db(0xC3)
    a.label('get_zero')
    a.db(0x31, 0xC0, 0xC3)                              # xor eax,eax ; ret

    # ---- st_get_edx: ecx=unit, eax=good -> edx=status, eax BEZ ZMIAN ---
    #      (uzywane w 0x44B53F, gdzie eax musi zostac numerem dobra)
    a.label('st_get_edx')
    a.db(0x53)                                         # push ebx
    a.db(0x8B, 0xD8)                                   # mov ebx,eax
    a.call('st_addr')                                  # eax = adres (lub 0)
    a.db(0x85, 0xC0).jcc(4, 'ge_zero')                 # test eax,eax ; je
    a.db(0x0F, 0xB6, 0x10)                             # movzx edx,byte [eax]
    a.jmp('ge_out')
    a.label('ge_zero')
    a.db(0x31, 0xD2)                                   # xor edx,edx
    a.label('ge_out')
    a.db(0x8B, 0xC3)                                   # mov eax,ebx
    a.db(0x5B)                                         # pop ebx
    a.db(0xC3)

    # ---- st_set_raw: ecx=unit, [esp+4]=good, [esp+8]=value -> bajt ------
    #      eax zachowane (waniliowy zapis dword nie niszczyl eax)
    a.label('st_set_raw')
    a.db(0x50)                                         # push eax
    a.db(0x8B, 0x44, 0x24, 0x08)                       # mov eax,[esp+8]  (good)
    a.db(0x8B, 0x54, 0x24, 0x0C)                       # mov edx,[esp+12] (value)
    a.call('st_addr')                                  # eax = adres (lub 0)
    a.db(0x85, 0xC0).jcc(4, 'sr_out')                  # test eax,eax ; je
    a.db(0x88, 0x10)                                   # mov [eax],dl
    a.label('sr_out')
    a.db(0x58)                                         # pop eax
    a.db(0xC2, 0x08, 0x00)                             # ret 8

    # ---- st_clear: ecx=unit, [esp+4]=good -> bajt 0, eax zachowane ------
    a.label('st_clear')
    a.db(0x50)                                         # push eax
    a.db(0x8B, 0x44, 0x24, 0x08)                       # mov eax,[esp+8]  (good)
    a.call('st_addr')                                  # eax = adres (lub 0)
    a.db(0x85, 0xC0).jcc(4, 'cl_out')                  # test eax,eax ; je
    a.db(0xC6, 0x00, 0x00)                             # mov byte [eax],0
    a.label('cl_out')
    a.db(0x58)                                         # pop eax
    a.db(0xC2, 0x04, 0x00)                             # ret 4

    # ---- st_cmp0 / st_cmpB: flagi jak po `cmp status,imm` ---------------
    #      eax zachowane (pop nie zmienia flag)
    for name, imm in (('st_cmp0', 0x00), ('st_cmpB', 0x0B)):
        a.label(name)
        a.db(0x50)                                     # push eax
        a.db(0x8B, 0x44, 0x24, 0x08)                   # mov eax,[esp+8] (good)
        a.call('st_get')                               # eax = status
        a.db(0x83, 0xF8, imm)                          # cmp eax,imm
        a.db(0x58)                                     # pop eax (flagi bez zmian)
        a.db(0xC2, 0x04, 0x00)                         # ret 4

    # ---- st_eq0/B/C/D/E: eax = 0 lub 1 (jak waniliowe `xor eax,eax;sete al`)
    for name, imm in (('st_eq0', 0x00), ('st_eqB', 0x0B), ('st_eqC', 0x0C),
                      ('st_eqD', 0x0D), ('st_eqE', 0x0E)):
        a.label(name)
        a.db(0x8B, 0x44, 0x24, 0x04)                   # mov eax,[esp+4]  (good)
        a.call('st_get')                               # eax = status
        a.db(0x3D, imm, 0x00, 0x00, 0x00)              # cmp eax,imm
        a.db(0x0F, 0x94, 0xC0)                          # sete al
        a.db(0x0F, 0xB6, 0xC0)                          # movzx eax,al  (eax=0/1)
        a.db(0xC2, 0x04, 0x00)                         # ret 4

    # ---- st_get2: zamiennik gettera FUN_0044B5D9 (eax=status) -----------
    a.label('st_get2')
    a.db(0x8B, 0x44, 0x24, 0x04)                       # mov eax,[esp+4]
    a.call('st_get')
    a.db(0xC2, 0x04, 0x00)                             # ret 4

    # ---- st_set2: zamiennik settera FUN_0044B5E7 (eax=value) -----------
    a.label('st_set2')
    a.db(0x8B, 0x44, 0x24, 0x08)                       # mov eax,[esp+8]  (value)
    a.db(0x8B, 0x54, 0x24, 0x04)                       # mov edx,[esp+4]  (good)
    a.db(0x50)                                         # push eax (value)
    a.db(0x52)                                         # push edx (good)
    a.call('st_set_raw')                              # [esp+4]=good,[esp+8]=value
    a.db(0x8B, 0x44, 0x24, 0x08)                       # mov eax,[esp+8]  (value)
    a.db(0xC2, 0x08, 0x00)                             # ret 8

    # ---- st_rmw: zamiennik FUN_0044B5F9 (inc/dec bajtowo) --------------
    #      stos: [esp+4]=good, [esp+8]=delta (jak waniliowo)
    a.label('st_rmw')
    a.db(0x8B, 0x44, 0x24, 0x04)                       # mov eax,[esp+4]  (good)
    a.db(0x8B, 0x54, 0x24, 0x08)                       # mov edx,[esp+8]  (delta)
    a.db(0x53)                                         # push ebx
    a.call('st_addr')                                  # eax = adres (lub 0)
    a.db(0x85, 0xC0).jcc(5, 'rmw_ok')                  # test eax,eax ; jne
    a.db(0x5B, 0xC2, 0x08, 0x00)                       # pop ebx ; ret 8
    a.label('rmw_ok')
    a.db(0x8B, 0xD8)                                   # mov ebx,eax
    a.db(0x0F, 0xB6, 0x0B)                             # movzx ecx,byte [ebx]
    a.db(0x85, 0xD2).jcc(12, 'rmw_dec')                 # test edx,edx ; jl
    a.jcc(14, 'rmw_done')                             # jle (delta==0)
    a.label('rmw_inc')
    a.db(0x83, 0xF9, 0x0B).jcc(13, 'rmw_done')         # cmp ecx,0x0B ; jge
    a.db(0x41)                                         # inc ecx
    a.db(0x88, 0x0B)                                   # mov [ebx],cl
    a.db(0x4A)                                         # dec edx
    a.db(0x85, 0xD2).jcc(15, 'rmw_inc')                # test edx,edx ; jg
    a.jmp('rmw_done')
    a.label('rmw_dec')
    a.db(0x83, 0xF9, 0x00).jcc(14, 'rmw_done')         # cmp ecx,0 ; jle
    a.db(0x49)                                         # dec ecx
    a.db(0x88, 0x0B)                                   # mov [ebx],cl
    a.db(0x42)                                         # inc edx
    a.db(0x85, 0xD2).jcc(12, 'rmw_dec')                # test edx,edx ; js
    a.label('rmw_done')
    a.db(0x5B)                                         # pop ebx
    a.db(0xC2, 0x08, 0x00)                             # ret 8

    # ---- st_scan: zamiennik FUN_0042C91C (>=2 statusy 1..0x0B) ---------
    a.label('st_scan')
    a.db(0x53, 0x56)                                   # push ebx ; push esi
    a.db(0x31, 0xD2)                                   # xor edx,edx (licznik)
    a.db(0x31, 0xF6)                                   # xor esi,esi (good)
    a.label('scan_loop')
    a.db(0x89, 0xF0)                                   # mov eax,esi
    a.call('st_addr')                                  # ecx = unit (niezmieniony!)
    a.db(0x85, 0xC0).jcc(4, 'scan_next')               # test eax,eax ; je
    a.db(0x0F, 0xB6, 0x00)                             # movzx eax,byte [eax]
    a.db(0x83, 0xF8, 0x0B).jcc(7, 'scan_next')         # cmp eax,0x0B ; jg
    a.db(0x85, 0xC0).jcc(14, 'scan_next')              # test eax,eax ; jle
    a.db(0x85, 0xD2).jcc(5, 'scan_found')              # test edx,edx ; jne
    a.db(0x42)                                         # inc edx
    a.label('scan_next')
    a.db(0x46)                                         # inc esi
    a.db(0x83, 0xFE, 0x7F).jcc(12, 'scan_loop')        # cmp esi,0x7F ; jl
    a.db(0x31, 0xC0).jmp('scan_out')                   # xor eax,eax
    a.label('scan_found')
    a.db(0xB8, 0x01, 0x00, 0x00, 0x00)                 # mov eax,1
    a.label('scan_out')
    a.db(0x5E, 0x5B, 0xC3)                             # pop esi ; pop ebx ; ret

    # ---- st_put: ecx=unit, edi=good, dl=value -> bajt -------------------
    a.label('st_put')
    a.db(0x89, 0xF8)                                   # mov eax,edi
    a.call('st_addr')                                  # eax = adres (lub 0)
    a.db(0x85, 0xC0).jcc(4, 'put_done')                # test eax,eax ; je
    a.db(0x88, 0x10)                                   # mov [eax],dl
    a.label('put_done')
    a.db(0xC3)

    # ---- st_refresh_tail: przeliczenie statusow 67..126 ----------------
    #  Wywolywane z 0x44B22E (zastepuje `mov esi,ecx; xor edi,edi; inc edi`),
    #  konczy z esi=unit, edi=1 - jak oryginal.
    #  Logika = wierna kopia petli waniliowej (0x44B239..0x44B271):
    #    can_produce[g]==0            -> 0x0C
    #    0x42DB20(unit,g)==0          -> 0x0D
    #    0x42DA65(unit,g)==0          -> 0x0E
    #    0x42DA65(unit,g)!=0          -> 0x00
    a.label('st_refresh_tail')
    a.db(0x8B, 0xF1)                                   # mov esi,ecx (unit)
    a.db(0xBF, 0x43, 0x00, 0x00, 0x00)                 # mov edi,67
    a.label('tail_loop')
    # movzx eax,byte [esi+edi+0x195]  (SIB: base=esi, index=edi)
    a.db(0x0F, 0xB6, 0x84, 0x3E, 0x95, 0x01, 0x00, 0x00)
    a.db(0x84, 0xC0).jcc(5, 'tail_db20')               # test al,al ; jne
    a.db(0xB2, 0x0C, 0x8B, 0xCE)                       # mov dl,0x0C ; mov ecx,esi
    a.call('st_put').jmp('tail_next')                 # -> 0x0C
    a.label('tail_db20')
    a.db(0x57, 0x8B, 0xCE)                             # push edi ; mov ecx,esi
    a.call_abs(F_GATE_DB20)                           # 0x42DB20 (ret 4)
    a.db(0x84, 0xC0).jcc(5, 'tail_set0D')              # test al,al ; jne
    a.db(0xB2, 0x0D, 0x8B, 0xCE)                       # mov dl,0x0D ; mov ecx,esi
    a.call('st_put').jmp('tail_next')                 # -> 0x0D
    a.label('tail_set0D')
    a.db(0x57, 0x8B, 0xCE)                             # push edi ; mov ecx,esi
    a.call_abs(F_GATE_DA65)                           # 0x42DA65 (ret 4)
    a.db(0x84, 0xC0).jcc(5, 'tail_set00')              # test al,al ; jne
    a.db(0xB2, 0x0E, 0x8B, 0xCE)                       # mov dl,0x0E ; mov ecx,esi
    a.call('st_put').jmp('tail_next')                 # -> 0x0E
    a.label('tail_set00')
    a.db(0xB2, 0x00, 0x8B, 0xCE)                       # mov dl,0x00 ; mov ecx,esi
    a.call('st_put')                                  # -> 0x00
    a.label('tail_next')
    a.db(0x47)                                         # inc edi
    a.db(0x83, 0xFF, 0x7F).jcc(12, 'tail_loop')        # cmp edi,0x7F ; jl
    a.db(0x31, 0xFF, 0x47)                             # xor edi,edi ; inc edi
    a.db(0xC3)

    return a.resolve(), a.labels


CAVE_BYTES, CAVE_LABELS = build_cave()

# Publiczne punkty wejscia stubow cave. Pozostale etykiety (addr_tail,
# rmw_ok, scan_loop, ...) to wnetrza osiagane przez galezie - NIE sa
# punktami wejscia (analiza CFG po nich dawalaby falszywe alarmy).
STUBS = ['st_addr', 'st_get', 'st_get_edx', 'st_set_raw', 'st_clear',
         'st_cmp0', 'st_cmpB', 'st_eq0', 'st_eqB', 'st_eqC', 'st_eqD',
         'st_eqE', 'st_get2', 'st_set2', 'st_rmw', 'st_scan', 'st_put',
         'st_refresh_tail']


# ------------------------------------------------------------------ miejsca
# (rva, off, size, expected_old | None, opis)
# `expected_old` = bajty w SUROWYM CN.PLMOD.exe (prefix len(expected_old) bajtow
# miejsca musi sie zgadzac).
SITES = [
    # --- FUN_0044B226: zapisy statusow w petli 1..66 -> bajtowe ---------
    (0x4B243, 0, 6, bytes.fromhex('c7030c000000'),
     'FUN_0044B226 status[g]=0x0C: zapis dword -> bajt (chroni ogon)'),
    (0x4B257, 0, 6, bytes.fromhex('c7030d000000'),
     'FUN_0044B226 status[g]=0x0D: zapis dword -> bajt (chroni ogon)'),
    (0x4B271, 0, 2, bytes.fromhex('8903'),
     'FUN_0044B226 status[g]=eax: zapis dword -> bajt (chroni ogon)'),
    # --- wywolanie petli ogona 67..126 (5 B: mov esi,ecx;xor edi,edi;inc edi)
    (0x4B22E, 0, 5, bytes.fromhex('8bf133ff47'),
     'FUN_0044B226: wywolanie przeliczenia statusow 67..126 (code cave)'),
    # --- FUN_0044B2FA: zapisy/odczyty statusow --------------------------
    (0x4B2EA, 0, 11, bytes.fromhex('c784861c0200000b000000'),
     'FUN_0044B2FA status[g]=0x0B: zapis przez dispatcher (bajt)'),
    (0x4B356, 0, 8, bytes.fromhex('83a4861c02000000'),
     'FUN_0044B2FA status[g]=0: czyszczenie przez dispatcher (bajt)'),
    (0x4B360, 0, 11, bytes.fromhex('c784861c0200000e000000'),
     'FUN_0044B2FA status[g]=0x0E: zapis przez dispatcher (bajt)'),
    (0x4B3D3, 0, 8, bytes.fromhex('83a4861c02000000'),
     'FUN_0044B2FA status[g]=0: czyszczenie przez dispatcher (bajt)'),
    (0x4B3EC, 0, 8, bytes.fromhex('83bc861c02000000'),
     'FUN_0044B2FA status[g]==0: porownanie bajtowe przez dispatcher'),
    (0x4B41A, 0, 11, bytes.fromhex('c784861c0200000b000000'),
     'FUN_0044B2FA status[g]=0x0B: zapis przez dispatcher (bajt)'),
    (0x4B471, 0, 11, bytes.fromhex('c784861c0200000b000000'),
     'FUN_0044B2FA status[g]=0x0B: zapis przez dispatcher (bajt)'),
    # --- FUN_0044B4A7 ---------------------------------------------------
    (0x4B4AD, 0, 8, bytes.fromhex('83bc861c0200000b'),
     'FUN_0044B4A7 status[g]==0x0B: porownanie bajtowe przez dispatcher'),
    (0x4B4D4, 0, 8, bytes.fromhex('83bc861c02000000'),
     'FUN_0044B4A7 status[g]==0: porownanie bajtowe przez dispatcher'),
    # --- FUN_0044B51C (kursor) -----------------------------------------
    (0x4B53F, 0, 7, bytes.fromhex('8b94811c020000'),
     'FUN_0044B51C odczyt statusu: dword -> bajt przez dispatcher'),
    # --- predykaty/getter/setter/RMW (jmp do cave) ---------------------
    (0x4B576, 0, 5, bytes.fromhex('8b542404'),
     'FUN_0044B576 (status==0x0B): jmp do cave, odczyt bajtowy'),
    (0x4B58A, 0, 5, bytes.fromhex('8b542404'),
     'FUN_0044B58A (status==0): jmp do cave, odczyt bajtowy'),
    (0x4B59D, 0, 5, bytes.fromhex('8b542404'),
     'FUN_0044B59D (status==0x0C): jmp do cave, odczyt bajtowy'),
    (0x4B5B1, 0, 5, bytes.fromhex('8b542404'),
     'FUN_0044B5B1 (status==0x0D): jmp do cave, odczyt bajtowy'),
    (0x4B5C5, 0, 5, bytes.fromhex('8b542404'),
     'FUN_0044B5C5 (status==0x0E): jmp do cave, odczyt bajtowy'),
    (0x4B5D9, 0, 5, bytes.fromhex('8b442404'),
     'FUN_0044B5D9 getter statusu: jmp do cave, odczyt bajtowy'),
    (0x4B5E7, 0, 5, bytes.fromhex('8b442408'),
     'FUN_0044B5E7 setter statusu: jmp do cave, zapis bajtowy'),
    (0x4B5F9, 0, 5, bytes.fromhex('8b542408'),
     'FUN_0044B5F9 inc/dec statusu: jmp do cave, operacje bajtowe'),
    # --- FUN_0042C91C: skan statusow 0..126 ----------------------------
    (0x2C91C, 0, 45, bytes.fromhex('5632d233f68d811c0200008b08'),
     'FUN_0042C91C skan statusow: petla 0..126 w code cave (bajtowo)'),
]

# Granice: 0x43 -> 0x7F (gorne granice, good < 0x7F)
# UWAGA (2026-12-08, S3-B2): panel produkcji (0x0C6BF7) i okno czlowieka
# (0x0AC6E9) PODNIESIONE do 0x7F w patches_ext.h (nie w tym bloku S3b).
# Wczesniejszy wpis "nie podnoszone" dotyczyl ryzyka NULL-deref:
#   wiersz UI rysuje przez 0x42F710 -> 0x42BCAE(good*2), a ta funkcja
#   zwraca NULL dla brakujacego dobra -> "%s [%d]" w 0x40EDC8 = NULL-deref.
# Ryzyko zostalo rozwiazane po stronie danych/kodu:
#   1) nazwa dobra 67 dodana do goods.ini (2026-12-06),
#   2) tabela ikon dob [0x568740] rozszerzona do 127 wpisow (0x7E7D0,
#      0x8A193, 0x8A254 -> 0x7F, 2026-12-06),
#   3) cave S3-B1 "st_refresh_tail" (0x4F25D3) inicjuje statusy dóbr
#      67..126 na 0x0C (can_produce=0) lub 0x0D (g nie w prodmap[job]) -
#      oba stany POMIJANE sa przez 0x44B59D/0x44B5B1 ZANIM pobrana zostanie
#      nazwa, wiec dobra 68..126 (bez nazw) nigdy nie wywolaja 0x42F710.
# W panelu dodatkowo bramki danych (0x42DB20 + 0x42DA65) odfiltrowuja
# dobra bez wpisow w prodmap[job].
# Opis: .ai/docs/HANDOFF-2026-12-08-S3B2-GRANICE-UI-DOBRA-67.md
BOUNDS = [
    (0x4B52F, 0, 1, 0x7F,
     'FUN_0044B51C zawijanie kursora statusow: 0x43 -> 0x7F (dobra 0..126)'),
]

# Wpisy do usuniecia z tabeli (petla skanu idzie do cave)
OBSOLETE_RVAS = [0x002C93E]

# Miejsca, w ktorych patch jest `jmp` na WEJSCIU funkcji - caly ogon
# oryginalnej funkcji jest wtedy martwy (nieosiagalny), wiec patch nie musi
# konczyc sie na granicy instrukcji. W pozostalych miejscach MUSI.
DEAD_TAIL_SITES = {0x4B576, 0x4B58A, 0x4B59D, 0x4B5B1, 0x4B5C5,
                   0x4B5D9, 0x4B5E7, 0x4B5F9}


def check_site_boundaries():
    """Kazde miejsce patchu (poza ogonami martwymi) musi konczyc sie
    DOKLADNIE na granicy instrukcji w surowym EXE - inaczej zostaje
    "osierocony" bajt, ktory po patchu dekoduje sie jako smieciowa
    instrukcja (blad znaleziony 02.12 przy 0x44B356/0x44B3D3)."""
    img = load_image()
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    md.detail = True
    bad = 0
    print('=== kontrola granic instrukcji w miejscach patchu ===')
    for rva, off, size, old, desc in SITES:
        va = BASE + rva + off
        blob = bytes(img[rva + off:rva + off + size + 16])
        bounds = []
        acc = 0
        for ins in md.disasm(blob, va):
            acc += ins.size
            bounds.append(acc)
            if acc >= size:
                break
        ok = size in bounds
        dead = rva in DEAD_TAIL_SITES
        if not ok and dead:
            ok = True
        print('  0x%07X  %2d B  granice %-20s %s%s' % (
            rva, size, str(bounds), 'OK' if ok else 'OSIEROCONY BAJT',
            '  (ogon martwy)' if dead else ''))
        if not ok:
            bad += 1
    return bad


def call_rel(site_rva, target_va):
    """E8 rel32 od adresu site_rva (RVA) do target_va (VA)."""
    rel = target_va - (BASE + site_rva + 5)
    return b'\xE8' + struct.pack('<i', rel)


def call_rel_at(site_rva, call_off, target_va):
    """E8 rel32 umieszczone pod offsetem `call_off` w miejscu patchu.

    UWAGA: relacja liczona jest od adresu SAMEGO `call`, nie od poczatku
    miejsca patchu (przy prefiksie `push/mov` roznica to 3-5 B).
    """
    rel = target_va - (BASE + site_rva + call_off + 5)
    return b'\xE8' + struct.pack('<i', rel)


def jmp_rel(site_rva, target_va):
    rel = target_va - (BASE + site_rva + 5)
    return b'\xE9' + struct.pack('<i', rel)


def build_site_bytes(rva, size, old):
    """Nowe bajty dla danego miejsca (uzywa CAVE_LABELS)."""
    if rva == 0x4B243:
        return b'\xC6\x03\x0C' + b'\x90' * 3
    if rva == 0x4B257:
        return b'\xC6\x03\x0D' + b'\x90' * 3
    if rva == 0x4B271:
        return b'\x88\x03'
    if rva == 0x4B22E:
        return call_rel(rva, CAVE_LABELS['st_refresh_tail'])
    if rva == 0x4B2EA:
        return (b'\x6A\x0B\x50\x8B\xCE'
                + call_rel_at(rva, 5, CAVE_LABELS['st_set_raw']) + b'\x90')
    if rva == 0x4B356:
        return (b'\x50\x8B\xCE'
                + call_rel_at(rva, 3, CAVE_LABELS['st_clear']))
    if rva == 0x4B360:
        return (b'\x6A\x0E\x50\x8B\xCE'
                + call_rel_at(rva, 5, CAVE_LABELS['st_set_raw']) + b'\x90')
    if rva == 0x4B3D3:
        return (b'\x50\x8B\xCE'
                + call_rel_at(rva, 3, CAVE_LABELS['st_clear']))
    if rva == 0x4B3EC:
        return b'\x50\x8B\xCE' + call_rel_at(rva, 3, CAVE_LABELS['st_cmp0'])
    if rva == 0x4B41A:
        return (b'\x6A\x0B\x50\x8B\xCE'
                + call_rel_at(rva, 5, CAVE_LABELS['st_set_raw']) + b'\x90')
    if rva == 0x4B471:
        return (b'\x6A\x0B\x50\x8B\xCE'
                + call_rel_at(rva, 5, CAVE_LABELS['st_set_raw']) + b'\x90')
    if rva == 0x4B4AD:
        return b'\x50\x8B\xCE' + call_rel_at(rva, 3, CAVE_LABELS['st_cmpB'])
    if rva == 0x4B4D4:
        return b'\x50\x8B\xCE' + call_rel_at(rva, 3, CAVE_LABELS['st_cmp0'])
    if rva == 0x4B53F:
        return call_rel(rva, CAVE_LABELS['st_get_edx']) + b'\x90' * 2
    if rva == 0x4B576:
        return jmp_rel(rva, CAVE_LABELS['st_eqB'])
    if rva == 0x4B58A:
        return jmp_rel(rva, CAVE_LABELS['st_eq0'])
    if rva == 0x4B59D:
        return jmp_rel(rva, CAVE_LABELS['st_eqC'])
    if rva == 0x4B5B1:
        return jmp_rel(rva, CAVE_LABELS['st_eqD'])
    if rva == 0x4B5C5:
        return jmp_rel(rva, CAVE_LABELS['st_eqE'])
    if rva == 0x4B5D9:
        return jmp_rel(rva, CAVE_LABELS['st_get2'])
    if rva == 0x4B5E7:
        return jmp_rel(rva, CAVE_LABELS['st_set2'])
    if rva == 0x4B5F9:
        return jmp_rel(rva, CAVE_LABELS['st_rmw'])
    if rva == 0x2C91C:
        # call st_scan + NOP-y + ret (funkcja konczy sie w 0x42C948)
        return (call_rel(rva, CAVE_LABELS['st_scan'])
                + b'\x90' * (size - 6) + b'\xC3')
    raise KeyError(hex(rva))


def build_entries():
    """Zwraca liste wpisow (rva, off, size, bytes, desc) - max 8 B na wpis."""
    out = []
    for rva, off, size, old, desc in SITES:
        new = build_site_bytes(rva, size, old)
        assert len(new) == size, (hex(rva), len(new), size)
        i = 0
        while i < len(new):
            chunk = new[i:i + 8]
            out.append((rva + off + i, 0, len(chunk), chunk,
                        desc if i == 0 else desc + ' (kont.)'))
            i += len(chunk)
    # cave: podziel na porcje <= 8 B
    i = 0
    while i < len(CAVE_BYTES):
        chunk = CAVE_BYTES[i:i + 8]
        out.append((CAVE_RVA + i, 0, len(chunk), chunk,
                    'S3b code cave (dispatcher stan[]) 0x%X' % (CAVE + i)
                    if i == 0 else 'S3b code cave (kont.) 0x%X' % (CAVE + i)))
        i += len(chunk)
    return out


def fmt_entry(e):
    rva, off, size, by, desc = e
    b = ', '.join('0x%02X' % x for x in by) + ', 0x00' * (8 - len(by))
    return '    { 0x%07X, %d, %d, { %s }, "%s" },' % (rva, off, size, b,
                                                     desc.replace('"', "'"))


def load_image():
    return bytearray(open(EXE, 'rb').read())


def parse_table(txt):
    """Zwraca liste (rva, off, size, bytes) z tekstu patches_ext.h."""
    out = []
    for m in re.finditer(r'\{\s*0x([0-9A-Fa-f]+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*\{([^}]*)\}',
                         txt):
        rva = int(m.group(1), 16)
        off = int(m.group(2))
        size = int(m.group(3))
        by = bytes(int(x, 16) for x in re.findall(r'0x([0-9A-Fa-f]{2})', m.group(4)))
        out.append((rva, off, size, by))
    return out


def apply_table(img, entries=None):
    if entries is None:
        entries = parse_table(open(PATCHES, encoding='utf-8', errors='replace').read())
    n = 0
    for rva, off, size, by in entries:
        img[rva + off:rva + off + size] = by[:size]
        n += 1
    return n


def strip_comments(text):
    out, i, n = [], 0, len(text)
    while i < n:
        if text.startswith('/*', i):
            j = text.find('*/', i + 2)
            if j < 0:
                return None
            out.append(' ')
            i = j + 2
        elif text.startswith('//', i):
            j = text.find('\n', i)
            i = n if j < 0 else j
        else:
            out.append(text[i])
            i += 1
    return ''.join(out)


def check_raw(entries):
    """Kontrola bajtow wzgledem surowego EXE (bez patchow)."""
    img = load_image()
    bad = 0
    print('=== kontrola bajtow wzgledem surowego EXE ===')
    for rva, off, size, old, desc in SITES:
        cur = bytes(img[rva + off:rva + off + size])
        ok = cur[:len(old)] == old
        print('  0x%07X  %2d B  jest %-26s oczekiwano %-26s %s' % (
            rva, size, cur.hex(' '), old.hex(' '), 'OK' if ok else 'ROZBIEZNOSC'))
        if not ok:
            bad += 1
    cave_now = bytes(img[CAVE_RVA:CAVE_RVA + len(CAVE_BYTES)])
    ok = cave_now == bytes(len(CAVE_BYTES))
    print('  cave 0x%X (%d B) w surowym EXE: %s' % (
        CAVE, len(CAVE_BYTES), 'zeros OK' if ok else 'NIE ZERO - BLAD'))
    if not ok:
        bad += 1
    return bad


def check_cave_refs():
    """Nie moze byc danych wskazujacych na nasz cave (poza samym cave)."""
    img = load_image()
    lo, hi = CAVE - 0x40, CAVE + len(CAVE_BYTES) + 0x40
    bad = 0
    for i in range(len(img) - 4):
        if CAVE_RVA <= i < CAVE_RVA + len(CAVE_BYTES):
            continue
        v = int.from_bytes(img[i:i + 4], 'little')
        if lo <= v <= hi:
            print('  UWAGA: offset 0x%X zawiera wskaznik 0x%08X do cave' % (i, v))
            bad += 1
    print('=== wskaznikow do cave (0x%X..0x%X): %d ===' % (lo, hi, bad))
    return bad


def check_not_commented():
    txt = open(PATCHES, 'rb').read().decode('utf-8')
    stripped = strip_comments(txt)
    if stripped is None:
        print('  BLAD: niezamkniety komentarz /* w patches_ext.h')
        return 1
    entries = re.findall(r'\{\s*0x([0-9A-Fa-f]+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*\{', stripped)
    rvas = set(int(a, 16) for a, _, _ in entries)
    bad = 0
    want = [rva for rva, _, _, _, _ in SITES]
    print('  wpisow poza komentarzami: %d' % len(entries))
    for rva in want:
        ok = rva in rvas
        print('    0x%07X %s' % (rva, 'OK' if ok else 'BRAK'))
        if not ok:
            bad += 1
    return bad


def write_table():
    entries = build_entries()
    block = [BEGIN]
    block += [fmt_entry(e) for e in entries]
    block.append(END)
    block = '\n'.join(block) + '\n'

    txt = open(PATCHES, 'rb').read().decode('utf-8')

    # 1) usun wpis nieaktualny (petla skanu idzie do cave)
    for rva in OBSOLETE_RVAS:
        pat = re.compile(r'^[ \t]*\{ 0x%07X,[^\n]*\n' % rva, re.M)
        txt, n = pat.subn('', txt)
        print('usunieto wpis nieaktualny 0x%07X: %d' % (rva, n))

    # 2) popraw granice 0x43 -> 0x7F (istniejace wpisy)
    for rva, off, size, val, desc in BOUNDS:
        pat = re.compile(r'^([ \t]*)\{ 0x%07X, %d, %d, \{[^}]*\}, "[^"]*" \},$' % (
            rva, off, size), re.M)
        m = pat.search(txt)
        if not m:
            print('UWAGA: nie znaleziono wpisu 0x%07X do aktualizacji' % rva)
            continue
        new_line = '%s{ 0x%07X, %d, %d, { 0x%02X, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00 }, "%s" },' % (
            m.group(1), rva, off, size, val, desc.replace('"', "'"))
        txt = txt[:m.start()] + new_line + txt[m.end():]
        print('zaktualizowano wpis 0x%07X -> 0x%02X' % (rva, val))

    # 3) blok S3b
    if BEGIN in txt:
        txt = re.sub(re.escape(BEGIN) + r'.*?' + re.escape(END) + r'\n', block, txt,
                     flags=re.S)
        print('zaktualizowano blok PHASE2-S3b')
    else:
        if ANCHOR not in txt:
            print('BLAD: brak kotwicy do wstawienia bloku')
            return 1
        txt = txt.replace(ANCHOR, block + ANCHOR, 1)
        print('wstawiono blok PHASE2-S3b (%d wpisow)' % len(entries))

    open(PATCHES, 'wb').write(txt.encode('utf-8'))
    print('zapisano', PATCHES)
    if check_not_commented():
        print('BLAD: wpisy S3b nie sa widoczne dla kompilatora')
        return 1
    return 0


def verify():
    img = load_image()
    n = apply_table(img)
    print('=== verify: nalozono %d wpisow z patches_ext.h ===' % n)

    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    md.detail = True
    fails = []

    def dis(va, count=1, size=64):
        off = va - BASE
        return list(md.disasm(bytes(img[off:off + size]), va))[:count]

    def expect(va, mnem, opsub, note):
        ins = dis(va, 1)
        if not ins:
            fails.append('%s: brak instrukcji @0x%X' % (note, va))
            print('  0x%08X  BRAK  (%s)' % (va, note))
            return
        i = ins[0]
        ok = i.mnemonic == mnem
        if ok and opsub:
            ok = opsub in i.op_str
        print('  0x%08X  %-8s %-36s %s  (%s)' % (
            va, i.mnemonic, i.op_str, 'OK' if ok else 'BLAD', note))
        if not ok:
            fails.append('%s: 0x%X -> %s %s' % (note, va, i.mnemonic, i.op_str))

    def expect_cave(va, mnem, label, note):
        """Sprawdza, ze instrukcja (call/jmp) celuje w konkretny stub cave."""
        ins = dis(va, 1)
        if not ins:
            fails.append('%s: brak instrukcji @0x%X' % (note, va))
            print('  0x%08X  BRAK  (%s)' % (va, note))
            return
        i = ins[0]
        tgt = 0
        if i.operands and i.operands[0].type == capstone.x86.X86_OP_IMM:
            tgt = i.operands[0].imm & 0xFFFFFFFF
        want = CAVE_LABELS[label]
        ok = i.mnemonic == mnem and tgt == want
        print('  0x%08X  %-8s %-36s %s  (%s -> %s, oczekiwano 0x%X)' % (
            va, i.mnemonic, i.op_str, 'OK' if ok else 'BLAD', note, label, want))
        if not ok:
            fails.append('%s: 0x%X -> %s 0x%X (oczekiwano %s 0x%X)' % (
                note, va, i.mnemonic, tgt, mnem, want))

    print('--- miejsca dostepu do stan[] (po patchach) ---')
    expect(0x44B243, 'mov', 'byte ptr [ebx]', 'zapis 0x0C bajtowo')
    expect(0x44B257, 'mov', 'byte ptr [ebx]', 'zapis 0x0D bajtowo')
    expect(0x44B271, 'mov', 'byte ptr [ebx]', 'zapis eax bajtowo')
    expect_cave(0x44B22E, 'call', 'st_refresh_tail', 'wywolanie przeliczenia ogona')
    expect(0x44B2EA, 'push', '0xb', 'zapis 0x0B przez dispatcher')
    expect(0x44B356, 'push', 'eax', 'czyszczenie bajtowe')
    expect_cave(0x44B359, 'call', 'st_clear', 'czyszczenie bajtowe')
    expect(0x44B360, 'push', '0xe', 'zapis 0x0E przez dispatcher')
    expect(0x44B3D3, 'push', 'eax', 'czyszczenie bajtowe')
    expect_cave(0x44B3D6, 'call', 'st_clear', 'czyszczenie bajtowe')
    expect(0x44B3EC, 'push', 'eax', 'porownanie bajtowe')
    expect_cave(0x44B3EF, 'call', 'st_cmp0', 'porownanie bajtowe')
    expect(0x44B41A, 'push', '0xb', 'zapis 0x0B przez dispatcher')
    expect(0x44B471, 'push', '0xb', 'zapis 0x0B przez dispatcher')
    expect(0x44B4AD, 'push', 'eax', 'porownanie 0x0B bajtowe')
    expect_cave(0x44B4B0, 'call', 'st_cmpB', 'porownanie 0x0B bajtowe')
    expect(0x44B4D4, 'push', 'eax', 'porownanie 0 bajtowe')
    expect_cave(0x44B4D7, 'call', 'st_cmp0', 'porownanie 0 bajtowe')
    expect_cave(0x44B53F, 'call', 'st_get_edx', 'odczyt bajtowy (kursor)')
    expect_cave(0x44B576, 'jmp', 'st_eqB', 'predykat ==0x0B -> cave')
    expect_cave(0x44B58A, 'jmp', 'st_eq0', 'predykat ==0 -> cave')
    expect_cave(0x44B59D, 'jmp', 'st_eqC', 'predykat ==0x0C -> cave')
    expect_cave(0x44B5B1, 'jmp', 'st_eqD', 'predykat ==0x0D -> cave')
    expect_cave(0x44B5C5, 'jmp', 'st_eqE', 'predykat ==0x0E -> cave')
    expect_cave(0x44B5D9, 'jmp', 'st_get2', 'getter -> cave')
    expect_cave(0x44B5E7, 'jmp', 'st_set2', 'setter -> cave')
    expect_cave(0x44B5F9, 'jmp', 'st_rmw', 'inc/dec -> cave')
    expect_cave(0x42C91C, 'call', 'st_scan', 'skan statusow -> cave')
    ins = dis(0x42C948, 1)
    ok = bool(ins) and ins[0].mnemonic == 'ret'
    print('  0x%08X  %-8s %-36s %s  (koniec funkcji skanu)' % (
        0x42C948, ins[0].mnemonic if ins else 'BRAK',
        ins[0].op_str if ins else '', 'OK' if ok else 'BLAD'))
    if not ok:
        fails.append('brak ret na koncu funkcji skanu')

    print('--- granice 0x7F ---')
    expect(0x44B529, 'cmp', '0x7f', 'zawijanie kursora (imediat w 0x44B52F)')

    print('--- code cave (dispatcher) ---')
    for name in sorted(CAVE_LABELS, key=lambda k: CAVE_LABELS[k]):
        va = CAVE_LABELS[name]
        ins = dis(va, 1)
        txt = ('%s %s' % (ins[0].mnemonic, ins[0].op_str)) if ins else 'BRAK'
        print('  0x%08X  %-16s %s' % (va, name, txt))

    print('--- kontrola: brak dwordowych dostepow do stan[] w klastrze ---')
    # Ruch po kodzie osiagnietnym (jak w test_phase2_s3b_layout.py):
    # startujemy z wejsc klastru, idziemy linia w przod, konczymy na `ret`
    # oraz na `jmp` do cave (za nim jest martwy kod wanilii).
    md2 = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    md2.detail = True
    md2.skipdata = True
    clusters = [(0x42C900, 0x42C960), (0x44B200, 0x44B660)]
    entries = [0x42C91C, 0x44B226, 0x44B2FA, 0x44B4A7, 0x44B4FC, 0x44B51C,
               0x44B576, 0x44B58A, 0x44B59D, 0x44B5B1, 0x44B5C5, 0x44B5D9,
               0x44B5E7, 0x44B5F9]
    bad = []
    allacc = []
    for entry in entries:
        va = entry
        for _ in range(400):
            ins = dis(va, 1)
            if not ins:
                break
            i = ins[0]
            for op in i.operands:
                if op.type != capstone.x86.X86_OP_MEM:
                    continue
                if (op.mem.disp & 0xFFFFFFFF) != 0x21C:
                    continue
                allacc.append((i.address, i.mnemonic, i.op_str, op.size))
                if op.size == 4 and i.mnemonic != 'lea':
                    if any(lo <= i.address < hi for lo, hi in clusters):
                        bad.append((i.address, i.mnemonic, i.op_str))
            if i.mnemonic in ('ret', 'retn'):
                break
            if i.mnemonic == 'jmp':
                try:
                    tgt = int(i.op_str, 16)
                except ValueError:
                    tgt = 0
                if CAVE <= tgt < CAVE + len(CAVE_BYTES):
                    break
            va = va + i.size
    for a, m, o in bad:
        print('  UWAGA: %08X %s %s' % (a, m, o))
    print('  dwordowe dostepy do +0x21C w osiagnietnym kodzie klastru: %d %s' % (
        len(bad), 'OK' if not bad else 'BLAD'))
    if bad:
        fails.append('pozostale dwordowe dostepy do stan[]')
    print('  wszystkie dostepy do +0x21C w .text (po patchach):')
    for a, m, o, s in allacc:
        print('    0x%08X  %-8s %-40s rozmiar=%d' % (a, m, o, s))

    print('--- kontrola: cave nie wchodzi na istniejacy kod ---')
    raw = load_image()
    occupied = [i for i in range(CAVE_RVA, CAVE_RVA + len(CAVE_BYTES)) if raw[i] != 0]
    print('  niezerowych bajtow w surowym EXE w zakresie cave: %d %s' % (
        len(occupied), 'OK' if not occupied else 'BLAD'))
    if occupied:
        fails.append('cave koliduje z istniejacym kodem')

    print('--- kontrola: wpisy poza komentarzami ---')
    if check_not_commented():
        fails.append('wpis S3b w komentarzu')

    print()
    if fails:
        print('WYNIK: BLAD (%d)' % len(fails))
        for f in fails:
            print('  -', f)
        return 1
    print('WYNIK: OK - wszystkie punkty kontrolne spelnione')
    return 0


def main():
    if '--verify' in sys.argv:
        return verify()
    entries = build_entries()
    print('=== wpisy PHASE2-S3b (%d) ===' % len(entries))
    print('  cave: 0x%X..0x%X (%d B)' % (CAVE, CAVE + len(CAVE_BYTES) - 1,
                                          len(CAVE_BYTES)))
    for name in sorted(CAVE_LABELS, key=lambda k: CAVE_LABELS[k]):
        print('    %-16s 0x%08X' % (name, CAVE_LABELS[name]))
    print()
    for e in entries:
        print(fmt_entry(e))
    print()
    bad = check_raw(entries)
    bad += check_cave_refs()
    bad += check_site_boundaries()
    print()
    if '--write' in sys.argv:
        return write_table() if bad == 0 else 1
    if bad:
        print('UWAGA: %d rozbieznosci - nie zapisuje' % bad)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
