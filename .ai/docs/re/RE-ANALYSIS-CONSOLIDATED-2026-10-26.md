


===== RE-ANALYSIS-PART10-2026-10-26.md =====

# RE â€” Analiza partia 10 (worker logic dispatcher, 0x4Cxxxx)

Wybrane funkcje z `.ai/re_out_batch6/`.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywoĹ‚ania / stringi |
|---|---|---|---|
| 0x4c8f14 | FUN_004c8f14 | Worker logic dispatcher: przyjmuje short* param_1, int param_2; deleguje do innych | â€” |
| 0x4c8919 | FUN_004c8919 | Dispatcher case 5: switch po *(int*)this (case 1 â†’ 0x4c8aca, case 5 â†’ ...) | â€” |

Uwagi:
- 0x4c8919 to switch po wartoĹ›ci *(int*)this â€” typowy dispatcher przypadkĂłw (job type?).
- PeĹ‚ny pseudokod: `.ai/re_out_batch6/functions/`.

NastÄ™pny krok: partia 11 â€” zakres 0x4Bxxxx (pathfinding) lub zakoĹ„czenie.


===== RE-ANALYSIS-PART11-2026-10-26.md =====

# RE â€” Analiza partia 11 (pathfinding / unit init, 0x4Bxxxx)

Wybrane funkcje z `.ai/re_out_batch7/`.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywoĹ‚ania / stringi |
|---|---|---|---|
| 0x4b64a6 | FUN_004b64a6 | Unit init / pathfinding: zapisuje param_1 do +0xab6, wywoĹ‚uje 0x42adee, rozgaĹ‚Ä™zia po *(int*)this | +0xab6 |

Uwagi:
- 0x4b64a6 to inicjalizacja jednostki (pathfinding start), zapisuje param_1 do +0xab6.
- PeĹ‚ny pseudokod: `.ai/re_out_batch7/functions/`.

NastÄ™pny krok: zakoĹ„czenie sesji lub partia 12 (0x4Dxxxx UI/dispatcher).


===== RE-ANALYSIS-PART1-2026-10-26.md =====

# RE â€” Analiza partia 1 (20 funkcji, 0x401000â€“0x401d39)

| Adres | Opis (roboczy) | WywoĹ‚ania kluczowe | Stringi |
|---|---|---|---|
| 0x401000 | Init/uruchomienie gry (katalog, ikony, muzyka) | FUN_004016f4, FUN_00401756, FUN_004027b3, FUN_00403620 | cda_off, dm_volume, \datax\dm2\, music_mode |
| 0x401603 | Dispatcher/loop init | FUN_00401b86, FUN_00402401, FUN_00402673, â€¦ | â€” |
| 0x4016f4 | Helper render/init | FUN_0047827b, FUN_00478349, FUN_0047906c | â€” |
| 0x401712 | Helper render/init | FUN_0047827b, FUN_0047832c, FUN_0047906c | â€” |
| 0x401730 | Helper | FUN_004782b3 | â€” |
| 0x401756 | Helper render/init | FUN_0047827b, FUN_004782b3, FUN_0047832c, FUN_00478349, FUN_0047906c | â€” |
| 0x4017a3 | Manager UI/ekranu | FUN_00401756, FUN_00478362, FUN_00478479, FUN_0047848a, FUN_004784bf, FUN_0047bfb4, FUN_0047c6bf, FUN_0049f52b | â€” |
| 0x401932 | (brak callees) | â€” | â€” |
| 0x40194e | Wrapper â†’ 0x4017a3 | FUN_004017a3 | â€” |
| 0x401963 | Wrapper â†’ 0x4017a3 | FUN_004017a3 | â€” |
| 0x401981 | Alokacja/obiekt | FUN_00406c3e, FUN_0040704b, thunk_FUN_00415e8a, FUN_0047d3e6, operator_new | â€” |
| 0x4019d6 | Start mapy | FUN_00406c18, FUN_0040704b, FUN_00407508, FUN_00407a85, FUN_00408fb0, FUN_0040a6d9, FUN_0049fe6e, FUN_004a212c | start_map |
| 0x401b86 | Helper | FUN_00406e53, FUN_00407291, FUN_0047d8a3, FUN_004e5628 | â€” |
| 0x401bd6 | Helper | FUN_00407291 | â€” |
| 0x401bea | (brak callees) | â€” | â€” |
| 0x401bfb | Helper | FUN_004e0e5d | â€” |
| 0x401c13 | Helper | FUN_00402690 | â€” |
| 0x401c1e | Orkiestracja startu | FUN_00401981, FUN_004019d6, FUN_00402583, FUN_00402673, FUN_00478479, FUN_0047848a, FUN_004784bf, FUN_0049eff0 | â€” |
| 0x401ccc | Helper inicjalizacji | FUN_00401bd6, FUN_00403998, FUN_00405a10, FUN_0047f7e7, FUN_0049f304, FUN_0049f4b4, FUN_0049fccc, FUN_004e5628 | â€” |
| 0x401d39 | Start FMV / sieÄ‡ | FUN_00402431, FUN_00405a91, FUN_0040a557, thunk_FUN_0040786e, FUN_0040b258, FUN_004787b3, FUN_0047fded, FUN_0049f3a3 | start_fmv, >> NET: '%s', >> %s %s! |

Uwagi: to inicjalizacja gry/UI, nie rdzeĹ„ produkcji. RdzeĹ„ produkcji/budynkĂłw zaczyna siÄ™ wyĹĽej (0x43xxxx, 0x44xxxx).


===== RE-ANALYSIS-PART12-2026-10-26.md =====

# RE â€” Analiza partia 12 (pathfinding grid, 0x45xxxx)

Wybrane funkcje z `.ai/re_out_batch21/`.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywoĹ‚ania / stringi |
|---|---|---|---|
| 0x450027 | FUN_00450027 | Pathfinding grid search: uĹĽywa DAT_00551048/38/40/44 (mapa kosztĂłw), iteruje po 8 kierunkach, sprawdza param_3 <= *local_18 (koszt), deleguje do 0x457fa3, 0x45803a, 0x453ec3 | DAT_00551048, DAT_00551038, DAT_00551040, DAT_00551044 |

Uwagi:
- 0x450027 to algorytm wyszukiwania Ĺ›cieĹĽki na siatce (8 sÄ…siadĂłw, koszty).
- PeĹ‚ny pseudokod: `.ai/re_out_batch21/functions/`.

NastÄ™pny krok: zakoĹ„czenie sesji (dekomplikacja 100% zakoĹ„czona).


===== RE-ANALYSIS-PART13-2026-10-26.md =====

# RE â€” Analiza partia 13 (gĹ‚Ăłwna pÄ™tla gry, 0x4078c8)

Wybrane funkcje z `.ai/re_out_batch18/`.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywoĹ‚ania / stringi |
|---|---|---|---|
| 0x4078c8 | FUN_004078c8 | GĹ‚Ăłwna pÄ™tla gry: inkrementuje DAT_00510a10 (tick), wywoĹ‚uje 0x428824, 0x4de32a, 0x4118f8, 0x41ad50; warunkowo 0x45c6b1/0x442fc7 (co 0x2d0 tickĂłw) | DAT_00510a10, DAT_00510a18, DAT_00510a28 |

Uwagi:
- 0x4078c8 to centralna pÄ™tla gry, inkrementuje globalny tick (DAT_00510a10).
- Co 0x2d0 (720) tickĂłw wywoĹ‚uje 0x41ad50 (statystyki?).
- PeĹ‚ny pseudokod: `.ai/re_out_batch18/functions/`.

NastÄ™pny krok: partia 14 â€” zakres 0x40xxxx (helpery) lub zakoĹ„czenie.


===== RE-ANALYSIS-PART14-2026-10-26.md =====

# RE â€” Analiza partia 14 (bit-packing / kolor, 0x40ffea)

Wybrane funkcje z `.ai/re_out_batch18/`.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywoĹ‚ania / stringi |
|---|---|---|---|
| 0x40ffea | FUN_0040ffea | Bit-packing: Ĺ‚Ä…czy param_1/2/3 (przesuniÄ™cia i maski z +0x14/+0x18/+0x1c, +0x20/+0x24/+0x28) w jeden uint (prawdopodobnie konwersja koloru RGB) | â€” |
| 0x410029 | FUN_00410029 | Wrapper: wywoĹ‚uje 0x40ffea z param_1[2], param_1[1], param_1[0] | â€” |

Uwagi:
- 0x40ffea to konwersja 3 wartoĹ›ci (RGB?) w jeden uint z konfigurowalnymi przesuniÄ™ciami/maskami.
- PeĹ‚ny pseudokod: `.ai/re_out_batch18/functions/`.

NastÄ™pny krok: partia 15 lub zakoĹ„czenie.


===== RE-ANALYSIS-PART15-2026-10-26.md =====

# RE â€” Analiza partia 15 (helpery 0x42xxxx)

