with open('.ai/tmp/exe_full.asm', 'r', encoding='latin-1') as f:
    lines = f.readlines()

for i, line in enumerate(lines):
    if '441b83' in line.lower() and 'call' in line.lower():
        print(f"Line {i+1}: {line.strip()}")
        # print 5 lines before and after
        s = max(0, i-4)
        e = min(len(lines), i+6)
        for j in range(s, e):
            print(f"  {j+1}: {lines[j].strip()}")
