with open('.ai/tmp/landscapetypes.txt', 'r', encoding='cp1250') as f:
    text = f.read()

import re

blocks = text.split('%01%landscapetype')
for b in blocks:
    m = re.search(r'type\s+(\d+)', b)
    if m:
        t = int(m.group(1))
        if t in [7, 14, 16, 17, 18, 19, 20, 29, 30, 39, 42, 50, 66]:
            print(f"=== LANDSCAPETYPE {t} ===")
            print(b.strip())
