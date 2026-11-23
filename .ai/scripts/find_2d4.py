with open('.ai/tmp/exe_full.asm', 'r', encoding='latin-1') as f:
    lines = f.readlines()

for i, line in enumerate(lines):
    if '0x2d4' in line:
        print(f"Line {i+1}: {line.strip()}")
