"""Skan zapisow: chunki 'hoix' i ich naglowki; szuka puli instancji pojazdow
(stride 0x54C / 0x6D0) oraz puli stosow (0x184/0x188/0x278)."""
import struct
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

TARGET_STRIDES = {0x54C, 0x6D0, 0x184, 0x188, 0x278}


def main():
    base = Path("Saves/singleplayer/savegames")
    files = [Path(x) for x in sys.argv[1:]] or sorted(base.glob("*.sav"))
    for f in files:
        data = f.read_bytes()
        print("=== %s (%d B) ===" % (f.name, len(data)))
        pos = 0
        found = 0
        while True:
            i = data.find(b"hoix", pos)
            if i < 0:
                break
            pos = i + 1
            if i + 0x24 > len(data):
                continue
            typ = data[i + 4:i + 8]
            # payload naglowek wg zapisu: +0x20 count/stride (test_save_migration)
            p = i + 0x20
            d0, d1 = struct.unpack_from("<II", data, p)
            if d1 in TARGET_STRIDES and d0 <= 1000:
                found += 1
                dwords = struct.unpack_from("<6I", data, p)
                print("  @0x%08X hoix typ=%r count=%u stride=0x%X hdr=%s" % (
                    i, typ, d0, d1, [hex(x) for x in dwords]))
            # Oraz wariant wprost: naglowek 0x18 B od razu po typie
            q = i + 8
            e0, e1 = struct.unpack_from("<II", data, q)
            if e1 in TARGET_STRIDES and e0 <= 1000 and found < 15:
                print("  @0x%08X hoix(+8) typ=%r count=%u stride=0x%X" % (i, typ, e0, e1))
            if found > 25:
                break
        if not found:
            print("  brak znanych puli (stride w %s)" %
                  [hex(x) for x in sorted(TARGET_STRIDES)])


if __name__ == "__main__":
    main()
