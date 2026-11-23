with open('CN.PLMOD.exe', 'rb') as f:
    f.seek(0x459ce)
    data = f.read(16 * 4)

import struct

entries = struct.unpack('<16I', data)
for idx, target in enumerate(entries):
    print(f"Case {idx:2d}: 0x{target:06X}")
