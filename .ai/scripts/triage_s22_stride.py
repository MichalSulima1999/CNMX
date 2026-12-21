"""S2-2 triage: funkcje z 0x54C -> czy wygladaja na pojazdy (instancja/typ)."""
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')

PSEUDO = Path(r'C:\Users\Michael1099\AppData\Local\Temp\opencode\game_pseudo_all\functions')
FN = Path(r'G:\Games\CnMod 1.2\.ai\tmp\s2\scan_s22_stride_fn.txt')

# Mapuje funkcje z sekcji 0x54C
sites = defaultdict(list)
sec = None
for ln in FN.read_text(encoding='utf-8').splitlines():
    if ln.startswith('==='):
        sec = ln
        continue
    if sec and '0x54C' in sec:
        m = re.match(r'(0x[0-9A-F]{8})\s+(\S+)\s+(.*?)\s+(\S+)$', ln.strip())
        if m:
            sites[m.group(4)].append((m.group(1), m.group(2), m.group(3)))

sig = ('510be0', '510be4', '0x1e8', '0x338', '0x37a', '0x3bc', '0x1e0', '0x1e4')
sus = []
ok = 0
for fn, ss in sorted(sites.items(), key=lambda kv: -len(kv[1])):
    f = PSEUDO / (fn + '.c')
    text = f.read_text(encoding='utf-8', errors='replace') if f.exists() else ''
    marks = [s for s in sig if s in text]
    if marks:
        ok += 1
    else:
        sus.append((fn, len(ss), ss[:3], text[:200]))

print('funkcji z 0x54C:', len(sites), 'z sygnatura pojazdu:', ok, 'bez sygnatury:', len(sus))
for fn, n, ss, head in sus:
    print('---', fn, 'x%d' % n, ss)
    # pierwsze linie ciala
    body = PSEUDO / (fn + '.c')
    if body.exists():
        t = body.read_text(encoding='utf-8', errors='replace').splitlines()
        print('\n'.join(t[11:22]))
    else:
        print('   (brak pliku pseudo)')
