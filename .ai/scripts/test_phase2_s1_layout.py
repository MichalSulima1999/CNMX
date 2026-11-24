"""Test ukladu house_type po S1: symulacja parsera logicstock/logicproduction.

Nie uruchamia gry - odtwarza zapisy parsera na buforze 0x624 B i sprawdza,
czy pojedyncze pole nie wychodzi poza swoj obszar i nie niszczy sasiednich pol.

Uzycie: python .ai\\scripts\\test_phase2_s1_layout.py
"""
import sys

sys.stdout.reconfigure(encoding='utf-8')

SIZE = 0x624
REV = 0x37C          # revmap[good] = slot (bajt, 127)
PROD = 0x4D8         # prodmap[good] = indeks produkcji (bajt, 127)
CNT = 0x60           # liczba wpisow logicstock
ENT = 0x64           # wpisy 12 B
QTY = 0x118          # ilosc per slot
PCOUNT = 0x484       # liczba wpisow logicproduction
PLIST = 0x488        # lista produkcji (20 x dword)
FLAGS = 0x5E0        # bajt flagi (dawna kolizja prodmap[66])

rec = bytearray(SIZE)

# --- 1. wypelnienie revmap: 127 x 0xFF (rep stosb) ---
rec[REV:REV + 127] = b'\xFF' * 127

# --- 2. logicstock: HQ-like 50 wpisow + dobro 126 na koncu ---
GOODS = list(range(1, 51)) + [126]
for slot, g in enumerate(GOODS):
    assert rec[CNT] < 0x42, 'guard liczby wpisow'
    off = ENT + rec[CNT] * 12
    rec[off:off + 4] = g.to_bytes(4, 'little')
    rec[off + 4:off + 8] = (100).to_bytes(4, 'little')
    rec[off + 8] = 0
    rec[REV + g] = rec[CNT]          # mov [esi+edi+0x37C], al
    rec[CNT] += 1

# --- 3. logicproduction: 7 wpisow + dobro 126 ---
PGOODS = list(range(1, 8)) + [126]
for idx, g in enumerate(PGOODS):
    assert rec[PCOUNT] < 0x14, 'guard listy produkcji'
    assert g < 0x7F, 'limit indeksu dobra'
    rec[PLIST + rec[PCOUNT] * 4:PLIST + rec[PCOUNT] * 4 + 4] = g.to_bytes(4, 'little')
    rec[PROD + g] = rec[PCOUNT]      # mov [esi+eax+0x4D8], cl
    rec[PCOUNT] += 1


def i32(o):
    return int.from_bytes(rec[o:o + 4], 'little', signed=True)


def revmap_read(g):
    """Semantyka stubu S1: movsx eax, byte [base+good+0x37C] (0xFF -> -1)."""
    return int.from_bytes(rec[REV + g:REV + g + 1], 'little', signed=True)


fails = []
print('--- obszary ---')
print('  revmap  +0x%03X..+0x%03X (127 B)' % (REV, REV + 126))
print('  prodmap +0x%03X..+0x%03X (127 B)' % (PROD, PROD + 126))
if PROD + 127 > FLAGS:
    fails.append('prodmap wchodzi na +0x5E0')
if REV + 127 > PCOUNT:
    fails.append('revmap wchodzi na licznik logicproduction')
if ENT + 66 * 12 > REV:
    fails.append('66 wpisow logicstock wychodzi poza +0x37B')

print('--- logicstock (slot -> dobro) ---')
for slot, g in enumerate(GOODS):
    off = ENT + slot * 12
    if i32(off) != g:
        fails.append('wpis %d: dobro %d != %d' % (slot, i32(off), g))
    if revmap_read(g) != slot:
        fails.append('revmap[%d] = %d != %d' % (g, revmap_read(g), slot))
print('  wpisow: %d, revmap[126] = %d (slot %d)' % (rec[CNT], revmap_read(126), GOODS.index(126)))

print('--- logicproduction ---')
print('  wpisow: %d, prodmap[126] = %d' % (rec[PCOUNT], rec[PROD + 126]))

print('--- pola, ktore musza byc nietkniete ---')
checks = [
    (REV - 1, 'ostatni bajt wpisu 66 (+0x37B)'),
    (PCOUNT, 'licznik logicproduction +0x484'),
    (PCOUNT + 4, 'pierwsza pozycja listy produkcji +0x488'),
    (FLAGS, 'bajt flagi +0x5E0'),
    (0x5E4, 'pole +0x5E4'),
]
for off, name in checks:
    print('  +0x%03X = 0x%02X  (%s)' % (off, rec[off], name))

if rec[FLAGS] != 0:
    fails.append('prodmap[66] zepsul bajt flagi +0x5E0')
if rec[PCOUNT] != len(PGOODS):
    fails.append('licznik produkcji zepsuty')

print()
if fails:
    print('WYNIK: BLAD')
    for f in fails:
        print('  -', f)
    sys.exit(1)
print('WYNIK: OK - parser i odczyty mieszcza sie w rekordzie 0x624, bez kolizji')
