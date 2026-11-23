with open('.ai/tmp/landscapetypes.txt', 'r', encoding='cp1250') as f:
    lines = f.readlines()

t = None
n = None
for line in lines:
    line = line.strip()
    if 'type ' in line:
        parts = line.split('type ')
        if len(parts) > 1 and parts[1].strip().isdigit():
            t = int(parts[1].strip())
    if 'name ' in line and t is not None:
        parts = line.split('name ')
        if len(parts) > 1:
            n = parts[1].strip().strip('"')
            print(f"{t:2d}: {n}")
            t = None
            n = None
