import re
import sys

import capstone

sys.stdout.reconfigure(encoding='utf-8')

EXE = r'G:\Games\CnMod 1.2\CN.PLMOD.exe'
PATCHES = r'G:\Games\CnMod 1.2\etapa_gen\patches_ext.h'
BASE = 0x400000

data = bytearray(open(EXE, 'rb').read())

entries = []
txt = open(PATCHES, 'r', encoding='utf-8', errors='replace').read()
for m in re.finditer(r'\{\s*0x([0-9A-Fa-f]+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*\{([^}]*)\}', txt):
    rva = int(m.group(1), 16)
    off = int(m.group(2))
    size = int(m.group(3))
    by = bytes(int(x, 16) for x in re.findall(r'0x([0-9A-Fa-f]{2})', m.group(4)))
    entries.append((rva, off, size, by, m.group(0)[:120]))

print(f'wpisow w PATCHES[]: {len(entries)}')

# 1. nakladanie sie zapisow (ten sam bajt dwa razy, rozna wartosc)
owner = {}
conflicts = 0
for rva, off, size, by, _ in entries:
    for i in range(size):
        a = rva + off + i
        v = by[i] if i < len(by) else 0
        if a in owner and owner[a][0] != v:
            conflicts += 1
            print(f'  KOLIZJA RVA 0x{a:X}: 0x{owner[a][0]:02X} (z 0x{owner[a][1]:X}) vs 0x{v:02X} (z 0x{rva:X})')
        owner[a] = (v, rva)
print(f'kolizji (rozne wartosci): {conflicts}')

# 2. nowy wpis
new = [e for e in entries if e[0] == 0x5FD14]
print()
print('wpis 0x5FD14:', 'JEST' if new else 'BRAK', len(new), 'szt.')
for rva, off, size, by, raw in new:
    print('  ', raw[:150])
    print('   off=', off, 'size=', size, 'bytes=', ' '.join(f'{x:02X}' for x in by[:size]))

# 3. symulacja: stan przed i po
addr = 0x45FD11
off = addr - BASE
before = bytes(data[off:off + 7])
after = bytearray(data)
for rva, o, size, by, _ in entries:
    a = rva + o
    after[a:a + size] = by[:size]
after_instr = bytes(after[off:off + 7])

md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
for name, code in (('PRZED', before), ('PO   ', after_instr)):
    insn = next(md.disasm(bytes(code), addr), None)
    print(f'{name} @0x{addr:08X}: ' + ' '.join(f'{x:02X}' for x in code)
          + f'   ->  {insn.mnemonic} {insn.op_str}' if insn else name)

# 4. imm = 55*0xD0 vs 66*0xD0
imm_before = int.from_bytes(before[3:7], 'little')
imm_after = int.from_bytes(after_instr[3:7], 'little')
print(f'imm: 0x{imm_before:X} = {imm_before} = {imm_before // 0xD0} * 0xD0'
      f'  ->  0x{imm_after:X} = {imm_after} = {imm_after // 0xD0} * 0xD0')