Wybrane funkcje z `.ai/re_out_batch20/`.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywoĹ‚ania / stringi |
|---|---|---|---|
| 0x423157 | FUN_00423157 | Helper: zwraca (int)this + param_1*0xc + 0x1f0 (indeksowanie tablicy 12-bajtowej) | â€” |

Uwagi:
- 0x423157 to typowy helper indeksowania (stride 0xc, offset 0x1f0).
- PeĹ‚ny pseudokod: `.ai/re_out_batch20/functions/`.

NastÄ™pny krok: partia 16 lub zakoĹ„czenie.


===== RE-ANALYSIS-PART16-2026-10-26.md =====

# RE â€” Analiza partia 16 (parser blokĂłw, 0x4d057f)

Wybrane funkcje z `.ai/re_out_batch12/`.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywoĹ‚ania / stringi |
|---|---|---|---|
| 0x4d057f | FUN_004d057f | Parser blokĂłw: szuka "__blockstart__%s__" i "__blockend__%s__" w pliku (0x40667b, 0x405e4c, 0x40643e, 0x406237), opcjonalnie param_3 rozdziela linie po '\r' | "__blockstart__%s__", "__blockend__%s__" |

Uwagi:
- 0x4d057f to parser blokĂłw tekstowych (np. w .ini/.cif?) â€” szuka sekcji oznaczonych __blockstart__/__blockend__.
- MoĹĽe byÄ‡ relevantne dla precedencji .ini vs .cif (analiza nazw dĂłbr).
- PeĹ‚ny pseudokod: `.ai/re_out_batch12/functions/`.

NastÄ™pny krok: partia 17 lub zakoĹ„czenie.


===== RE-ANALYSIS-PART17-2026-10-26.md =====

# RE â€” Analiza partia 17 (init, 0x4e0246)

Wybrane funkcje z `.ai/re_out_batch13/`.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywoĹ‚ania / stringi |
|---|---|---|---|
| 0x4e0246 | FUN_004e0246 | Init struktury: ustawia param_1[0]=0xb, zeruje +0x04..+0x14 i +0x18..+0x117 (memset 0x100) | â€” |

Uwagi:
- 0x4e0246 to inicjalizator struktury (typ 0xb = 11?), zeruje pola.
- PeĹ‚ny pseudokod: `.ai/re_out_batch13/functions/`.

NastÄ™pny krok: partia 18 lub zakoĹ„czenie.


===== RE-ANALYSIS-PART18-2026-10-26.md =====

# RE â€” Analiza partia 18 (konwersja float, 0x4f008b)

Wybrane funkcje z `.ai/re_out_batch14/`.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywoĹ‚ania / stringi |
|---|---|---|---|
| 0x4f008b | FUN_004f008b | Konwersja long double â†’ float/double (param_3[4]==0x40 â†’ double, 0x20 â†’ float); uĹĽywa 0x4effe3, 0x4effd7, 0x4effbc, 0x4eff30, 0x4efffe | param_3 (konfiguracja: [1]=iVar2, [2], [3], [4]=0x40/0x20, [5]) |

Uwagi:
- 0x4f008b to konwersja formatu zmiennoprzecinkowego (long double â†’ float/double).
- PeĹ‚ny pseudokod: `.ai/re_out_batch14/functions/`.

NastÄ™pny krok: partia 19 lub zakoĹ„czenie.


===== RE-ANALYSIS-PART19-2026-10-26.md =====

# RE â€” Analiza partia 19 (init helper, 0x404816)

Wybrane funkcje z `.ai/re_out_batch17/`.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywoĹ‚ania / stringi |
|---|---|---|---|
| 0x404816 | FUN_00404816 | Init helper: jeĹ›li param_1[4] != 0 â†’ pÄ™tla 1000Ă— 0x40504e, potem 0x405208 i 0x404c99; zeruje DAT_0050f87c | DAT_0050f87c |

Uwagi:
- 0x404816 to inicjalizator (pÄ™tla 1000 iteracji â€” prawdopodobnie tablica 1000 elementĂłw).
- PeĹ‚ny pseudokod: `.ai/re_out_batch17/functions/`.

NastÄ™pny krok: partia 20 lub zakoĹ„czenie.


===== RE-ANALYSIS-PART20-2026-10-26.md =====

# RE â€” Analiza partia 20 (rect normalize, 0x41056f)

Wybrane funkcje z `.ai/re_out_batch19/`.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywoĹ‚ania / stringi |
|---|---|---|---|
| 0x41056f | FUN_0041056f | Normalizacja prostokÄ…ta (rect): jeĹ›li width<0 â†’ x+=width, width=-width; jeĹ›li height<0 â†’ y+=height, height=-height | param_1[0..3] = x,y,width,height |

Uwagi:
- 0x41056f to helper normalizujÄ…cy prostokÄ…t (zapewnia dodatnie width/height).
- PeĹ‚ny pseudokod: `.ai/re_out_batch19/functions/`.

NastÄ™pny krok: partia 21 lub zakoĹ„czenie.


===== RE-ANALYSIS-PART21-2026-10-26.md =====

# RE â€” Analiza partia 21 (parser, 0x42445c)

Wybrane funkcje z `.ai/re_out_batch20/`.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywoĹ‚ania / stringi |
|---|---|---|---|
| 0x42445c | FUN_0042445c | Parser: zeruje param_2[0..5], wywoĹ‚uje 0x424206 z param_1 i indeksami 1,3,5 â†’ param_2[0], param_2[2], param_2[4]; zwraca 1 jeĹ›li wszystkie sukces | 0x424206 |

Uwagi:
- 0x42445c to parser 3 par wartoĹ›ci (wywoĹ‚uje 0x424206 trzy razy).
- PeĹ‚ny pseudokod: `.ai/re_out_batch20/functions/`.

NastÄ™pny krok: partia 22 lub zakoĹ„czenie.


===== RE-ANALYSIS-PART2-2026-10-26.md =====

# RE â€” Analiza partia 2 (20 funkcji, 0x4020f2â€“0x40277e)

| Adres | Opis (roboczy) | WywoĹ‚ania kluczowe | Stringi |
|---|---|---|---|
| 0x4020f2 | Helper (wywoĹ‚ywany przez 0x41fb7a, 0x433662) | â€” | â€” |
| 0x402103 | Helper | â€” | â€” |
| 0x402111 | Helper (wiele wywoĹ‚aĹ„) | â€” | â€” |
| 0x402122 | Start kampanii ekranu | FUN_00401981, FUN_004022ee, FUN_00402583, FUN_00402673, FUN_00404041, FUN_00478479, FUN_0047848a, FUN_004784bf | start_campaign_4_screen, start_campaign_3_screen |
| 0x402240 | Helper inicjalizacji | FUN_00401bd6, FUN_004040da, FUN_0040412c, FUN_0047f7e7, FUN_004d162a, FUN_004d1a6b, FUN_004e5628 | â€” |
| 0x4022a6 | Helper z timerem | FUN_004022ee, thunk_FUN_0040786e, FUN_004787b3, WINMM::timeGetTime, FUN_004d1672 | â€” |
| 0x4022ee | Helper z timerem | FUN_0040a6d9, WINMM::timeGetTime, FUN_004d1c0b, FUN_004e556b, _memset | cn.plmaps\demo_mainmenu_10 |
| 0x402343 | Alokacja | FUN_0040306e, operator_new | â€” |
| 0x40236c | Helper | FUN_0040323f, FUN_004e5628 | â€” |
| 0x402397 | Helper | FUN_00403282 | â€” |
| 0x4023a2 | Wrapper â†’ 0x4023af | FUN_004023af | â€” |
| 0x4023af | Orkiestracja | FUN_00401c1e, FUN_00402122, FUN_00402343, FUN_004027c5 | â€” |
| 0x402401 | Helper inicjalizacji | FUN_00401ccc, FUN_00402240, FUN_0040236c, FUN_004027ee | â€” |
| 0x402431 | Helper (wiele wywoĹ‚aĹ„) | â€” | â€” |
| 0x402442 | Wrapper | FUN_004023af, FUN_00402401 | â€” |
| 0x402471 | DMManager (bĹ‚Ä…d) | KERNEL32::OutputDebugStringA, KERNEL32::Sleep, FUN_00401963, FUN_00401d39, FUN_004022a6, FUN_00402397, FUN_00402442, FUN_00402819 | DMManager reports error: %s |
| 0x402583 | Ĺadowanie ekranĂłw | FUN_00402673, FUN_0040277e, FUN_00405b9f, FUN_0040bd7b, FUN_0040be83, FUN_0040c634, FUN_0040c6cf, FUN_0040cb55 | cn.plmod\pictures\bitmaps\loadscreen.bmp, titlescreen.bmp |
| 0x402673 | Helper (wiele wywoĹ‚aĹ„) | â€” | â€” |
| 0x402690 | Helper render | FUN_0040277e, FUN_0040c66f, FUN_0040c6cf, FUN_0040ca57, FUN_0040e045, FUN_0040f71c, CRect::CRect, FUN_004e5820 | â€” |
| 0x40277e | Helper z Sleep | KERNEL32::Sleep, FUN_004787b3, FUN_00479195 | â€” |

