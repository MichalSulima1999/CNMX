with open('.ai/tmp/exe_full.asm', 'r', encoding='latin-1') as f:
    lines = f.readlines()

for i, line in enumerate(lines):
    if '+0x30]' in line and ('mov' in line or 'cmp' in line):
        # sprawdzmy czy wczesniej byl cmp z 4 lub 0x4
        s = max(0, i-25)
        e = min(len(lines), i+10)
        block = "".join(lines[s:e])
        if 'cmp' in block and (',0x4\n' in block or ',0x4 ' in block or ', 0x4' in block or ',4\n' in block or ', 4\n' in block):
            if '511420' in block or 'landscapetype' in block or '510bd' in block or '4a2222' in block or '42c0' in block or '4b' in block:
                print(f"Candidate at line {i+1}:")
                print("".join(lines[s:min(len(lines), i+15)]))
                print("="*60)
