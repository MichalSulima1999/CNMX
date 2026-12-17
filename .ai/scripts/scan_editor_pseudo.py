"""scan_editor_pseudo.py — audyt osi "dobra" w pseudokodzie edytora (REA/Ghidra).

Skanuje katalog z decompile_all (pliki 0xADDR.c) i raportuje funkcje, które
uzywaja identyfikatorow zwiazanych z dobrymi ORAZ zawieraja granice
0x37/0x38/0x3f/0x41/0x42/0x43/0x7e/0x7f.

Uzycie:
    python .ai\\scripts\\scan_editor_pseudo.py <katalog_z_pseudokodem> [limit]

Katalog z pseudokodem powstaje przez REA `decompile_all` (layout "address"),
np. C:\\Users\\<user>\\AppData\\Local\\Temp\\opencode\\editor_pseudo_all\\functions

Nic nie modyfikuje.
"""
import os
import re
import sys

GOOD_ID = re.compile(
    r'(s_addgoods|s_logicgood|s_logicgoodtype|s_logicstock|s_stockslots|'
    r's_setproducedgood|s_tradeagreement|s_goodgraphics|s_goodtype|'
    r's_productionInputGoods|s_allowgood|s_forbidgood|s_jobDefaultGood|'
    r's_jobEnablesGood|s_toBuildHouseNeedGood|s_toBuildVehicleNeedGood|'
    r's_toProduceGoodNeedHouse|s_logicconstructiongoods|s_goalwonwhengoods|'
    r's_PutGoodIntoStock|s_PileUp|s_moveintovehicle|s_SetVehicle|s_SetHouse|'
    r's_AddGoodsTo|s_good_oxcart|s_good_handcart)')

BOUND = re.compile(r'(0x37|0x38|0x3f|0x41|0x42|0x43|0x7e|0x7f)\b')

LIMIT = 200


def iter_files(root):
    for name in sorted(os.listdir(root)):
        if name.endswith('.c'):
            yield name, os.path.join(root, name)


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    root = sys.argv[1]
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else LIMIT
    if not os.path.isdir(root):
        print('brak katalogu: %s' % root)
        return 2

    files = list(iter_files(root))
    print('plikow pseudokodu: %d' % len(files))

    hits = []
    for name, path in files:
        try:
            with open(path, 'r', encoding='utf-8', errors='replace') as fh:
                text = fh.read()
        except OSError:
            continue
        ids = sorted(set(GOOD_ID.findall(text)))
        if not ids:
            continue
        # pomijaj naglowek (komentarze //) - zawiera metadane z falszywymi granicami
        code = [ln for ln in text.splitlines()
                if not ln.lstrip().startswith('//')]
        bounds = [(i, ln.strip()) for i, ln in enumerate(code) if BOUND.search(ln)]
        if not bounds:
            continue
        hits.append((name, ids, bounds, len(code)))

    print('funkcji z identyfikatorem dobra + granica: %d' % len(hits))
    print()
    for name, ids, bounds, nlines in hits[:limit]:
        print('=== %s  (%d linii)  id=%s' % (name, nlines, ','.join(ids)))
        for i, line in bounds[:24]:
            print('    %5d: %s' % (i + 1, line))
        if len(bounds) > 24:
            print('    ... (%d wiecej granic)' % (len(bounds) - 24))
        print()
    return 0


if __name__ == '__main__':
    sys.exit(main())
