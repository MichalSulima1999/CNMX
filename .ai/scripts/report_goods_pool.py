"""Stan puli dobr w danych gry vs limity silnika (na potrzeby pytania o skale patcha).

Czyta:
  Data/logic/goodtypes.ini        - rekordy [goodtype] (name + type)
  CN.PLMOD/types/houses.ini       - logicstock / logicproduction (max indeks dobra)
"""
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')

t = open(r'Data/logic/goodtypes.ini', encoding='cp1250').read()
rows = []
for b in re.split(r'(?=\[goodtype\])', t):
    m = re.search(r'name\s+"([^"]+)"', b)
    ty = re.search(r'^type\s+(\d+)', b, re.M)
    if m and ty:
        rows.append((int(ty.group(1)), m.group(1)))

print(f'rekordow [goodtype]: {len(rows)}')
by_type = {}
for ty, nm in rows:
    by_type.setdefault(ty, []).append(nm)

print(f'unikalnych type: {len(by_type)}, zakres {min(by_type)}..{max(by_type)}')
dups = {k: v for k, v in by_type.items() if len(v) > 1}
print(f'duplikaty type: {dups}')
missing = [i for i in range(1, max(by_type) + 1) if i not in by_type]
print(f'brakujace indeksy w zakresie 1..{max(by_type)}: {missing}')

print()
print('--- dobra od 50 w gore ---')
for ty in sorted(by_type):
    if ty >= 50:
        print(f'  {ty}: {", ".join(by_type[ty])}')

print()
t2 = open(r'CN.PLMOD/types/houses.ini', encoding='cp1250').read()
st = [int(x) for x in re.findall(r'^logicstock\s+(\d+)', t2, re.M)]
pr = [int(x) for x in re.findall(r'^logicproduction\s+(\d+)', t2, re.M)]
print(f'houses.ini: blokow [logichousetype]: {t2.count("[logichousetype]")}')
print(f'logicstock: {len(st)} wpisow, max good = {max(st)}, unikalne = {sorted(set(st))}')
print(f'logicproduction: {len(pr)} wpisow, max good = {max(pr)}, unikalne = {sorted(set(pr))}')

print()
print('--- ktore dobra 1..67 maja slot w jakimkolwiek budynku ---')
have = set(st) | set(pr)
print('bez slotu (nie da sie ich przechowywac):',
      [i for i in range(1, 68) if i not in have])