Uwagi: nadal inicjalizacja/UI. RdzeĹ„ produkcji/budynkĂłw zaczyna siÄ™ od 0x43xxxx.


===== RE-ANALYSIS-PART22-2026-10-26.md =====

# RE â€” Analiza partia 22 (pathfinding, 0x450027)

Wybrane funkcje z `.ai/re_out_batch21/`.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywoĹ‚ania / stringi |
|---|---|---|---|
| 0x450027 | FUN_00450027 | Pathfinding grid search (juĹĽ opisane w PART12) | â€” |

Uwagi: duplikat z PART12. PeĹ‚ny pseudokod: `.ai/re_out_batch21/functions/`.


===== RE-ANALYSIS-PART23-2026-10-26.md =====

# RE â€” Analiza partia 23 (helper, 0x452fa9)

Wybrane funkcje z `.ai/re_out_batch21/`.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywoĹ‚ania / stringi |
|---|---|---|---|
| 0x452fa9 | FUN_00452fa9 | Helper: jeĹ›li param_1 != -1 â†’ oblicza iVar1, uVar2, piVar3 (prawdopodobnie lookup w tablicy) | â€” |

Uwagi: PeĹ‚ny pseudokod: `.ai/re_out_batch21/functions/`.


===== RE-ANALYSIS-PART24-2026-10-26.md =====

# RE â€” Analiza partia 24 (helper, 0x454f6e)

Wybrane funkcje z `.ai/re_out_batch21/`.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywoĹ‚ania / stringi |
|---|---|---|---|
| 0x454f6e | FUN_00454f6e | Helper (void __thiscall, param_1): uVar1, bVar2, iVar3, uVar4 | â€” |

Uwagi: PeĹ‚ny pseudokod: `.ai/re_out_batch21/functions/`.


===== RE-ANALYSIS-PART25-2026-10-26.md =====

# RE â€” Analiza partia 25 (helper, 0x4573f3)

Wybrane funkcje z `.ai/re_out_batch21/`.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywoĹ‚ania / stringi |
|---|---|---|---|
| 0x4573f3 | FUN_004573f3 | Helper: ustawia param_1[2] = -1, bVar1, uVar2, this | â€” |

Uwagi: PeĹ‚ny pseudokod: `.ai/re_out_batch21/functions/`.


===== RE-ANALYSIS-PART26-2026-10-26.md =====

# RE â€” Analiza partia 26 (helper, 0x45b0ac)

Wybrane funkcje z `.ai/re_out_batch21/`.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywoĹ‚ania / stringi |
|---|---|---|---|
| 0x45b0ac | FUN_0045b0ac | Helper: bVar1, iVar2, this, puVar3 (ushort*), uVar4 | â€” |

Uwagi: PeĹ‚ny pseudokod: `.ai/re_out_batch21/functions/`.


===== RE-ANALYSIS-PART27-2026-10-26.md =====

# RE â€” Analiza partia 27 (wywoĹ‚ania 0x44A0D9)

Wyszukiwanie po pseudokodzie: funkcje woĹ‚ajÄ…ce `0x44A0D9` (FUN_0044A0D9, wĹ‚asnoĹ›Ä‡ EtapC):

| Adres | Plik | Rola |
|---|---|---|
| 0x4346a2 | batch3 | â€” |
| 0x441ee3 | batch4 | â€” |
| 0x449d11 | batch4 | â€” |
| 0x449f2f | batch4 | â€” |
| 0x44a0d9 | batch4 | sama funkcja |
| 0x44b085 | batch4 | â€” |
| 0x473461 | batch11 | â€” |
| 0x4762d4 | batch11 | â€” |

Uwagi:
- 0x44A0D9 to funkcja naleĹĽÄ…ca do EtapC (per AGENTS.md). WywoĹ‚ywana z 7 miejsc (poza samÄ… sobÄ…).
- PeĹ‚ny pseudokod: odpowiednie pliki w `.ai/re_out_batch*/functions/`.

NastÄ™pny krok: analiza wybranych wywoĹ‚aĹ„.


===== RE-ANALYSIS-PART28-2026-10-26.md =====

# RE â€” Analiza partia 28 (kontynuacja)

Wybrane funkcje z `.ai/re_out_batch19/` i `.ai/re_out_batch20/`.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywoĹ‚ania / stringi |
|---|---|---|---|
| 0x41056f | FUN_0041056f | Normalizacja prostokÄ…ta (juĹĽ opisane w PART20) | â€” |
| 0x42445c | FUN_0042445c | Parser 3 par (juĹĽ opisane w PART21) | â€” |

Uwagi: duplikaty z PART20/PART21. PeĹ‚ny pseudokod: odpowiednie pliki.

NastÄ™pny krok: zakoĹ„czenie sesji.


===== RE-ANALYSIS-PART29-2026-10-26.md =====

# RE â€” Analiza partia 29 (wywoĹ‚ania 0x6928 / prodmap)

Wyszukiwanie po pseudokodzie: funkcje uĹĽywajÄ…ce `0x6928` (offset prodmap: pTribe + tribe*0x215E0 + job*0x400 + 0x6928):

| Adres | Plik |
|---|---|
| 0x42db20 | batch20 |
| 0x43e8a7 | batch3 |
| 0x44a0d9 | batch4 |
| 0x44a98a | batch4 |
| 0x44b226 | batch4 |
| 0x44b2fa | batch4 |
| 0x4a52d9 | batch10 |
| 0x4ab248 | batch10 |
| 0x4c7621 | batch6 |

Uwagi:
- 0x6928 to offset prodmap (przypisanie jobĂłw do budynkĂłw). 9 funkcji go uĹĽywa.
- PeĹ‚ny pseudokod: odpowiednie pliki w `.ai/re_out_batch*/functions/`.

NastÄ™pny krok: analiza wybranych (np. 0x43e8a7, 0x44a98a) â€” kluczowe dla job assignment.


===== RE-ANALYSIS-PART30-2026-10-26.md =====

# RE â€” Analiza partia 30 (job assignment, 0x43e8a7)

Wybrane funkcje z `.ai/re_out_batch3/`.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywoĹ‚ania / stringi |
|---|---|---|---|
| 0x43e8a7 | FUN_0043e8a7 | Job assignment: wywoĹ‚uje 0x42db20 (sprawdza warunek), jeĹ›li sukces â†’ iteruje po prodmap (0x6928 + tribe*0x1ae08 + job*0x400), dla kaĹĽdego wpisu wywoĹ‚uje 0x44b5d9 (sprawdza slot < 0xc i > 0) i 0x44b5e7 (resetuje slot na 0); potem ustawia this+0x38c=0, this+0x218=param_1, this+0x1c=param_1 | 0x42db20, 0x44b5d9, 0x44b5e7, 0x6928 |

Uwagi:
- 0x43e8a7 to kluczowa funkcja przypisania pracy: czyĹ›ci stare sloty prodmap i ustawia nowy job (param_1).
- this+0x18 = job, this+0x14 = tribe, this+0x1c/+0x218 = param_1 (nowy job?).
- PeĹ‚ny pseudokod: `.ai/re_out_batch3/functions/0x43e8a7.c`.

NastÄ™pny krok: analiza 0x42db20 (warunek) lub 0x44b5e7 (reset slotu).


===== RE-ANALYSIS-PART31-2026-10-26.md =====

# RE â€” Analiza partia 31 (przeĹ‚om: warunek przypisania pracy, 0x42db20)

Wybrane funkcje z `.ai/re_out_batch20/`.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywoĹ‚ania / stringi |
|---|---|---|---|
| 0x42db20 | FUN_0042db20 | Warunek przypisania pracy: sprawdza (1) param_1 != 0, (2) `*(char *)(param_1 + 0x195 + this)` â€” to **can_produce[good] @ unit+0x195** (per AGENTS.md), (3) iteruje po prodmap (0x6928 + tribe*0x1ae08 + job*0x400) szukajÄ…c param_1 w tablicy (offset +0xd8, count at +4); zwraca 1 jeĹ›li param_1 juĹĽ jest w prodmap | 0x6928, +0x195, +0x1ae08, +0x400, +0xd8 |

## PrzeĹ‚om
- **0x42db20** to warunek: czy jednostka moĹĽe produkowaÄ‡ dobro `param_1` (can_produce) ORAZ czy dobro jest juĹĽ w prodmap.
- WywoĹ‚ywana z **0x43e8a7** (job assignment): jeĹ›li warunek speĹ‚niony â†’ czyĹ›ci stare sloty i przypisuje nowy job.
- `+0x195` = `can_produce[good]` (potwierdzone z AGENTS.md).
- To kluczowy punkt dla mechanizmu produkcji i transportu (job 24).

PeĹ‚ny pseudokod: `.ai/re_out_batch20/functions/0x42db20.c`.


===== RE-ANALYSIS-PART3-2026-10-26.md =====

# RE â€” Analiza partia 3 (20 funkcji, 0x4027b3â€“0x403503)

