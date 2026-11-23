with open('CN.PLMOD.exe', 'rb') as f:
    data = f.read()

import re

for pattern in [b'landscapeToPickup', b'landscapeToStore', b'landscapeToHarvest', b'landscapetype']:
    pos = 0
    while True:
        pos = data.find(pattern, pos)
        if pos == -1:
            break
        va = 0x400000 + pos
        print(f"Found {pattern.decode()} at file offset 0x{pos:X} (VA 0x{va:X})")
        # search for references to VA in data
        va_bytes = va.to_bytes(4, 'little')
        ref_pos = 0
        while True:
            ref_pos = data.find(va_bytes, ref_pos)
            if ref_pos == -1:
                break
            ref_va = 0x400000 + ref_pos
            print(f"  referenced at file offset 0x{ref_pos:X} (VA 0x{ref_va:X})")
            ref_pos += 4
        pos += len(pattern)
