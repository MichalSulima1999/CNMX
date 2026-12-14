"""Test migracji puli stosow ze starego formatu zapisu (0x184/0x188) na 0x278.

Symuluje dokladnie to, co robi:
  1. loader gry  (FUN_00430d1b): rekordy z pliku pod offsetem i*stride_z_pliku
  2. hook migracji (cnmod_hook): rekord i z i*old -> i*0x278, ogon zerowany
  3. odczyt gry po S4a: rekord i pod i*0x278

Sprawdza, ze po migracji kazdy rekord jest bajt w bajt tym samym rekordem
co w pliku (prefiks) i ze ogon (nowe sloty spisu) jest zerowy.

Uzycie:  python .ai\\scripts\\test_save_migration.py [plik.sav ...]
"""
import struct
import sys
from pathlib import Path

NEW = 0x278
OLD_STEPS = (0x184, 0x188)
MAX_RECS = 400

# Pola rekordu stosu (FUN_0044732F: flaga +0x0C, lista dzieci +0x3C, liczba +0x78)
OFF_FLAG = 0x0C
OFF_KIDS = 0x3C
OFF_KIDCNT = 0x78
OFF_CENSUS = 0x7C


def find_blocks(data):
    out = []
    pos = 0
    while True:
        i = data.find(b"hoix", pos)
        if i < 0:
            break
        out.append((i, data[i + 4:i + 8]))
        pos = i + 1
    return out


def parse_stack_pool(path):
    """Zwraca (count, stride, [(idx, rec_bytes)]) z bloku agdx/ahax."""
    data = Path(path).read_bytes()
    agdx = [p for p, t in find_blocks(data) if t == b"agdx"]
    if not agdx:
        return None
    a = agdx[-1]
    p = a + 0x20
    count = struct.unpack("<I", data[p:p + 4])[0]
    p += 4
    ah = data.find(b"hoix", p, p + 0x40)
    if ah < 0:
        return None
    q = ah + 0x20
    mcount, mstride, _m0c, m10, _m14, _m18 = struct.unpack("<6I", data[q:q + 0x18])
    q += 0x18
    recs = []
    for _ in range(m10):
        idx = struct.unpack("<I", data[q:q + 4])[0]
        q += 4
        recs.append((idx, data[q:q + mstride]))
        q += mstride
    return count, mstride, recs


def kid_fields(rec):
    kidcnt = struct.unpack("<i", rec[OFF_KIDCNT:OFF_KIDCNT + 4])[0]
    kid0 = struct.unpack("<i", rec[OFF_KIDS:OFF_KIDS + 4])[0]
    flag = struct.unpack("<i", rec[OFF_FLAG:OFF_FLAG + 4])[0]
    return flag, kidcnt, kid0


def simulate(path):
    parsed = parse_stack_pool(path)
    if not parsed:
        print("  POMINIETO (brak bloku agdx/ahax)")
        return True
    count, stride, recs = parsed
    ok = True
    print("  plik: count=%d stride=0x%X rekordow=%d" % (count, stride, len(recs)))
    if stride not in OLD_STEPS:
        print("  POMINIETO (stride nie jest stary)")
        return True

    # --- 1. loader gry: rekordy pod i*stride (reszta puli zerowa) ---
    pool = bytearray(MAX_RECS * NEW)
    for i, rec in recs:
        off = i * stride
        pool[off:off + len(rec)] = rec

    # --- stan PRZED migracja: rekord czytany pod 0x278 (to, co robi gra) ---
    bad_before = []
    for i in range(count):
        rec = pool[i * NEW:i * NEW + NEW]
        flag, kidcnt, kid0 = kid_fields(rec)
        if kidcnt > 0 and not (0 <= kid0 < MAX_RECS):
            bad_before.append((i, flag, kidcnt, kid0))
    print("  PRZED migracja: rekordy z niedopuszczalnym indeksem dziecka: %d" % len(bad_before))
    for i, flag, kidcnt, kid0 in bad_before[:4]:
        print("     rekord %3d: flag=%d kidcnt=%d kid0=%d" % (i, flag, kidcnt, kid0))

    # --- 2. hook migracji (identyczna kolejność i operacje jak w C++) ---
    for i in range(count - 1, -1, -1):
        dst = i * NEW
        src = i * stride
        chunk = bytes(pool[src:src + stride])
        pool[dst:dst + stride] = chunk
        pool[dst + stride:dst + NEW] = b"\x00" * (NEW - stride)

    # --- 3. weryfikacja: rekord w nowym ukladzie == rekord z pliku ---
    for idx, rec in recs:
        newrec = bytes(pool[idx * NEW:idx * NEW + NEW])
        if newrec[:stride] != rec:
            print("  BLAD: rekord %d - prefiks nie zgadza sie z plikiem" % idx)
            ok = False
        if newrec[stride:] != b"\x00" * (NEW - stride):
            print("  BLAD: rekord %d - ogon nie jest zerowy" % idx)
            ok = False
    # rekordy nieobecne w pliku musza byc puste
    present = {i for i, _ in recs}
    for i in range(count):
        if i in present:
            continue
        rec = pool[i * NEW:i * NEW + NEW]
        if any(rec):
            print("  BLAD: rekord %d nieobecny w pliku, ale niepusty" % i)
            ok = False

    # --- 4. po migracji nie ma smieciowych indeksow dzieci ---
    bad_after = []
    for i in range(count):
        rec = pool[i * NEW:i * NEW + NEW]
        flag, kidcnt, kid0 = kid_fields(rec)
        if kidcnt > 0 and not (0 <= kid0 < MAX_RECS):
            bad_after.append((i, flag, kidcnt, kid0))
    print("  PO migracji: rekordy z niedopuszczalnym indeksem dziecka: %d" % len(bad_after))
    for i, flag, kidcnt, kid0 in bad_after[:4]:
        print("     rekord %3d: flag=%d kidcnt=%d kid0=%d" % (i, flag, kidcnt, kid0))
    if bad_after:
        ok = False

    # --- 5. spis dóbr (census) zachowany dla rekordów z pliku ---
    for idx, rec in recs:
        cen_old = rec[OFF_CENSUS:stride]
        cen_new = bytes(pool[idx * NEW + OFF_CENSUS:idx * NEW + stride])
        if cen_old != cen_new:
            print("  BLAD: rekord %d - spis dobr zmieniony" % idx)
            ok = False

    print("  WYNIK: %s" % ("OK" if ok else "BLAD"))
    return ok


def main():
    files = sys.argv[1:]
    if not files:
        base = Path("Saves/singleplayer/savegames")
        files = [str(p) for p in sorted(base.glob("*.sav"))]
    all_ok = True
    for f in files:
        print("=== %s ===" % Path(f).name)
        all_ok &= simulate(f)
    print()
    print("TEST MIGRACJI ZAPISOW: %s" % ("OK" if all_ok else "BLAD"))
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