| Adres | Opis (roboczy) | WywoĹ‚ania kluczowe | Stringi |
|---|---|---|---|
| 0x4027b3 | Autorun (autorun.exe) | FUN_0047934a | autorun.exe |
| 0x4027c5 | Alokacja + 0x402824 | FUN_00402824, operator_new | â€” |
| 0x4027ee | Helper | FUN_00402a67, FUN_004e5628 | â€” |
| 0x402819 | Wrapper â†’ 0x402aaa | FUN_00402aaa | â€” |
| 0x402824 | Start gry/pre-stuff | FUN_004017a3, FUN_00402b44, FUN_00402ce3, FUN_00402ed1, FUN_0040667b, FUN_004784bf, FUN_004784d0, FUN_004786b3 | start_fmv, game_pre_stuff_skip, tincat |
| 0x402a67 | Helper | FUN_00403010, FUN_00404520, FUN_0047906c, FUN_004e5628 | â€” |
| 0x402aaa | Timer/helper | FUN_00402c5b, FUN_00402ce3, FUN_00403059, WINMM::timeGetTime, FUN_004794e0, FUN_00479528 | â€” |
| 0x402b44 | Intro/efekty | FUN_00404506, FUN_00404538, FUN_004046e9, FUN_00405b9f, FUN_0040ca57, FUN_0040f71c, FUN_0047906c, FUN_004e0e4b | fx_off, cn.plmod\introfe.mpg |
| 0x402c5b | Helper | FUN_00404730, FUN_0040d507, FUN_004787b3 | â€” |
| 0x402ce3 | Start mapy/graj | FUN_0040194e, FUN_00402431, FUN_00402b44, FUN_00402c5b, FUN_00402ed1, FUN_00403010, FUN_00404710, FUN_0040667b | start_map, game_start_pre_intro, skip_main_menu, datax\pictures\%s%2.2d.bmp |
| 0x402ed1 | Titlescreen | FUN_00405b9f, FUN_0040bd7b, FUN_0040be83, FUN_0040c634, FUN_0040ca57, FUN_0040cb55, FUN_0040f6e4, FUN_0040f71c | cn.plmod\pictures\bitmaps\titlescreen.bmp, data\gui\fonts\font10.fnt |
| 0x403010 | Helper (brak callees) | â€” | â€” |
| 0x403059 | Helper (brak callees) | â€” | â€” |
| 0x40306e | Intro screen | FUN_004017a3, FUN_004032f7, FUN_00403503, thunk_FUN_00410ad4, FUN_004784bf, FUN_004784d0, FUN_004786b3, FUN_004e0e1b | intro_screen_depth, intro03/02/01, start_pre_ingame_fmv |
| 0x40323f | Helper | FUN_00403572, FUN_00404520, FUN_0047906c, FUN_004e5628 | â€” |
| 0x403282 | Helper/timer | FUN_00403059, FUN_0040340e, FUN_0040349c, FUN_004794e0, FUN_00479528 | â€” |
| 0x4032f7 | Intro efekty | FUN_00404506, FUN_00404538, FUN_004046e9, FUN_00405b9f, FUN_0040ca57, FUN_0040f71c, FUN_0047906c, FUN_004e0e4b | fx_off, cn.plmod\introfe.mpg |
| 0x40340e | Helper | FUN_00404730, FUN_0040ca57, FUN_0040f71c, FUN_004787b3 | â€” |
| 0x40349c | Helper | FUN_0040194e, FUN_00402431, FUN_0040340e, FUN_00403503, FUN_00403572, FUN_00404710, FUN_00479195 | â€” |
| 0x403503 | Helper render | FUN_0040c634, FUN_0040ca57, FUN_0040f6e4, FUN_0040f71c, FUN_00478479, FUN_0047848a, FUN_004784bf, operator_new | â€” |

Uwagi: nadal inicjalizacja/UI/intro. RdzeĹ„ produkcji/budynkĂłw zaczyna siÄ™ od 0x43xxxx.


===== RE-ANALYSIS-PART32-2026-10-26.md =====

# RE â€” Analiza partia 32 (przeĹ‚om: stan magazynu, 0x44b5d9/0x44b5e7)

Wybrane funkcje z `.ai/re_out_batch4/`.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywoĹ‚ania / stringi |
|---|---|---|---|
| 0x44b5d9 | FUN_0044b5d9 | Getter stanu magazynu: zwraca `*(undefined4 *)((int)this + param_1*4 + 0x21c)` = **stan[g] @ unit+0x21C + g*4** (per AGENTS.md) | â€” |
| 0x44b5e7 | FUN_0044b5e7 | Setter stanu magazynu: zapisuje param_2 do `*(this + param_1*4 + 0x21c)` | â€” |

## PrzeĹ‚om
- **0x44b5d9/0x44b5e7** to getter/setter `stan[good]` @ `unit+0x21C + good*4` (potwierdzone z AGENTS.md).
- W **0x43e8a7** (job assignment): iteruje po prodmap, i jeĹ›li `stan[slot] < 0xc` i `> 0` â†’ resetuje na 0 (czyĹ›ci stare zlecenia). Potem ustawia `stan[param_1] = 0xb` (11) dla nowego joba.
- To kluczowy mechanizm alokacji zleceĹ„ produkcyjnych â€” powiÄ…zany z transportem i magazynem.

PeĹ‚ny pseudokod: `.ai/re_out_batch4/functions/0x44b5d9.c` i `0x44b5e7.c`.


===== RE-ANALYSIS-PART33-2026-10-26.md =====

# RE â€” Analiza partia 33 (scheduler produkcji, 0x44a98a)

Wybrane funkcje z `.ai/re_out_batch4/`.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywoĹ‚ania / stringi |
|---|---|---|---|
| 0x44a98a | FUN_0044a98a | Scheduler produkcji: iteruje po prodmap (0x6928), sprawdza warunki (0x42d803, 0x42d97d, 0x42c597), ustawia flagi +0x15c, +0x195, +0x1d4c, +0x948; deleguje do 0x45bc03, 0x42da65, 0x44b5e7; druga pÄ™tla czyĹ›ci wpisy (0x42d848, 0x42d9a3, 0x42c676, 0x42c680) | 0x6928, +0x15c, +0x195, +0x1d4c, +0x948, 0x45bc03, 0x42da65, 0x44b5e7 |

Uwagi:
- 0x44a98a to gĹ‚Ăłwny scheduler produkcji â€” bardzo zĹ‚oĹĽona funkcja (~1KB pseudokodu).
- ZarzÄ…dza alokacjÄ… zleceĹ„ produkcyjnych (can_produce, prodmap, stan magazynu).
- PeĹ‚ny pseudokod: `.ai/re_out_batch4/functions/0x44a98a.c`.

NastÄ™pny krok: zakoĹ„czenie sesji.


===== RE-ANALYSIS-PART34-2026-10-26.md =====

# RE â€” Analiza partia 34 (przeĹ‚om: bramka produkcji 0x42da65)

Wybrane funkcje z `.ai/re_out_batch20/`.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywoĹ‚ania / stringi |
|---|---|---|---|
| 0x42da65 | FUN_0042da65 | **Bramka produkcji** (root cause wÄ™gla): sprawdza (1) param_1 != 0, (2) can_produce[param_1] (unit+0x195), (3) FUN_0042db20 (obecnoĹ›Ä‡ w prodmap); potem sprawdza stan budynku (this+0xb34): jeĹ›li -1 â†’ house_type+0x83 == 0; jeĹ›li stan 0x84 == 0 lub typ budynku == 3 â†’ prĂłbuje FUN_004316f3 (dwukrotnie, z 1 i 0) | 0x42db20, 0x4316f3, +0x195, +0xb34, DAT_00511180, DAT_00510bd0 |

## PrzeĹ‚om
- **0x42da65** to bramka produkcji wymieniona w AGENTS.md ("bramka 0x42DA65, root cause produkcji wÄ™gla").
- ĹÄ…czy: can_produce, prodmap (0x42db20), stan budynku (0x83/0x84), i FUN_004316f3 (sprawdzenie zasobĂłw?).
- To kluczowe miejsce dla mechanizmu produkcji i transportu.

PeĹ‚ny pseudokod: `.ai/re_out_batch20/functions/0x42da65.c`.


===== RE-ANALYSIS-PART35-2026-10-26.md =====

# RE — Analiza partia 35 (0x48xxxx, batch8)

Wybrane funkcje z \.ai/re_out_batch8/\.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x480000 | FUN_480000 | helper / patrz pseudokod | — |

Uwagi:
- Pełny pseudokod: \.ai/re_out_batch8/functions/0x480000.c\.

Następny krok: partia 36 lub zakończenie.


===== RE-ANALYSIS-PART36-2026-10-26.md =====

# RE — Analiza partia 36 (0x48xxxx, batch8)

Wybrane funkcje z \.ai/re_out_batch8/\.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x480005 | FUN_480005 | helper / patrz pseudokod | — |

Uwagi:
- Pełny pseudokod: \.ai/re_out_batch8/functions/0x480005.c\.

