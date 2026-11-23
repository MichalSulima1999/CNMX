"""Weryfikacja patcha 0x0005FD14 (petla dobr 1..55 -> 1..66 w planiscie 0x45FC5A).

Uruchom po sesji testowej w grze:
    python .ai\\tmp\\check_hq55.py [sciezka_do_logu]

Log jest dopisywany miedzy sesjami, dlatego analizowana jest TYLKO ostatnia sesja
(od ostatniego markera "===== cnmod_hook.dll"). Opcja --all = caly plik.

Kryteria (handoff 2026-11-23, sekcja 6):
  1. [gate 4316F3 REVMap] ... htype=1 good=66 flag=0 -> 1 caller=...
  2. [fc5a] ... job=24 htype=1 bld2c=3 -> 1 good=66
  3. [act5] WYJSCIE job=24 ... ad0=66
  4. [stockWrite] ... htype=57 good=66 amount=-1  +  [frames] ... job=24 ... ad4=66
  5. [stockWrite] ... htype=1 good=66 amount=+1

Kontrola regresji: nadal [fc5a] htype=1 -> 1 good=1/5/19.
"""
import datetime
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')

all_sessions = '--all' in sys.argv
args = [a for a in sys.argv[1:] if not a.startswith('--')]
LOG = args[0] if args else r'G:\Games\CnMod 1.2\logs\cnmod_hook.log'

if not os.path.exists(LOG):
    print(f'BRAK LOGU: {LOG}')
    raise SystemExit(1)

print(f'log: {LOG}')
print(f'     {os.path.getsize(LOG)} B, '
      f'{datetime.datetime.fromtimestamp(os.path.getmtime(LOG)):%Y-%m-%d %H:%M:%S}')

PATS = {
    'gate66':   re.compile(r'\[gate 4316F3 REVMap\].*htype=1 good=66 flag=0 -> (\d) caller=(\S+)'),
    'fc5a66':   re.compile(r'\[fc5a\] unit=(\S+) job=24 b34=(\d+) htype=1 .*-> (\d+) good=66'),
    'act5_66':  re.compile(r'\[act5\] WYJSCIE unit=(\S+) job=24 .*?ad0=66'),
    'stw57':    re.compile(r'\[stockWrite\] bldg=\S+ htype=57 good=66 amount=-1'),
    'frames66': re.compile(r'\[frames\] unit=\S+ job=24 .*ad4=66'),
    'stw1':     re.compile(r'\[stockWrite\] bldg=\S+ htype=1 good=66 amount=\+?1\b'),
    'fc5a_reg': re.compile(r'\[fc5a\] unit=\S+ job=24 b34=\d+ htype=1 .*-> 1 good=(?:1|5|19)\b'),
    'crash':    re.compile(r'FATAL|CRASH|Unhandled'),
}

with open(LOG, 'r', encoding='utf-8', errors='replace') as f:
    lines = f.readlines()

start = 1
if not all_sessions:
    for i, line in enumerate(lines):
        if '===== cnmod_hook.dll' in line:
            start = i  # 0-based indeks markera -> linie 1-based od i+1
    print(f'     sesji w pliku: {sum("===== cnmod_hook.dll" in l for l in lines)}, '
          f'analizuje od linii {start + 1} do {len(lines)}')
else:
    print(f'     analizuje CALY plik ({len(lines)} linii)')

hits = {k: [] for k in PATS}
gate_callers = {}

for i in range(start, len(lines)):
    line = lines[i]
    for k, rx in PATS.items():
        m = rx.search(line)
        if m:
            hits[k].append((i + 1, line.rstrip()))
            if k == 'gate66':
                gate_callers[m.group(2)] = gate_callers.get(m.group(2), 0) + 1

print()
LABELS = [
    ('gate66',   '1. bramka 0x4316F3 pyta o dobro 66 dla htype=1 (HQ)'),
    ('fc5a66',   '2. planista 0x45FC5A wybral dobro 66 dla htype=1'),
    ('act5_66',  '3. tragarz wychodzi z act5 z ad0=66'),
    ('stw57',    '4a. wegiel zabrany ze zrodla (htype=57, amount=-1)'),
    ('frames66', '4b. tragarz niesie wegiel (ad4=66)'),
    ('stw1',     '5. wegiel dowieziony do HQ (htype=1, amount=+1)'),
]

print('=== KRYTERIA ===')
for k, label in LABELS:
    n = len(hits[k])
    print(f'{"OK " if n else "-- "}{label}: {n}')
    for ln, txt in hits[k][:3]:
        print(f'      l.{ln}: {txt[:175]}')

print()
print('caller bramki 0x4316F3 dla dobra 66 (htype=1):')
if gate_callers:
    for c, n in sorted(gate_callers.items(), key=lambda x: -x[1]):
        print(f'  {c}: {n}')
else:
    print('  (brak)')

n_reg = len(hits['fc5a_reg'])
print()
print(f'KONTROLA REGRESJI: [fc5a] htype=1 -> 1 good=1/5/19: {n_reg}'
      + ('' if n_reg else '  <-- BRAK: HQ przestal zamawiac wode/drewno/chleb!'))
print(f'CRASH w logu: {len(hits["crash"])}'
      + ('' if not hits['crash'] else '  <-- NATYCHMIAST COFNAC PATCH'))

ok = all(len(hits[k]) for k, _ in LABELS)
print()
print(f'=== WERDYKT: {"SUKCES" if ok else "NIEKOMPLETNE"} ===')
if not ok:
    print('Brakujace punkty -> tabela obalenia w HANDOFF-2026-11-23, sekcja 6.')
