with open('.ai/tmp/exe_full.asm', 'r', encoding='latin-1') as f:
    lines = f.readlines()

for target in ['45b8b9', '45b928', '45b981', '45ba8e', '45baf7']:
    print(f"=== CALLERS OF 0x{target.upper()} ===")
    for i, line in enumerate(lines):
        if target in line.lower() and ('call' in line.lower() or 'jmp' in line.lower()):
            print(f"Line {i+1}: {line.strip()}")
            s = max(0, i-4)
            e = min(len(lines), i+5)
            for j in range(s, e):
                print(f"  {j+1}: {lines[j].strip()}")