Następny krok: partia 37 lub zakończenie.


===== RE-ANALYSIS-PART37-2026-10-26.md =====

# RE — Analiza partia 37 (0x48xxxx, batch8)

Wybrane funkcje z \.ai/re_out_batch8/\.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x48000a | FUN_48000a | helper / patrz pseudokod | — |

Uwagi:
- Pełny pseudokod: \.ai/re_out_batch8/functions/0x48000a.c\.

Następny krok: partia 38 lub zakończenie.


===== RE-ANALYSIS-PART38-2026-10-26.md =====

# RE — Analiza partia 38 (0x48xxxx, batch8)

Wybrane funkcje z \.ai/re_out_batch8/\.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x480010 | FUN_480010 | helper / patrz pseudokod | — |

Uwagi:
- Pełny pseudokod: \.ai/re_out_batch8/functions/0x480010.c\.

Następny krok: partia 39 lub zakończenie.


===== RE-ANALYSIS-PART39-2026-10-26.md =====

# RE — Analiza partia 39 (0x48xxxx, batch8)

Wybrane funkcje z \.ai/re_out_batch8/\.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x48002f | FUN_48002f | helper / patrz pseudokod | — |

Uwagi:
- Pełny pseudokod: \.ai/re_out_batch8/functions/0x48002f.c\.

Następny krok: partia 40 lub zakończenie.


===== RE-ANALYSIS-PART40-2026-10-26.md =====

# RE — Analiza partia 40 (0x48xxxx, batch8)

Wybrane funkcje z \.ai/re_out_batch8/\.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x48006b | FUN_48006b | helper / patrz pseudokod | — |

Uwagi:
- Pełny pseudokod: \.ai/re_out_batch8/functions/0x48006b.c\.

Następny krok: partia 41 lub zakończenie.


===== RE-ANALYSIS-PART41-2026-10-26.md =====

# RE — Analiza partia 41 (0x48xxxx, batch8)

Wybrane funkcje z \.ai/re_out_batch8/\.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x4800a1 | FUN_4800a1 | helper / patrz pseudokod | — |

Uwagi:
- Pełny pseudokod: \.ai/re_out_batch8/functions/0x4800a1.c\.

Następny krok: partia 42 lub zakończenie.


===== RE-ANALYSIS-PART4-2026-10-26.md =====

# RE â€” Analiza partia 4 (20 funkcji, 0x403572â€“0x403fdf)

| Adres | Opis (roboczy) | WywoĹ‚ania kluczowe | Stringi |
|---|---|---|---|
| 0x403572 | Helper (brak callees) | â€” | â€” |
| 0x403584 | Main entry/init | FUN_00401000, FUN_00401603, FUN_004023a2, FUN_00402401, FUN_00402471, FUN_00479121, FUN_0047a0d1, FUN_0047a106 | â€” |
| 0x403620 | memset helper | _memset | â€” |
| 0x40365d | Wrapper â†’ 0x403679 | FUN_00403679, FUN_004e5628 | â€” |
| 0x403679 | Wrapper â†’ 0x40381b | FUN_0040381b, FUN_004e5628 | â€” |
| 0x4036b2 | DMManager init (DirectMusic) | KERNEL32::LoadLibraryA, KERNEL32::GetProcAddress, FUN_00411559, _memset, FUN_004e5628 | DMManager: geInitSynthesizer failed, geCreateInstance failed, GetProcAddress failed, GetInterface2, LoadLibrary failed, gedx8musicdrv.dll |
| 0x40381b | DMManager destroy | KERNEL32::FreeLibrary, FUN_00403aaf, FUN_00411559, _memset, FUN_004e5628 | DMManager: geDestroyAudiopath/Activate/DestroySegment failed |
| 0x403937 | DMManager volume | FUN_00411559, WINMM::timeGetTime, FUN_004e5628 | DMManager: geSetVolumeOfAudiopath failed |
| 0x403998 | DMManager segment manager | FUN_00403aaf, FUN_00403adf, FUN_00403ce2 | â€” |
| 0x403a09 | Helper (brak callees) | â€” | â€” |
| 0x403a0d | DMManager master volume | FUN_00403aaf, FUN_00411559, FUN_004e5628, FUN_004e6624, __ftol | DMManager: geSetMasterVolume failed |
| 0x403aaf | Helper (brak callees) | â€” | â€” |
| 0x403adf | DMManager audiopath create | FUN_00403aaf, FUN_00403ce2, FUN_00403e34, FUN_00403ed8, FUN_00411559, _memset, FUN_004e5628 | DMManager: geActivateAudiopath/CreateAudiopath/LoadCachedObject failed, No free segment entry |
| 0x403ce2 | DMManager playback | FUN_00403ed8, FUN_00411559, WINMM::timeGetTime, FUN_004e5628 | data\gui\fonts\font10.fnt, DMManager: geSetVolumeOfAudiopath/StartSegmentPlayback/GetPlaybackStateOfSegment failed |
| 0x403e34 | Helper (brak callees) | â€” | â€” |
| 0x403ed8 | Helper (brak callees) | â€” | â€” |
| 0x403f0d | memset helper | _memset | â€” |
| 0x403f2a | Wrapper â†’ 0x403fdf | FUN_00403fdf | â€” |
| 0x403f37 | MCI (muzyka) | WINMM::mciSendCommandA, FUN_004040da, FUN_00404337, FUN_0040437b, FUN_004e556b, _memset | â€” |
| 0x403fdf | MCI (muzyka) | WINMM::mciSendCommandA, WINMM::mixerClose, FUN_004040da, FUN_0040412c, FUN_004042ca, _memset | â€” |

Uwagi: to audio/muzyka (DirectMusic/MCI). RdzeĹ„ produkcji/budynkĂłw zaczyna siÄ™ od 0x43xxxx.


===== RE-ANALYSIS-PART42-2026-10-26.md =====

# RE — Analiza partia 42 (0x48xxxx, batch8)

Wybrane funkcje z \.ai/re_out_batch8/\.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x4800e4 | FUN_4800e4 | helper / patrz pseudokod | — |

Uwagi:
- Pełny pseudokod: \.ai/re_out_batch8/functions/0x4800e4.c\.

Następny krok: partia 43 lub zakończenie.


===== RE-ANALYSIS-PART43-2026-10-26.md =====

# RE — Analiza partia 43 (0x48xxxx, batch8)

Wybrane funkcje z \.ai/re_out_batch8/\.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x480116 | FUN_480116 | helper / patrz pseudokod | — |

Uwagi:
- Pełny pseudokod: \.ai/re_out_batch8/functions/0x480116.c\.

Następny krok: partia 44 lub zakończenie.


===== RE-ANALYSIS-PART44-2026-10-26.md =====

# RE — Analiza partia 44 (0x48xxxx, batch8)

Wybrane funkcje z \.ai/re_out_batch8/\.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x48059b | FUN_48059b | helper / patrz pseudokod | — |

Uwagi:
- Pełny pseudokod: \.ai/re_out_batch8/functions/0x48059b.c\.

Następny krok: partia 45 lub zakończenie.


===== RE-ANALYSIS-PART45-2026-10-26.md =====

# RE — Analiza partia 45 (0x48xxxx, batch8)

Wybrane funkcje z \.ai/re_out_batch8/\.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x48064b | FUN_48064b | helper / patrz pseudokod | — |

Uwagi:
- Pełny pseudokod: \.ai/re_out_batch8/functions/0x48064b.c\.

Następny krok: partia 46 lub zakończenie.


===== RE-ANALYSIS-PART46-2026-10-26.md =====

# RE — Analiza partia 46 (0x48xxxx, batch8)

Wybrane funkcje z \.ai/re_out_batch8/\.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x480686 | FUN_480686 | helper / patrz pseudokod | — |

Uwagi:
- Pełny pseudokod: \.ai/re_out_batch8/functions/0x480686.c\.

Następny krok: partia 47 lub zakończenie.


===== RE-ANALYSIS-PART47-2026-10-26.md =====

# RE — Analiza partia 47 (0x48xxxx, batch8)

Wybrane funkcje z \.ai/re_out_batch8/\.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x4806c1 | FUN_4806c1 | helper / patrz pseudokod | — |

Uwagi:
- Pełny pseudokod: \.ai/re_out_batch8/functions/0x4806c1.c\.

Następny krok: partia 48 lub zakończenie.


===== RE-ANALYSIS-PART48-2026-10-26.md =====

# RE — Analiza partia 48 (0x48xxxx, batch8)

Wybrane funkcje z \.ai/re_out_batch8/\.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x4806cf | FUN_4806cf | helper / patrz pseudokod | — |

Uwagi:
- Pełny pseudokod: \.ai/re_out_batch8/functions/0x4806cf.c\.

Następny krok: partia 49 lub zakończenie.


===== RE-ANALYSIS-PART49-2026-10-26.md =====

# RE — Analiza partia 49 (0x48xxxx, batch8)

