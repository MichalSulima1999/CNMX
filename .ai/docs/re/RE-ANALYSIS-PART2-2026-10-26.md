# RE — Analiza partia 2 (20 funkcji, 0x4020f2–0x40277e)

| Adres | Opis (roboczy) | Wywołania kluczowe | Stringi |
|---|---|---|---|
| 0x4020f2 | Helper (wywoływany przez 0x41fb7a, 0x433662) | — | — |
| 0x402103 | Helper | — | — |
| 0x402111 | Helper (wiele wywołań) | — | — |
| 0x402122 | Start kampanii ekranu | FUN_00401981, FUN_004022ee, FUN_00402583, FUN_00402673, FUN_00404041, FUN_00478479, FUN_0047848a, FUN_004784bf | start_campaign_4_screen, start_campaign_3_screen |
| 0x402240 | Helper inicjalizacji | FUN_00401bd6, FUN_004040da, FUN_0040412c, FUN_0047f7e7, FUN_004d162a, FUN_004d1a6b, FUN_004e5628 | — |
| 0x4022a6 | Helper z timerem | FUN_004022ee, thunk_FUN_0040786e, FUN_004787b3, WINMM::timeGetTime, FUN_004d1672 | — |
| 0x4022ee | Helper z timerem | FUN_0040a6d9, WINMM::timeGetTime, FUN_004d1c0b, FUN_004e556b, _memset | cn.plmaps\demo_mainmenu_10 |
| 0x402343 | Alokacja | FUN_0040306e, operator_new | — |
| 0x40236c | Helper | FUN_0040323f, FUN_004e5628 | — |
| 0x402397 | Helper | FUN_00403282 | — |
| 0x4023a2 | Wrapper → 0x4023af | FUN_004023af | — |
| 0x4023af | Orkiestracja | FUN_00401c1e, FUN_00402122, FUN_00402343, FUN_004027c5 | — |
| 0x402401 | Helper inicjalizacji | FUN_00401ccc, FUN_00402240, FUN_0040236c, FUN_004027ee | — |
| 0x402431 | Helper (wiele wywołań) | — | — |
| 0x402442 | Wrapper | FUN_004023af, FUN_00402401 | — |
| 0x402471 | DMManager (błąd) | KERNEL32::OutputDebugStringA, KERNEL32::Sleep, FUN_00401963, FUN_00401d39, FUN_004022a6, FUN_00402397, FUN_00402442, FUN_00402819 | DMManager reports error: %s |
| 0x402583 | Ładowanie ekranów | FUN_00402673, FUN_0040277e, FUN_00405b9f, FUN_0040bd7b, FUN_0040be83, FUN_0040c634, FUN_0040c6cf, FUN_0040cb55 | cn.plmod\pictures\bitmaps\loadscreen.bmp, titlescreen.bmp |
| 0x402673 | Helper (wiele wywołań) | — | — |
| 0x402690 | Helper render | FUN_0040277e, FUN_0040c66f, FUN_0040c6cf, FUN_0040ca57, FUN_0040e045, FUN_0040f71c, CRect::CRect, FUN_004e5820 | — |
| 0x40277e | Helper z Sleep | KERNEL32::Sleep, FUN_004787b3, FUN_00479195 | — |

Uwagi: nadal inicjalizacja/UI. Rdzeń produkcji/budynków zaczyna się od 0x43xxxx.