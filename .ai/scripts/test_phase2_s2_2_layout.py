"""Test ukladu S2-2: rekord instancji pojazdu 0x54C -> 0x6D0 + migracja.

Symuluje dokladnie to, co robi:
  1. loader gry (FUN_0040B7B1 + FUN_00430d1b): naglowek "ahax" [count, stride,
     ...] z zapisu, alokacja count*0x6D0 (po patchu 0x40B7F2), rekordy z pliku
     pod i*stride_z_pliku (m10 z nich), reszta zerowa,
  2. hook migracji (cnmod_hook, hook_vehicle_pool_load): rekordy od konca
     i*0x54C -> i*0x6D0, 3 tablice 66 B -> nowe offsety +0x54C/+0x5CB/+0x64A
     (reszta 127 B = 0), stare +0x338..+0x3FF = 0, this+0x08 = 0x6D0,
  3. odczyt gry po S2-2: prefiks 0x000..0x337 i manifest +0x400..+0x4FC bez
     zmian, tablice w nowym ogonie, stare miejsce tablic wyzerowane.

Uzycie:  python .ai\\scripts\\test_phase2_s2_2_layout.py [plik.sav ...]
"""
import struct
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

OLD = 0x54C
NEW = 0x6D0
MAX_RECS = 200
TBL_OLD = 66
TBL_NEW = 127
T1_OLD, T2_OLD, T3_OLD = 0x338, 0x37A, 0x3BC
T1_NEW, T2_NEW, T3_NEW = 0x54C, 0x5CB, 0x64A
MANIFEST_OFF = 0x400
MANIFEST_END = 0x4FC


def parse_vehicle_pool(path):
    """Zwraca (count, stride, m10, [(idx, rec_bytes)]) z bloku 'ahax' pojazdow."""
    data = Path(path).read_bytes()
    pos = 0
    while True:
        i = data.find(b"hoix", pos)
        if i < 0:
            return None
        pos = i + 1
        if i + 0x24 > len(data) or data[i + 4:i + 8] != b"ahax":
            continue
        p = i + 0x20
        count, stride, _m0c, m10, _m14, _m18 = struct.unpack_from("<6I", data, p)
        if count != MAX_RECS or stride not in (OLD, NEW):
            continue
        p += 0x18
        recs = []
        for _ in range(m10):
            idx = struct.unpack_from("<I", data, p)[0]
            p += 4
            recs.append((idx, data[p:p + stride]))
            p += stride
        return count, stride, m10, recs


def migrate(pool, count, old_stride):
    """Kopia hooka hook_vehicle_pool_load (kolejnosc operacji 1:1)."""
    for i in range(count - 1, -1, -1):
        dst = i * NEW
        src = i * old_stride
        chunk = bytes(pool[src:src + old_stride])
        pool[dst:dst + old_stride] = chunk
        for new_off, old_off in ((T1_NEW, T1_OLD), (T2_NEW, T2_OLD), (T3_NEW, T3_OLD)):
            tbl = bytes(pool[dst + old_off:dst + old_off + TBL_OLD])
            pool[dst + new_off:dst + new_off + TBL_OLD] = tbl
            pool[dst + new_off + TBL_OLD:dst + new_off + TBL_NEW] = b"\x00" * (TBL_NEW - TBL_OLD)
        pool[dst + T3_NEW + TBL_NEW:dst + NEW] = b"\x00" * (NEW - (T3_NEW + TBL_NEW))
        pool[dst + T1_OLD:dst + MANIFEST_OFF] = b"\x00" * (MANIFEST_OFF - T1_OLD)


def check_layout_math():
    ok = True
    if T1_NEW + TBL_NEW != T2_NEW or T2_NEW + TBL_NEW != T3_NEW:
        print("  BLAD: offsety tablic nie sa pakowane")
        ok = False
    if T3_NEW + TBL_NEW > NEW:
        print("  BLAD: tablice nie mieszcza sie w stride")
        ok = False
    if T1_OLD + TBL_OLD != T2_OLD or T2_OLD + TBL_OLD != T3_OLD:
        print("  BLAD: stare offsety tablic 66 B")
        ok = False
    if T3_OLD + TBL_OLD > MANIFEST_OFF:
        print("  BLAD: stare tablice nachodza na manifest")
        ok = False
    if MANIFEST_END - MANIFEST_OFF != 21 * 0xC:
        print("  BLAD: rozmiar manifestu 21*12")
        ok = False
    if 0x54C + 3 * TBL_NEW == 0x6C9 and NEW - 0x6C9 == 7:
        pass
    else:
        print("  BLAD: geometria ogona (0x54C + 381 = 0x6C9, pad 7 B)")
        ok = False
    print("  geometria: T1=+0x%X T2=+0x%X T3=+0x%X, manifest +0x%X..+0x%X, pad %d B" % (
        T1_NEW, T2_NEW, T3_NEW, MANIFEST_OFF, MANIFEST_END, NEW - (T3_NEW + TBL_NEW)))
    return ok


