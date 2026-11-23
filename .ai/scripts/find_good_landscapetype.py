with open('.ai/tmp/exe_full.asm', 'r', encoding='latin-1') as f:
    lines = f.readlines()

import re

print("Searching for good_types (0x511420) + 0x20 (landscapetype) usage...")
for i, line in enumerate(lines):
    if '511420' in line:
        # print context around this line
        start = max(0, i - 5)
        end = min(len(lines), i + 20)
        context = "".join(lines[start:end])
        if '0x20' in context or '0x38' in context or '0x3c' in context:
            print(f"--- MATCH around line {i+1} ---")
            for j in range(start, end):
                print(f"{j+1}: {lines[j]}", end="")
