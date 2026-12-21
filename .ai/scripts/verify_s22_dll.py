"""Weryfikacja artefaktow S2-2: obecnosc opisow patchy i hooka w DLL."""
from pathlib import Path
import hashlib
import sys

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[2]


def main():
    ok = True
    e = (ROOT / "EtapC.dll").read_bytes()
    h = (ROOT / "cnmod_hook.dll").read_bytes()
    print("EtapC.dll: %d B SHA256 %s" % (len(e), hashlib.sha256(e).hexdigest().upper()))
    print("cnmod_hook.dll: %d B SHA256 %s" % (len(h), hashlib.sha256(h).hexdigest().upper()))

    n_uniq = e.count(b"S2-2:")
    print("EtapC.dll: unikalnych opisow 'S2-2:' = %d (oczekiwane 7: imul/add/push/pula/T1/T2/T3)" % n_uniq)
    if n_uniq != 7:
        ok = False
    descs = [
        b"S2-2: imul stride instancji 0x54C->0x6D0",
        b"S2-2: add stride instancji 0x54C->0x6D0",
        b"S2-2: push 0x54C->0x6D0 (stride/memset rekordu)",
        b"S2-2: pula pojazdow 200 x 0x54C (42360) -> 0x6D0 (55280)",
        b"S2-2: tablica T1 pojazdu +0x338->+0x54C",
        b"S2-2: tablica T2 pojazdu +0x37A->+0x5CB",
        b"S2-2: tablica T3 pojazdu +0x3BC->+0x64A",
    ]
    for s in descs:
        n = e.count(s)
        print("EtapC.dll: %r = %d" % (s.decode(), n))
        if n == 0:
            ok = False
    for s in (b"S2a:", b"S2-1:"):
        print("EtapC.dll: %r = %d" % (s.decode(), e.count(s)))

    checks = [
        (b"vehicle_pool_load(40B7B1)", "instalacja hooka"),
        (b"pula pojazdow: MIGRACJA", "log migracji"),
        (b"pula pojazdow: stride 0x6D0", "log zapisu aktualnego"),
        (b"BLAD pula pojazdow", "log bledu"),
    ]
    for s, label in checks:
        n = h.count(s)
        print("cnmod_hook.dll: %s (%r) = %d" % (label, s.decode(), n))
        if n == 0:
            ok = False

    print("WYNIK: %s" % ("OK" if ok else "BLAD"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
