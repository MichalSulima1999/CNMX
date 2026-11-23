import difflib

def compare_files(f1, f2):
    print(f"=== COMPARING {f1} vs {f2} ===")
    with open(f1, 'r', encoding='cp1250', errors='replace') as a, open(f2, 'r', encoding='cp1250', errors='replace') as b:
        diff = list(difflib.unified_diff(a.readlines(), b.readlines(), fromfile=f1, tofile=f2))
        for line in diff[:50]:
            print(line, end='')
        if len(diff) > 50:
            print(f"... and {len(diff)-50} more lines")

compare_files('Data/logic/goodtypes.ini.bak_coal_20261023_155750', 'Data/logic/goodtypes.ini')
compare_files('Data/engine2d/inis/goods/goodgraphics.cif.bak_coal_20261023_155750', 'Data/engine2d/inis/goods/goodgraphics.cif')
