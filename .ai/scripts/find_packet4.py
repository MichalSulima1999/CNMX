with open('.ai/tmp/exe_full.asm', 'r', encoding='latin-1') as f:
    lines = f.readlines()

for i, line in enumerate(lines):
    # szukajmy cmp reg, 4 lub instrukcji czytającej offset 0x2D4 lub 0x30
    if '+0x30' in line and '0x2d4' in line:
        print(f"Line {i+1}: {line.strip()}")
    if 'cmp' in line and ',0x4' in line and i > 220000 and i < 270000:
        # sprawdzmy czy w poblizu jest 0x2d4
        s = max(0, i-5)
        e = min(len(lines), i+25)
        block = "".join(lines[s:e])
        if '0x2d4' in block or '0x2fc' in block or '511420' in block:
            print(f"Match at line {i+1}:")
            print(block)
