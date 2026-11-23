# RE — Analiza partia 1 (20 funkcji, 0x401000–0x401d39)

| Adres | Opis (roboczy) | Wywołania kluczowe | Stringi |
|---|---|---|---|
| 0x401000 | Init/uruchomienie gry (katalog, ikony, muzyka) | FUN_004016f4, FUN_00401756, FUN_004027b3, FUN_00403620 | cda_off, dm_volume, \datax\dm2\, music_mode |
| 0x401603 | Dispatcher/loop init | FUN_00401b86, FUN_00402401, FUN_00402673, … | — |
| 0x4016f4 | Helper render/init | FUN_0047827b, FUN_00478349, FUN_0047906c | — |
| 0x401712 | Helper render/init | FUN_0047827b, FUN_0047832c, FUN_0047906c | — |
| 0x401730 | Helper | FUN_004782b3 | — |
| 0x401756 | Helper render/init | FUN_0047827b, FUN_004782b3, FUN_0047832c, FUN_00478349, FUN_0047906c | — |
| 0x4017a3 | Manager UI/ekranu | FUN_00401756, FUN_00478362, FUN_00478479, FUN_0047848a, FUN_004784bf, FUN_0047bfb4, FUN_0047c6bf, FUN_0049f52b | — |
| 0x401932 | (brak callees) | — | — |
| 0x40194e | Wrapper → 0x4017a3 | FUN_004017a3 | — |
| 0x401963 | Wrapper → 0x4017a3 | FUN_004017a3 | — |
| 0x401981 | Alokacja/obiekt | FUN_00406c3e, FUN_0040704b, thunk_FUN_00415e8a, FUN_0047d3e6, operator_new | — |
| 0x4019d6 | Start mapy | FUN_00406c18, FUN_0040704b, FUN_00407508, FUN_00407a85, FUN_00408fb0, FUN_0040a6d9, FUN_0049fe6e, FUN_004a212c | start_map |
| 0x401b86 | Helper | FUN_00406e53, FUN_00407291, FUN_0047d8a3, FUN_004e5628 | — |
| 0x401bd6 | Helper | FUN_00407291 | — |
| 0x401bea | (brak callees) | — | — |
| 0x401bfb | Helper | FUN_004e0e5d | — |
| 0x401c13 | Helper | FUN_00402690 | — |
| 0x401c1e | Orkiestracja startu | FUN_00401981, FUN_004019d6, FUN_00402583, FUN_00402673, FUN_00478479, FUN_0047848a, FUN_004784bf, FUN_0049eff0 | — |
| 0x401ccc | Helper inicjalizacji | FUN_00401bd6, FUN_00403998, FUN_00405a10, FUN_0047f7e7, FUN_0049f304, FUN_0049f4b4, FUN_0049fccc, FUN_004e5628 | — |
| 0x401d39 | Start FMV / sieć | FUN_00402431, FUN_00405a91, FUN_0040a557, thunk_FUN_0040786e, FUN_0040b258, FUN_004787b3, FUN_0047fded, FUN_0049f3a3 | start_fmv, >> NET: '%s', >> %s %s! |

Uwagi: to inicjalizacja gry/UI, nie rdzeń produkcji. Rdzeń produkcji/budynków zaczyna się wyżej (0x43xxxx, 0x44xxxx).