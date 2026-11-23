# RE — Search: writes to +0x195 (can_produce)

0x44a0d9: lines 105, 193 — ustawia can_produce[g]=1
0x44a98a: lines 94, 178 — ustawia can_produce[g]=1

Wniosek: can_produce jest ustawiane w 0x44a0d9 i 0x44a98a (scheduler/dispatcher). Jeśli węgiel (66) nie jest tam uwzględniony, can_produce[66] pozostaje 0.