def simulate(f):
    parsed = parse_vehicle_pool(f)
    if not parsed:
        print("  POMINIETO (brak bloku ahax puli pojazdow)")
        return True
    count, stride, m10, recs = parsed
    ok = True
    print("  plik: count=%d stride=0x%X m10=%d" % (count, stride, m10))
    if stride == NEW:
        print("  POMINIETO (zapis juz po S2-2)")
        return True

    # 1. loader gry: cala pula count*NEW zero, rekordy pod i*old_stride
    pool = bytearray(count * NEW)
    for idx, rec in recs:
        if idx >= count:
            print("  BLAD: indeks rekordu %d >= count %d" % (idx, count))
            return False
        off = idx * stride
        pool[off:off + len(rec)] = rec

    # 2. migracja
    migrate(pool, count, stride)

    # 3. weryfikacja kazdego rekordu (z pliku i pustego)
    present = {i for i, _ in recs}
    for i in range(count):
        rec_new = bytes(pool[i * NEW:(i + 1) * NEW])
        if i not in present:
            if any(rec_new):
                print("  BLAD: rekord %d nieobecny w pliku, ale niezerowy" % i)
                ok = False
            continue
        rec_old = dict(recs)[i]
        if rec_new[:T1_OLD] != rec_old[:T1_OLD]:
            print("  BLAD: rekord %d - prefiks 0x000..0x337 zmieniony" % i)
            ok = False
        if rec_new[MANIFEST_OFF:MANIFEST_END] != rec_old[MANIFEST_OFF:MANIFEST_END]:
            print("  BLAD: rekord %d - manifest +0x400..+0x4FC zmieniony" % i)
            ok = False
        if rec_new[MANIFEST_END:OLD] != rec_old[MANIFEST_END:OLD]:
            print("  BLAD: rekord %d - ogon 0x4FC..0x54C zmieniony" % i)
            ok = False
        for new_off, old_off, tag in ((T1_NEW, T1_OLD, "T1"),
                                      (T2_NEW, T2_OLD, "T2"),
                                      (T3_NEW, T3_OLD, "T3")):
            want = rec_old[old_off:old_off + TBL_OLD] + b"\x00" * (TBL_NEW - TBL_OLD)
            if rec_new[new_off:new_off + TBL_NEW] != want:
                print("  BLAD: rekord %d - tablica %s nie zgadza sie" % (i, tag))
                ok = False
        if any(rec_new[T1_OLD:MANIFEST_OFF]):
            print("  BLAD: rekord %d - stare miejsce tablic +0x338..+0x3FF niezerowe" % i)
            ok = False
        if any(rec_new[T3_NEW + TBL_NEW:NEW]):
            print("  BLAD: rekord %d - wyrownanie ogona 0x6C9..0x6D0 niezerowe" % i)
            ok = False

    # 4. sanity: nietypowe dane w tablicach (pelny zakres 66 B) przechodza
    for i, rec_old in dict(recs).items():
        for base_old, base_new in ((T1_OLD, T1_NEW), (T2_OLD, T2_NEW), (T3_OLD, T3_NEW)):
            # sprawdz ze tablica nie jest ucieta (66 B; ladunek w ostatnich bajtach)
            if rec_old[base_old + TBL_OLD - 1] != pool[i * NEW + base_new + TBL_OLD - 1]:
                print("  BLAD: rekord %d - ostatni bajt tablicy" % i)
                ok = False

    print("  WYNIK: %s" % ("OK" if ok else "BLAD"))
    return ok


def main():
    ok = True
    print("=== geometria ===")
    ok &= check_layout_math()

    print("=== generator S2-2 ===")
    try:
        import gen_phase2_s2_2 as G
        if G.POOL_NEW != NEW * 200 or G.POOL_NEW != 0x55280 or G.POOL_OLD != OLD * 200:
            print("  BLAD: pula %X -> %X (oczekiwane %X -> %X)" % (
                G.POOL_OLD, G.POOL_NEW, OLD * 200, NEW * 200))
            ok = False
        else:
            print("  OK: pula 200 x 0x%X (0x%X) -> 200 x 0x%X (0x%X)" % (
                OLD, G.POOL_OLD, NEW, G.POOL_NEW))
        ents = G.build_entries()
        if len(ents) != 267:
            print("  BLAD: wpisow %d != 267" % len(ents))
            ok = False
        else:
            print("  OK: 267 wpisow (255 stride + 1 pula + 11 tablic)")
    except Exception as e:
        print("  BLAD generatora: %r" % (e,))
        ok = False

    base = Path("Saves/singleplayer/savegames")
    files = [Path(x) for x in sys.argv[1:]] or sorted(base.glob("*.sav"))
    for f in files:
        print("=== %s ===" % f.name)
        ok &= simulate(f)
    print()
    print("TEST S2-2: %s" % ("OK" if ok else "BLAD"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