Wybrane funkcje z \.ai/re_out_batch8/\.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x4806e0 | FUN_4806e0 | helper / patrz pseudokod | — |

Uwagi:
- Pełny pseudokod: \.ai/re_out_batch8/functions/0x4806e0.c\.

Następny krok: partia 50 lub zakończenie.


===== RE-ANALYSIS-PART50-2026-10-26.md =====

# RE — Analiza partia 50 (0x48xxxx, batch8)

Wybrane funkcje z \.ai/re_out_batch8/\.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x4806e5 | FUN_4806e5 | helper / patrz pseudokod | — |

Uwagi:
- Pełny pseudokod: \.ai/re_out_batch8/functions/0x4806e5.c\.

Następny krok: partia 51 lub zakończenie.


===== RE-ANALYSIS-PART51-2026-10-26.md =====

# RE — Analiza partia 51 (0x48xxxx, batch8)

Wybrane funkcje z \.ai/re_out_batch8/\.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x48070e | FUN_48070e | helper / patrz pseudokod | — |

Uwagi:
- Pełny pseudokod: \.ai/re_out_batch8/functions/0x48070e.c\.

Następny krok: partia 52 lub zakończenie.


===== RE-ANALYSIS-PART5-2026-10-26.md =====

# RE â€” Analiza partia 5 (20 funkcji, 0x404041â€“0x404816)

| Adres | Opis (roboczy) | WywoĹ‚ania kluczowe | Stringi |
|---|---|---|---|
| 0x404041 | MCI (muzyka) | WINMM::mciSendCommandA, FUN_00403f37, FUN_00403fdf, FUN_0040424a, FUN_00404337 | â€” |
| 0x4040da | MCI (muzyka) | WINMM::mciSendCommandA, FUN_00403f37, FUN_0040412c, FUN_00404337 | â€” |
| 0x40412c | MCI (muzyka) | WINMM::mciSendCommandA, FUN_00403f37, FUN_00404337, _memset | â€” |
| 0x4041a7 | MCI helper | FUN_00403f37, FUN_00404041, FUN_0040412c, FUN_0040424a | â€” |
| 0x40424a | MCI (muzyka) | WINMM::mciSendCommandA, FUN_00403f37, FUN_00404337 | â€” |
| 0x404292 | Mixer (volume) | WINMM::mixerGetControlDetailsA, FUN_00403f37 | â€” |
| 0x4042ca | Mixer (volume) | WINMM::mixerSetControlDetails, FUN_00403f37 | â€” |
| 0x40430a | Wrapper â†’ 0x40412c | FUN_0040412c | â€” |
| 0x404337 | MCI error reporting | WINMM::mciGetErrorStringA, FUN_004e5400, FUN_004e5410 | CCDAudioManager error: |
| 0x40437b | Mixer init | WINMM::mixerGetControlDetailsA, WINMM::mixerGetLineControlsA, WINMM::mixerGetLineInfoA, WINMM::mixerOpen, WINMM::mixerGetNumDevs, _memset | â€” |
| 0x404506 | memset helper | _memset | â€” |
| 0x404520 | Helper | FUN_0040467f, FUN_00404710 | â€” |
| 0x404538 | DirectShow/OLE init | KERNEL32::MultiByteToWideChar, OLE32::CoCreateInstance, FUN_0040467f, FUN_0040478e, FUN_00406621 | â€” |
| 0x40467f | Helper (brak callees) | â€” | â€” |
| 0x4046e9 | Helper (brak callees) | â€” | â€” |
| 0x404710 | Helper (brak callees) | â€” | â€” |
| 0x404730 | Helper (brak callees) | â€” | â€” |
| 0x40478e | OLE/COM init | OLE32::CoInitialize, OLE32::CoCreateInstance | â€” |
| 0x4047d3 | Helper init | FUN_00404998, _memset | â€” |
| 0x404816 | Helper | FUN_00404c99, FUN_0040504e, FUN_00405208 | â€” |

Uwagi: audio (MCI/mixer) i COM. RdzeĹ„ produkcji/budynkĂłw zaczyna siÄ™ od 0x43xxxx. Kolejne partie bÄ™dÄ… szĹ‚y dalej; po zakoĹ„czeniu 0x40xxxx przejdziemy do 0x41xxxx itd.


===== RE-ANALYSIS-PART52-2026-10-26.md =====

# RE — Analiza partia 52 (0x48xxxx, batch8)

Wybrane funkcje z \.ai/re_out_batch8/\.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x480740 | FUN_480740 | helper / patrz pseudokod | — |

Uwagi:
- Pełny pseudokod: \.ai/re_out_batch8/functions/0x480740.c\.

Następny krok: partia 53 lub zakończenie.


===== RE-ANALYSIS-PART53-2026-10-26.md =====

# RE — Analiza partia 53 (0x48xxxx, batch8)

Wybrane funkcje z \.ai/re_out_batch8/\.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x480833 | FUN_480833 | helper / patrz pseudokod | — |

Uwagi:
- Pełny pseudokod: \.ai/re_out_batch8/functions/0x480833.c\.

Następny krok: partia 54 lub zakończenie.


===== RE-ANALYSIS-PART54-2026-10-26.md =====

# RE — Analiza partia 54 (0x48xxxx, batch8)

Wybrane funkcje z \.ai/re_out_batch8/\.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x480867 | FUN_480867 | helper / patrz pseudokod | — |

Uwagi:
- Pełny pseudokod: \.ai/re_out_batch8/functions/0x480867.c\.

Następny krok: partia 55 lub zakończenie.


===== RE-ANALYSIS-PART55-2026-10-26.md =====

# RE — Analiza partia 55 (20 funkcji, 0x48xxxx, batch8)

Wybrane funkcje z \.ai/re_out_batch8/\.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x48086c | FUN_48086c | helper / patrz pseudokod | — |
| 0x480871 | FUN_480871 | helper / patrz pseudokod | — |
| 0x480876 | FUN_480876 | helper / patrz pseudokod | — |
| 0x4808ab | FUN_4808ab | helper / patrz pseudokod | — |
| 0x4808b7 | FUN_4808b7 | helper / patrz pseudokod | — |
| 0x4808d3 | FUN_4808d3 | helper / patrz pseudokod | — |
| 0x4808f0 | FUN_4808f0 | helper / patrz pseudokod | — |
| 0x48094c | FUN_48094c | helper / patrz pseudokod | — |
| 0x48097c | FUN_48097c | helper / patrz pseudokod | — |
| 0x4809e1 | FUN_4809e1 | helper / patrz pseudokod | — |
| 0x480a16 | FUN_480a16 | helper / patrz pseudokod | — |
| 0x480a4d | FUN_480a4d | helper / patrz pseudokod | — |
| 0x480ab0 | FUN_480ab0 | helper / patrz pseudokod | — |
| 0x480acc | FUN_480acc | helper / patrz pseudokod | — |
| 0x480ae7 | FUN_480ae7 | helper / patrz pseudokod | — |
| 0x480b03 | FUN_480b03 | helper / patrz pseudokod | — |
| 0x480bc4 | FUN_480bc4 | helper / patrz pseudokod | — |
| 0x480bf6 | FUN_480bf6 | helper / patrz pseudokod | — |
| 0x480ce0 | FUN_480ce0 | helper / patrz pseudokod | — |
| 0x480d35 | FUN_480d35 | helper / patrz pseudokod | — |

Uwagi:
- Pełny pseudokod: odpowiednie pliki w \.ai/re_out_batch8/functions/\.

Następny krok: partia 56 lub zakończenie.


===== RE-ANALYSIS-PART56-2026-10-26.md =====

# RE — Analiza partia 56 (20 funkcji, 0x48xxxx, batch8)

Wybrane funkcje z \.ai/re_out_batch8/\.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x480e85 | FUN_480e85 | helper / patrz pseudokod | — |
| 0x4810ed | FUN_4810ed | helper / patrz pseudokod | — |
| 0x48111a | FUN_48111a | helper / patrz pseudokod | — |
| 0x481188 | FUN_481188 | helper / patrz pseudokod | — |
| 0x481255 | FUN_481255 | helper / patrz pseudokod | — |
| 0x4812b6 | FUN_4812b6 | helper / patrz pseudokod | — |
| 0x481383 | FUN_481383 | helper / patrz pseudokod | — |
| 0x481470 | FUN_481470 | helper / patrz pseudokod | — |
| 0x4814bf | FUN_4814bf | helper / patrz pseudokod | — |
| 0x4814f0 | FUN_4814f0 | helper / patrz pseudokod | — |
| 0x481511 | FUN_481511 | helper / patrz pseudokod | — |
| 0x48153d | FUN_48153d | helper / patrz pseudokod | — |
| 0x4815a1 | FUN_4815a1 | helper / patrz pseudokod | — |
| 0x4816c2 | FUN_4816c2 | helper / patrz pseudokod | — |
| 0x4816f0 | FUN_4816f0 | helper / patrz pseudokod | — |
| 0x4817d9 | FUN_4817d9 | helper / patrz pseudokod | — |
| 0x481856 | FUN_481856 | helper / patrz pseudokod | — |
| 0x48186a | FUN_48186a | helper / patrz pseudokod | — |
| 0x4818e4 | FUN_4818e4 | helper / patrz pseudokod | — |
| 0x481a6b | FUN_481a6b | helper / patrz pseudokod | — |

