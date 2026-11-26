"""Test semantyczny S1b: odczyt dobr specjalnych 18..22 nie wychodzi poza tabele.

Odtwarza uklad bajtow revmap[] po S1 (127 bajtow, 0xFF = brak) i liczy adres,
ktory FUN_00431CED tworzy z wartosci zwroconej przez FUN_00431F37:

    pHt + (htype*131 + slot)*12 + 0x68

Kryterium: po poprawce S1b slot ∈ {-1} ∪ {0..65}, wiec odczyt zostaje
w obrebie rekordu house_type danej ht. Przed poprawka dword z +0x3BC
dawal 0xFF31FFFF i adres 0xB2D998 (AV, crash 26.11.2026).
"""
import sys

sys.stdout.reconfigure(encoding='utf-8')

HTYPE = 9
STRIDE_HT = 0x624
BASE_REVMAP = 0x37C
BASE_ED = 0x68          # pole, ktore czyta FUN_00431CED
SLOT_LIMIT = 66         # logicstock: max 66 wpisow (0..65)

REVMAP_N = 127


def build_revmap(coal_slot=49):
    """Mapa bajtowa jak po S1: 0xFF (brak) + wybrane sloty."""
    rm = bytearray([0xFF] * REVMAP_N)
    rm[66] = coal_slot           # wegiel (potwierdzone logiem 26.11: good=66 -> slot=49)
    return rm


def dword_at(buf, off):
    return int.from_bytes(bytes(buf[off:off + 4]), 'little')


def sbyte_at(buf, off):
    b = buf[off]
    return b - 256 if b >= 128 else b


def ed_addr(slot):
    """Pelny offset w tabeli pHt (htype juz wliczony) - do pokazania skali smiecia."""
    return (HTYPE * 131 + slot) * 12 + BASE_ED


def within_record(slot):
    """Offset wewnatrz rekordu house_type (stride 0x624), ktory czyta FUN_00431CED."""
    return slot * 12 + BASE_ED


def main():
    rm = build_revmap()

    print('revmap[64..71] =', ' '.join('%02X' % b for b in rm[64:72]))
    print()

    # --- stan PRZED poprawka (S1): dword z +0x3BC i +0x3C0 ---
    old16 = dword_at(rm, 0x3BC - BASE_REVMAP)   # stary revmap[16]
    old17 = dword_at(rm, 0x3C0 - BASE_REVMAP)   # stary revmap[17]
    print('PRZED (S1): dword +0x3BC = 0x%08X  -> adres 0x%X' % (old16, ed_addr(old16)))
    print('PRZED (S1): dword +0x3C0 = 0x%08X  -> adres 0x%X' % (old17, ed_addr(old17)))
    assert old16 == 0xFF31FFFF, 'oczekiwano smiecia 0xFF31FFFF, jest 0x%08X' % old16
    assert old16 > SLOT_LIMIT and old17 > SLOT_LIMIT

    # --- stan PO poprawce (S1b): movsx bajtu z +0x38C / +0x38D ---
    new16 = sbyte_at(rm, 0x38C - BASE_REVMAP)   # revmap[16]
    new17 = sbyte_at(rm, 0x38D - BASE_REVMAP)   # revmap[17]
    print()
    print('PO (S1b): movsx +0x38C = %d (revmap[16])' % new16)
    print('PO (S1b): movsx +0x38D = %d (revmap[17])' % new17)
    assert new16 == -1 and new17 == -1, 'brak wpisu -> -1 (tak jak vanilla)'

    # -1 => 0x431F37 zwraca -1 => wolajacy (cmp eax,-1) NIE wola 0x431CED
    for name, slot in (('+0x38C', new16), ('+0x38D', new17)):
        assert slot == -1 or 0 <= slot < SLOT_LIMIT, '%s: slot %d poza zakresem' % (name, slot)
        if slot != -1:
            assert within_record(slot) + 4 <= STRIDE_HT, '%s: adres poza rekordem' % name

    # --- wlasciwosc ogolna: dowolny slot 0..65 mapuje sie w rekord ---
    for slot in range(SLOT_LIMIT):
        rm[16] = slot
        v = sbyte_at(rm, 0x38C - BASE_REVMAP)
        assert v == slot, (slot, v)
        assert within_record(v) + 4 <= STRIDE_HT, (slot, within_record(v))
    print()
    print('sloty 0..65: movsx zwraca te sama wartosc, offset w rekordzie <= 0x%X  OK'
          % (within_record(SLOT_LIMIT - 1) + 4))

    print()
    print('WYNIK: OK - po S1b slot jest zawsze -1 albo 0..65;'
          ' dword 0xFF31FFFF nie moze juz powstac')
    return 0


if __name__ == '__main__':
    sys.exit(main())
