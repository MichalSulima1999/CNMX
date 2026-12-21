"""Podglad disasm wokol adresu z .ai/tmp/s2/exe.disasm.txt (UTF-16)."""
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')
DIS = r'G:\Games\CnMod 1.2\.ai\tmp\s2\exe.disasm.txt'
addr = int(sys.argv[1], 16)
before = int(sys.argv[2]) if len(sys.argv) > 2 else 12
after = int(sys.argv[3]) if len(sys.argv) > 3 else 8
text = open(DIS, 'rb').read().decode('utf-16')
lines = text.splitlines()
pad = sys.argv[4] if len(sys.argv) > 4 else None
if pad:
    p = int(pad, 16)
    lines = open(p, 'rb').read().decode('utf-16').splitlines()
pat = re.compile(r'^\s*0*%x:' % addr, re.IGNORECASE)
for i, ln in enumerate(lines):
    if pat.match(ln):
        for j in range(max(0, i - before), min(len(lines), i + after + 1)):
            print(lines[j])
        break
else:
    print('nie znaleziono 0x%X' % addr)