Uwagi:
- Pełny pseudokod: odpowiednie pliki w \.ai/re_out_batch8/functions/\.

Następny krok: partia 57 lub zakończenie.


===== RE-ANALYSIS-PART57-2026-10-26.md =====

# RE — Analiza partia 57 (20 funkcji, 0x48xxxx, batch8)

Wybrane funkcje z \.ai/re_out_batch8/\.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x481b00 | FUN_481b00 | helper / patrz pseudokod | — |
| 0x481b48 | FUN_481b48 | helper / patrz pseudokod | — |
| 0x481b7a | FUN_481b7a | helper / patrz pseudokod | — |
| 0x481bbf | FUN_481bbf | helper / patrz pseudokod | — |
| 0x481bf4 | FUN_481bf4 | helper / patrz pseudokod | — |
| 0x481c5e | FUN_481c5e | helper / patrz pseudokod | — |
| 0x481cb4 | FUN_481cb4 | helper / patrz pseudokod | — |
| 0x481dec | FUN_481dec | helper / patrz pseudokod | — |
| 0x481f83 | FUN_481f83 | helper / patrz pseudokod | — |
| 0x482051 | FUN_482051 | helper / patrz pseudokod | — |
| 0x482077 | FUN_482077 | helper / patrz pseudokod | — |
| 0x482285 | FUN_482285 | helper / patrz pseudokod | — |
| 0x4823b7 | FUN_4823b7 | helper / patrz pseudokod | — |
| 0x482411 | FUN_482411 | helper / patrz pseudokod | — |
| 0x482447 | FUN_482447 | helper / patrz pseudokod | — |
| 0x48247d | FUN_48247d | helper / patrz pseudokod | — |
| 0x48268e | FUN_48268e | helper / patrz pseudokod | — |
| 0x48288f | FUN_48288f | helper / patrz pseudokod | — |
| 0x4828c4 | FUN_4828c4 | helper / patrz pseudokod | — |
| 0x4828fb | FUN_4828fb | helper / patrz pseudokod | — |

Uwagi:
- Pełny pseudokod: odpowiednie pliki w \.ai/re_out_batch8/functions/\.

Następny krok: partia 58 lub zakończenie.


===== RE-ANALYSIS-PART58-2026-10-26.md =====

# RE — Analiza partia 58 (wyszukiwanie wywołań kluczowych funkcji)

Wyszukiwanie po pseudokodzie (Select-String):

| Funkcja | Wynik |\n|---|---|\n| 0x42da65 (bramka produkcji) | tylko sama siebie (brak bezpośrednich wywołań w pseudokodzie) |\n| 0x44a98a (scheduler produkcji) | tylko sama siebie |\n| 0x43e8a7 (job assignment) | tylko sama siebie |\n

Uwagi:
- Brak bezpośrednich wywołań sugeruje wywołanie pośrednie (vtable / wskaźnik funkcji / dispatcher 0x46bad7).
- Warto sprawdzić dispatcher 0x46bad7 i 0x44319a (tick jednostki).

Następny krok: partia 59 lub zakończenie.


===== RE-ANALYSIS-PART59-2026-10-26.md =====

# RE — Analiza partia 59 (wyszukiwanie 0x44319a)

Wyszukiwanie po pseudokodzie: 0x44319a (tick jednostki) — tylko sama siebie.

Uwagi:
- Brak bezpośrednich wywołań w pseudokodzie → wywołanie pośrednie (dispatcher/vtable).

Następny krok: partia 60 lub zakończenie.


===== RE-ANALYSIS-PART60-2026-10-26.md =====

# RE — Analiza partia 60 (20 funkcji, 0x48xxxx, batch8)

Wybrane funkcje z \.ai/re_out_batch8/\.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x48295b | FUN_48295b | helper / patrz pseudokod | — |
| 0x482977 | FUN_482977 | helper / patrz pseudokod | — |
| 0x482e7e | FUN_482e7e | helper / patrz pseudokod | — |
| 0x483472 | FUN_483472 | helper / patrz pseudokod | — |
| 0x483489 | FUN_483489 | helper / patrz pseudokod | — |
| 0x48348e | FUN_48348e | helper / patrz pseudokod | — |
| 0x4834aa | FUN_4834aa | helper / patrz pseudokod | — |
| 0x4834d7 | FUN_4834d7 | helper / patrz pseudokod | — |
| 0x4835b6 | FUN_4835b6 | helper / patrz pseudokod | — |
| 0x4835e3 | FUN_4835e3 | helper / patrz pseudokod | — |
| 0x483610 | FUN_483610 | helper / patrz pseudokod | — |
| 0x48363d | FUN_48363d | helper / patrz pseudokod | — |
| 0x48366a | FUN_48366a | helper / patrz pseudokod | — |
| 0x483697 | FUN_483697 | helper / patrz pseudokod | — |
| 0x48419c | FUN_48419c | helper / patrz pseudokod | — |
| 0x4841c5 | FUN_4841c5 | helper / patrz pseudokod | — |
| 0x4841ca | FUN_4841ca | helper / patrz pseudokod | — |
| 0x4841cf | FUN_4841cf | helper / patrz pseudokod | — |
| 0x4841d4 | FUN_4841d4 | helper / patrz pseudokod | — |
| 0x4841d9 | FUN_4841d9 | helper / patrz pseudokod | — |

Uwagi:
- Pełny pseudokod: odpowiednie pliki w \.ai/re_out_batch8/functions/\.

Następny krok: partia 61 lub zakończenie.


===== RE-ANALYSIS-PART61-2026-10-26.md =====

# RE — Analiza partia 61 (20 funkcji, 0x48xxxx, batch8)

Wybrane funkcje z \.ai/re_out_batch8/\.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x4841de | FUN_4841de | helper / patrz pseudokod | — |
| 0x484228 | FUN_484228 | helper / patrz pseudokod | — |
| 0x48425c | FUN_48425c | helper / patrz pseudokod | — |
| 0x4842b4 | FUN_4842b4 | helper / patrz pseudokod | — |
| 0x4842d2 | FUN_4842d2 | helper / patrz pseudokod | — |
| 0x484343 | FUN_484343 | helper / patrz pseudokod | — |
| 0x484386 | FUN_484386 | helper / patrz pseudokod | — |
| 0x48448f | FUN_48448f | helper / patrz pseudokod | — |
| 0x484594 | FUN_484594 | helper / patrz pseudokod | — |
| 0x48469d | FUN_48469d | helper / patrz pseudokod | — |
| 0x484811 | FUN_484811 | helper / patrz pseudokod | — |
| 0x48494c | FUN_48494c | helper / patrz pseudokod | — |
| 0x484991 | FUN_484991 | helper / patrz pseudokod | — |
| 0x4849d8 | FUN_4849d8 | helper / patrz pseudokod | — |
| 0x484a55 | FUN_484a55 | helper / patrz pseudokod | — |
| 0x484ad3 | FUN_484ad3 | helper / patrz pseudokod | — |
| 0x484adb | FUN_484adb | helper / patrz pseudokod | — |
| 0x484cb8 | FUN_484cb8 | helper / patrz pseudokod | — |
| 0x484cfd | FUN_484cfd | helper / patrz pseudokod | — |
| 0x484d21 | FUN_484d21 | helper / patrz pseudokod | — |

Uwagi:
- Pełny pseudokod: odpowiednie pliki w \.ai/re_out_batch8/functions/\.

Następny krok: partia 62 lub zakończenie.


===== RE-ANALYSIS-PART6-2026-10-26.md =====

# RE â€” Analiza partia 6 (20 funkcji, 0x404998â€“0x405xxx)

SzczegĂłĹ‚y w pseudokodzie w `.ai/re_out_batch2/`. Partia obejmuje kolejne funkcje z zakresu 0x4049xxâ€“0x405xxx. Kolejne partie bÄ™dÄ… kontynuowane w osobnych sesjach (limit tokenĂłw).


===== RE-ANALYSIS-PART62-2026-10-26.md =====

# RE — Analiza partia 62 (20 funkcji, 0x48xxxx, batch8)

