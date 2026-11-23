# -*- coding: utf-8 -*-
"""Podsumowanie logu diagnostycznego stosow na mapie (logs/cnmod_diag.log).

Czyta linie "[drop] ..." zapisane przez hook_drop_around (0x461AC5) i
hook_drop_one (0x4618BE) z cnmod_hook.dll i grupuje je po (good, lt, caller).

Uzycie:
    python .ai\\scripts\\drop_log_summary.py [sciezka_do_logu]
"""
import collections
import re
import sys

PATH = sys.argv[1] if len(sys.argv) > 1 else r"logs\cnmod_diag.log"

RX = re.compile(
    r"\[drop\]\s+(around|one)\s+good=(-?\d+)\s+lt=(-?\d+)\s+ltEntry=(-?\d+)\s+"
    r"arg2=(-?\d+)\s+levels=(-?\d+)\s+flag=(-?\d+)\s+"
    r"pos=\((-?\d+),(-?\d+)\)\s+caller=0x([0-9A-Fa-f]+)\s+(.*)$"
)


def main():
    groups = collections.defaultdict(list)
    total = 0
    others = 0
    try:
        fh = open(PATH, "r", encoding="utf-8", errors="replace")
    except OSError as e:
        print(f"Nie moge otworzyc {PATH}: {e}")
        return 1
    with fh:
        for line in fh:
            m = RX.search(line)
            if not m:
                if "[drop]" in line:
                    others += 1
                continue
            total += 1
            (fn, good, lt, ent, arg2, levels, flag,
             x, y, caller, name) = m.groups()
            key = (int(good), int(lt), int(ent), int(caller, 16), name.strip())
            groups[key].append((fn, int(arg2), int(levels), int(flag), int(x), int(y)))

    print(f"plik: {PATH}")
    print(f"wpisow [drop]: {total} (nieparsowalnych: {others})")
    if not groups:
        print("Brak wpisow - hook nie zadzialal albo gra nie byla uruchomiona.")
        return 0

    print(f"\n{'good':>5} {'lt':>4} {'ltEnt':>6} {'caller':>10}  {'funkcja':<8} "
          f"{'arg2':>5} {'lvl':>4} {'flag':>4} {'n':>5}  etykieta")
    for (good, lt, ent, caller, name), rows in sorted(groups.items(),
                                                      key=lambda kv: (-len(kv[1]), kv[0])):
        fns = collections.Counter(r[0] for r in rows)
        arg2s = sorted({r[1] for r in rows})
        lvls = sorted({r[2] for r in rows})
        flags = sorted({r[3] for r in rows})
        fn_txt = "/".join(f"{k}:{v}" for k, v in fns.items())
        print(f"{good:>5} {lt:>4} {ent:>6} 0x{caller:08X}  {fn_txt:<8} "
              f"{str(arg2s)[:12]:>5} {str(lvls)[:10]:>4} {str(flags)[:8]:>4} "
              f"{len(rows):>5}  {name}")

    # rozklad pozycji dla dobra 66 (wegiel) - czy to skupiska przy budynkach?
    coal = [(k, v) for k, v in groups.items() if k[0] == 66]
    if coal:
        print("\n--- dobro 66 (wegiel): pozycje ---")
        coords = []
        for (good, lt, ent, caller, name), rows in coal:
            for fn, arg2, levels, flag, x, y in rows:
                coords.append((x, y, caller, name))
        cnt = collections.Counter((c[0], c[1]) for c in coords)
        print(f"unikalnych pozycji: {len(cnt)} na {len(coords)} zdarzen")
        for (x, y), n in cnt.most_common(25):
            print(f"   ({x:>5},{y:>5}) x{n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
