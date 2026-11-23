with open('CN.PLMOD.exe', 'rb') as f:
    data = f.read()

pos = 0
while True:
    pos = data.find(b'transition', pos)
    if pos == -1:
        break
    va = 0x400000 + pos
    print(f"transition string at 0x{pos:X} (VA 0x{va:X})")
    pos_bytes = va.to_bytes(4, 'little')
    r = 0
    while True:
        r = data.find(pos_bytes, r)
        if r == -1:
            break
        print(f"  ref at 0x{r:X} (VA 0x{0x400000+r:X})")
        r += 4
    pos += 10
