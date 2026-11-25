"""Audyt formatu zapisu: chunk `uhdx` (tablica rekordow `unit`, stride 0xC58).

Weryfikuje:
  1) deskryptor tablicy (`hoixahax`): count / stride / liczba wpisow,
  2) spojnosc matematyczna payloadu (24 + N*(4+stride)),
  3) mape zajetosci rekordu (bloki zawsze-zero) na wszystkich zapisanych rekordach.

Uzycie: python .ai\\scripts\\sav_audit_unit.py [sciezka.sav]
"""
import struct
import sys

sys.stdout.reconfigure(encoding='utf-8')

SAV = r'G:\Games\CnMod 1.2\Saves\singleplayer\savegames\user_003.sav'
if len(sys.argv) > 1:
    SAV = sys.argv[1]

UNIT_STRIDE = 0xC58


def find_array(d, stride_want):
    """Zwraca (offset_chunku, count, stride, written, min, max) dla pierwszego
    chunka `hoixahax` o zadanym stride."""
    pos = 0
    while True:
        a = d.find(b'hoixahax', pos)
        if a < 0:
            return None
        cnt, stride, nxt, wr, mn, mx = struct.unpack_from('<6I', d, a + 32)
        if stride == stride_want:
            return a, cnt, stride, wr, mn, mx
        pos = a + 1


def main():
    d = open(SAV, 'rb').read()
    print('plik: %s (%d B)' % (SAV, len(d)))

    u = find_array(d, UNIT_STRIDE)
    if not u:
        print('BLAD: brak chunka ahax o stride 0x%X' % UNIT_STRIDE)
        return 1
    a, cnt, stride, wr, mn, mx = u
    print()
    print('=== chunk tablicy unit (hoixahax) @ 0x%X ===' % a)
    print('  count (pojemnosc puli) = %d' % cnt)
    print('  stride                 = 0x%X (%d)' % (stride, stride))
    print('  zapisanych wpisow      = %d' % wr)
    print('  min index / max index  = %d / %d' % (mn, mx))

    # naglowek chunku nadrzednego
    uh = d.rfind(b'hoixuhdx', 0, a)
    if uh >= 0:
        ln = struct.unpack_from('<I', d, uh + 12)[0]
        print('  rodzic: uhdx @ 0x%X, dlugosc = %d B' % (uh, ln))
        print('  prefiks przed hoixahax = %d B' % (a - (uh + 32)))

    # spojnosc
    pred = 24 + wr * (4 + stride)
    nxt_off = a + 32 + pred
    print()
    print('=== kontrola spojnosci ===')
    print('  przewidywany koniec payloadu = 32 + %d = 0x%X' % (pred, nxt_off))
    tag_next = d[nxt_off:nxt_off + 8]
    print('  8 B po koncu                 = %r %s' % (
        tag_next, '(naglowek kolejnego chunka)' if tag_next[:4] == b'hoix' else ''))
    if uh >= 0:
        end_parent = uh + 32 + ln
        print('  koniec rodzica uhdx          = 0x%X -> %s' % (
            end_parent, 'ZGODNE' if end_parent == nxt_off else 'ROZJAZD'))

    # rekordy
    q = a + 56
    recs = []
    for _ in range(wr):
        idx = struct.unpack_from('<I', d, q)[0]
        recs.append((idx, d[q + 4:q + 4 + stride]))
        q += 4 + stride

    nw = stride // 4
    nz = [0] * nw
    for _, r in recs:
        for w in range(nw):
            if struct.unpack_from('<I', r, w * 4)[0]:
                nz[w] += 1

    blocks = []
    cur = None
    for w in range(nw):
        empty = (nz[w] == 0)
        if cur and cur[2] == empty:
            cur[1] = w
        else:
            if cur:
                blocks.append(cur)
            cur = [w, w, empty]
    blocks.append(cur)

    print()
    print('=== bloki "zawsze zero" >= 32 B (kandydaci na wolne miejsce) ===')
    for lo, hi, empty in blocks:
        if empty and (hi - lo + 1) * 4 >= 32:
            print('  +0x%03X..+0x%03X  (%d B)' % (lo * 4, hi * 4 + 3, (hi - lo + 1) * 4))

    print()
    print('=== obszary per-dobro (kontrola) ===')
    for name, b, n in (('can_produce[] (bajty)', 0x195, 127),
                       ('stan[] (dwordy)', 0x21C, 67 * 4)):
        used = sum(1 for w in range(b // 4, min(nw, (b + n + 3) // 4)) if nz[w])
        print('  %-24s +0x%03X..+0x%03X  dwordow z danymi: %d'
              % (name, b, b + n - 1, used))
    return 0


if __name__ == '__main__':
    sys.exit(main())