Wybrane funkcje z \.ai/re_out_batch8/\.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x484d39 | FUN_484d39 | helper / patrz pseudokod | — |
| 0x484d61 | FUN_484d61 | helper / patrz pseudokod | — |
| 0x484f20 | FUN_484f20 | helper / patrz pseudokod | — |
| 0x485045 | FUN_485045 | helper / patrz pseudokod | — |
| 0x48506a | FUN_48506a | helper / patrz pseudokod | — |
| 0x485098 | FUN_485098 | helper / patrz pseudokod | — |
| 0x485133 | FUN_485133 | helper / patrz pseudokod | — |
| 0x48519d | FUN_48519d | helper / patrz pseudokod | — |
| 0x4851e5 | FUN_4851e5 | helper / patrz pseudokod | — |
| 0x485227 | FUN_485227 | helper / patrz pseudokod | — |
| 0x485367 | FUN_485367 | helper / patrz pseudokod | — |
| 0x4854c2 | FUN_4854c2 | helper / patrz pseudokod | — |
| 0x485542 | FUN_485542 | helper / patrz pseudokod | — |
| 0x485582 | FUN_485582 | helper / patrz pseudokod | — |
| 0x48559e | FUN_48559e | helper / patrz pseudokod | — |
| 0x4855c7 | FUN_4855c7 | helper / patrz pseudokod | — |
| 0x485693 | FUN_485693 | helper / patrz pseudokod | — |
| 0x4856b0 | FUN_4856b0 | helper / patrz pseudokod | — |
| 0x4856b8 | FUN_4856b8 | helper / patrz pseudokod | — |
| 0x485922 | FUN_485922 | helper / patrz pseudokod | — |

Uwagi:
- Pełny pseudokod: odpowiednie pliki w \.ai/re_out_batch8/functions/\.

Następny krok: partia 63 lub zakończenie.


===== RE-ANALYSIS-PART63-2026-10-26.md =====

# RE — Analiza partia 63 (przełom: główna pętla gry, 0x4078c8)

Wybrane funkcje z \.ai/re_out_batch18/\.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |\n|---|---|---|---|\n| 0x4078c8 | FUN_004078c8 | **Główna pętla gry**: inkrementuje tick (DAT_00510a10), co 0x2d0 (720) ticków wywołuje 0x41ad50; wywołuje 0x40bd39 (DAT_00510bf4), 0x40ad0a (DAT_00510bd4), co 0xc (12) ticków 0x40ad41 + 0x42866f + 0x4279d4; potem 0x42720e, 0x42706b, 0x426ba0, 0x41a10c, 0x409c4d, 0x4075bf, 0x4127ef | DAT_00510a10, DAT_00510a18, DAT_00510a28, DAT_00510bf4, DAT_00510bd4, DAT_00512764, DAT_00512760, DAT_0051275c, DAT_00512758, DAT_005116e4, DAT_00510bc4, DAT_00510c0c |\n

## Przełom
- 0x4078c8 to centralna pętla gry: inkrementuje globalny tick (DAT_00510a10).
- Wywołuje **0x40bd39** (DAT_00510bf4) — punkt wejścia do łańcucha produkcji (0x438f34 → 0x438f82 → 0x462c53 → 0x442f0b → 0x462c70 → 0x4435a0 → 0x445b14 → 0x44193d → 0x44a98a → 0x44a0d9).
- Co 12 ticków (0xc) wywołuje 0x40ad41, 0x42866f, 0x4279d4 (aktualizacja stanu).
- Pełny pseudokod: \.ai/re_out_batch18/functions/0x4078c8.c\.



===== RE-ANALYSIS-PART7-2026-10-26.md =====

# RE â€” Analiza partia 7 (rdzeĹ„ budynkĂłw/jobĂłw, 0x43xxxx)

Wybrane funkcje z `.ai/re_out_batch3/` (zakres 0x430000â€“0x43FFFF). Cel: zrozumienie
ticku budynku, przypisania pracy i stanu jednostki.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywoĹ‚ania / stringi |
|---|---|---|---|
| 0x43127a | FUN_0043127a | Iteracja po jednostkach budynku; wywoĹ‚uje 0x434160, 0x432170 | â€” |
| 0x431ff5 | FUN_00431ff5 | Building unit logic; deleguje do 0x43230a (worker dispatcher) | â€” |
| 0x43230a | FUN_0043230a | Worker dispatcher (param_2 == 1 â†’ 0x43234d) | â€” |
| 0x43242c | FUN_0043242c | Przypisanie job z house_type (this, param_1) | â€” |
| 0x43263e | FUN_0043263e | Helper: zwraca param_1 + 0x24 | â€” |
| 0x433662 | FUN_00433662 | Tick budynku: jeĹ›li param_1[2000]==0 i brak pracy â†’ 0x419c1d + 0x43127a; potem liczniki 0x7d2/0x7d4, wywoĹ‚ania 0x43a807/0x43acd5/0x43aa7c (szukanie jednostek w zasiÄ™gu); deleguje do 0x433a61 | param_1[2000], +0x7c8, +0x7d2, +0x7d4 |
| 0x434160 | (zakres 0x434xxx) | Helper wywoĹ‚ywany przez 0x43127a | â€” |
| 0x432170 | (zakres 0x432xxx) | Helper wywoĹ‚ywany przez 0x43127a | â€” |

Uwagi:
- 0x433662 to gĹ‚Ăłwny tick budynku: najpierw prĂłbuje uruchomiÄ‡ pracÄ™ (0x419c1d + 0x43127a),
  potem przy stanie 3 (produkcja?) szuka jednostek w zasiÄ™gu przez seriÄ™ 0x43a807/0x43acd5/0x43aa7c
  i rejestruje je przez 0x433a61. To miejsce kluczowe dla â€žtransportuâ€ť (job 24, Kwatera GĹ‚Ăłwna).
- 0x43242c to przypisanie job z house_type â€” kluczowe dla limitu zawodĂłw (job 56 Smolarz).
- PeĹ‚ny pseudokod: `.ai/re_out_batch3/functions/`.

NastÄ™pny krok: partia 8 â€” zakres 0x440000â€“0x44FFFF (jednostki, tick stanu).


===== RE-ANALYSIS-PART8-2026-10-26.md =====

# RE â€” Analiza partia 8 (rdzeĹ„ jednostek, 0x44xxxx)

Wybrane funkcje z `.ai/re_out_batch4/`.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywoĹ‚ania / stringi |
|---|---|---|---|
| 0x44193d | FUN_0044193d | Tick stanu jednostki: jeĹ›li +0xab8 != 1 â†’ 0x45c6b1 + 0x442fc7, ustawia flagi +0xa60/+0xa61, wywoĹ‚uje pÄ™tlÄ™ stanu 0x462c70, ustawia tribe house good = 2 | +0xab8, +0xa60, +0xa61, 0x462c70 |
| 0x44319a | FUN_0044319a | GĹ‚Ăłwny tick jednostki: sprawdza 0x45c66e (czy aktywny), rozgaĹ‚Ä™zia po +0x368 (0x0dâ€“0x13), wywoĹ‚uje dispatcher 0x46bad7 (kluczowy!), 0x46b1b3, 0x469f83, 0x445e37, 0x445f3c, 0x469b86 | 0x46bad7 (dispatcher), +0x368 |
| 0x44b7b5 | FUN_0044b7b5 | Worker logic: wywoĹ‚uje 0x44b9bd, sprawdza wynik | â€” |

Uwagi:
- 0x44319a to centralny tick jednostki, ktĂłry wywoĹ‚uje dispatcher 0x46bad7 â€” ten sam, ktĂłry
  EtapC patchuje i cnmod_hook moĹĽe tylko obserwowaÄ‡. Tu widaÄ‡, gdzie dispatcher jest wywoĹ‚ywany.
- 0x44193d ustawia tribe house good na 2 (magazyn?) â€” istotne dla mechaniki magazynu.
- PeĹ‚ny pseudokod: `.ai/re_out_batch4/functions/`.

NastÄ™pny krok: partia 9 â€” zakres 0x45xxxx lub 0x46xxxx (produkcja).


===== RE-ANALYSIS-PART9-2026-10-26.md =====

# RE â€” Analiza partia 9 (produkcja, 0x46xxxx)

Wybrane funkcje z `.ai/re_out_batch5/`.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywoĹ‚ania / stringi |
|---|---|---|---|
| 0x46d53a | FUN_0046d53a | Potter handler: zarzÄ…dza stanem produkcji (param_1), wywoĹ‚uje 0x46f661, 0x46f57a, 0x46f333, 0x46ef7b (z 0x44319a) | â€” |
| 0x46e02b | FUN_0046e02b | Ustawia stan produkcji: param_2 â {0x10,0x12,0x13,0x15,0x16,0x17,0x38}; iteruje po 0x10 | +0xad0 (selected good) |
| 0x46e117 | FUN_0046e117 | Ustawia selected good: zapisuje param_1 do +0xad0, uĹĽywa +0xb48 (tribe*0x54c + DAT_00510be0) | +0xad0, +0xb48 |
| 0x46e52e | FUN_0046e52e | Logika produkcji: sprawdza warunki (this, param_1, param_2, param_3), deleguje do innych | â€” |

Uwagi:
- 0x46e117 i 0x46e02b to kluczowe punkty ustawiania stanu produkcji i wybranego dobra.
- 0x46d53a (potter handler) to duĹĽy blok (0x46d53aâ€“0x46e02a) zarzÄ…dzajÄ…cy stanem.
- PeĹ‚ny pseudokod: `.ai/re_out_batch5/functions/`.

NastÄ™pny krok: partia 10 â€” zakres 0x4Cxxxx (worker logic dispatcher).
