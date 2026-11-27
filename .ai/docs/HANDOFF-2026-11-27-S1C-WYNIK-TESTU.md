# HANDOFF 2026-11-27 — wynik testu S1c (krok 2): kliknięcia, transport, tooltip

## 1. Wniosek (pięć zdań)

**Test z 27.11 (build `D5B937B9…`, ta sama `cnmod_hook.dll` 279 552 B co w handoffie
26.11) potwierdza oba kryteria obalenia z tamtej sesji:** `op1=0x16` (gałąź ekwipunku)
**nie wystąpił ani raz** w całym logu, a `op1=0x53` („zanieś") pojawił się dla job 24
(×6) i job 56 (×1) — czyli **tragarz nie dostaje komendy „Zmień Ekwipunek" na węgiel**.
Transport **działa**: w tej sesji `htype=57 good=66` dało `+2 ×2` (produkcja) i `-1 ×3`
(zabrane), a `htype=1 good=66` dostało `+1 ×2` (dowiezione) — jedno zabranie było jeszcze
w drodze w chwili zamknięcia gry. **Okno „Zmień Ekwipunek" (`0x4C7260`) na tym buildzie
fizycznie nie może pokazać węgla** — jego pętla dóbr to waniliowe `30..55` (`cmp esi,0x37`
w `0x4C742F` i `0x4C74CB`, zero patchy EtapC w tym zakresie), a `0x42DB76` jest w nim
wołane tylko dla tych dóbr. **Nowe znalezisko (nie związane z objawem):** patch
`0x000C634E` (`JOBS tooltip loop limit 0x38->0x7F`, obecny od pierwszego commita
repozytorium) to **zapis poza bufor** — 56-bajtowa tablica na stosie, pętla do `0x7F`
zeruje zapisany EBP i adres powrotu.

## 2. Identyfikacja buildu i sesji

| Fakt | Wartość |
|---|---|
| `cnmod_hook.dll` (root) | 279 552 B, SHA256 `D5B937B9D412C343079F47432BE2588386FC666C6258465D5F91920F75AB1DC0` (build S1c z 26.11 23:44) |
| `EtapC.dll` | 106 496 B, SHA256 `559FF93565B56E34A556FB9779DBEC6D7DDC52F5B474B2307D886E25CD23355E` (S1b) |
| `logs/crash.txt` | **0 B**, zapisany 27.11 18:16:23 (gra wystartowała czysto) |
| `logs/cnmod_hook.log` | 63 251 043 B, ostatni zapis 27.11 **18:17:23** |
| sesja | linie **583 603–647 415**, `[exit] linii logu=63813` |
| `[exit] cmd435554` | `calls=4332 log=241` |

## 3. Dowody

### 3.1. Kryteria obalenia z handoffu 26.11 — wynik

| Kryterium (26.11 §5) | W tej sesji | Wniosek |
|---|---|---|
| `op1=0x16` dla `job=24` | **0** wystąpień (`op1=0x16` = 0 w **całym** pliku logu) | brak regresji gałęzi ekwipunku |
| `op1=0x53` dla `job=24`, a brak transportu | `op1=0x53 good1=66` ×7, transport jest | problem byłby w wykonaniu — **nie występuje** |
| `klasa=2` przy kliknięciu chaty | brak `klasa=2` w `[cmd435554]` | wynoszenie z budynków nie idzie przez `0x435554` (zgodnie z przewidywaniem) |

`[cmd435554]` w tej sesji (241 linii, 9 unikalnych kombinacji z `kod`):

```
job=24 klasa=6 kod=0x1A op1=0x53 good1=66  ×6   <- sterta/składowisko węgla
job=56 klasa=6 kod=0x1A op1=0x53 good1=66  ×1   <- to samo, smolarz
job=24 klasa=4 kod=0x00 op1=(brak)         ×12  <- klik w teren/pusty cel
job=56 klasa=4 kod=0x18 op1=0x15 good1=24  ×5   <- warsztat (nie węgiel)
```

`celId=4294967295` w tych liniach = obiekt bez indeksu (sterta), więc `0x435CDD`
(fallback) wybrało dobro 66 z `0x510C60[landscapetype 88]` i kategorię `0x45CBBE(66)=5`
→ opcode `0x53`. To **poprawna** ścieżka „zanieś do magazynu".

### 3.2. Łańcuch dostaw w tej sesji (linie logu)

| Linia | Zdarzenie |
|---|---|
| 609 049 | `[stockWrite] htype=57 good=66 amount=2` — produkcja w chacie |
| 610 739 | `[stockWrite] htype=57 good=66 amount=-1` — zabrane z chaty |
| 612 615 | `[stockWrite] htype=1 good=66 amount=1` — **dowiezione do HQ** |
| 631 784 | `[stockWrite] htype=57 good=66 amount=-1` — zabrane |
| 635 592 | `[stockWrite] htype=57 good=66 amount=2` — produkcja |
| 636 962 | `[stockWrite] htype=57 good=66 amount=-1` — zabrane |
| 646 592 | `[stockWrite] htype=1 good=66 amount=1` — **dowiezione do HQ** |

Bilans: **+4 produkcja, −3 zabrane, +2 dowiezione** (trzecia sztuka w drodze w chwili
zamknięcia; `[fc5a]`/`[act5]` w ostatnich liniach pokazują tragarza job 24 w budynku
`htype=9`, czyli poza chatą). Dwanaście `htype=1 good=66 amount=0` to zapisy zerowe
(próby/sondy), nie dostawy.

**Wniosek:** objaw „tragarz nie wynosi węgla z chaty" **nie reprodukuje się** na tym
buildzie w tej sesji — mechanizm HQ → chata → HQ działa, tylko jest wolny (cykl produkcji
2 szt. na ~10 tys. linii logu).

### 3.3. Okno „Zmień Ekwipunek" (`0x4C7260`–`0x4C7548`) — dlaczego nie pokaże węgla

```
0x4C72A7  push 0x1e        ; esi = 30 (pierwsze dobro)
0x4C72AD  mov edi,[ebx+0x70]
0x4C72B5  call 0x45CBBE(esi)   ; kategoria dobra == wybrana karta
0x4C72C7  cmp byte [unit+0x1E0+esi], 0      ; zna dobro?
0x4C73BF  call 0x42DB76(unit, esi, 1)       ; wolne do założenia
0x4C742E  inc esi
0x4C742F  cmp esi, 0x37    ; <= 55  (WANILIA — brak patcha 0xC742F)
...
0x4C74CB  cmp edi, 0x37    ; druga gałąź (2+ budynki) — też 55
```

W `patches_ext.h` **nie ma** wpisu w `0x000C72AD`–`0x000C7520`, a `0x0C634E` dotyczy
innej funkcji (`0x4C61D6`). Skoro pętla kończy się na 55, `0x42DB76` nigdy nie jest wołane
z `good=66` z tego okna — potwierdza to log: `[db76] … good=66` ma wyłącznie
`caller=00435d10` (i `0x435cb2` przez `0x42DA65`).

**Zatem tooltip „Zmień Ekwipunek" dla węgla nie pochodzi z tego okna ani z `0x435554`.**
Do ustalenia pozostaje, **gdzie dokładnie** użytkownik go widzi (patrz §5).

### 3.4. Nowe znalezisko: `0x000C634E` to zapis poza bufor (nie objaw, ale dług)

Patch `{ 0x000C634E, 2, 1, { 0x7F }, "JOBS tooltip loop limit 0x38->0x7F" }` pochodzi
z pierwszego commita (`52398d6`, import repo), więc nie jest naszą zmianą — ale jest wadliwy.

```
0x4C61D6  sub esp, 0x214
0x4C61F5  push 0xe / pop ebx          ; ebx = 14 dwordów = 56 B
0x4C62A4  push 0x3c; lea eax,[ebp-0x6c]; push 0; push eax; call 0x4E55D0  ; memset(buf,0,0x3C)
0x4C62B4  mov eax,0x01010101; mov ecx,ebx; lea edi,[ebp-0x6c]; rep stosd ; 14*4 = 56 B
...
0x4C633C  (gałąź: [0x5695B8]+4 == 2, czyli 2+ zaznaczone budynki)
0x4C6340  call 0x42D9D7(unit, edi)    ; jeśli 0 ->
0x4C6349  and byte [ebp+edi-0x6c], al ; zerowanie bitu dobra `edi`
0x4C634E  cmp edi, 0x7f               ; PATCH: było 0x38
```

Tablica ma **56 bajtów** (`[ebp-0x6c]`..`[ebp-0x34]`), a pętla dochodzi do `edi=0x7E`,
czyli pisze do `[ebp+0x12]` — mijając `[ebp-0x34]`, bufor tekstu `[ebp-0x30]`
i `[ebp-0x20]`, lokalne `[ebp-0x8]/[ebp-0x4]/[ebp-0xc]`, **zapisany EBP i adres powrotu**.
Dodatkowo pętla zbierająca (`0x4C637A`, `cmp eax,0x38`) i tak czyta tylko 56 wpisów, więc
rozszerzenie **nic nie daje** poza korupcją stosu. Nie crashuje, bo gałąź `== 2` wymaga
dwóch zaznaczonych budynków — ale przy takim zaznaczeniu to gwarantowany skok do adresu 0.
**Propozycja: przywrócić `0x38`** — **wdrożone 27.11** (patrz §6).

## 4. Czego nie zmieniano w kroku 2 analizy

Do chwili odpowiedzi użytkownika: zero zmian w `EtapC.dll`, `cnmod_hook.dll`,
`patches_ext.h` (790 wpisów), danych gry, nazwach DLL/katalogów/logów. Nie ruszano
`jobDefaultGood 56 66`, strażnika `hook_gate_431f37`, guarda `0x0005FD04`.

## 5. Odpowiedź użytkownika i co z niej wynika

Użytkownik wskazał: **tooltip na stercie/złożu węgla na mapie** (nie okno ekwipunku,
nie panel jednostki).

To domyka obraz: tooltip przy najechaniu na obiekt to **informacja o obiekcie** (nazwa
dobra + zawartość), a nie oferta „założenia". Komenda generowana w tym momencie to —
zgodnie z logiem — `0x53` („zanieś do magazynu") z fallbacku `0x435CDD`, czyli
**dokładnie ta mechanika, o którą chodzi w projekcie** (osobne noszenie do magazynu
zamiast ekwipunku). Gałąź ekwipunku (`0x16`) **nie jest generowana** dla węgla
(0 wystąpień w całym logu), więc nic nie „udaje" założenia.

Pozostaje jedna decyzja projektowa (nie błąd): `hook_gate_42db76` zwraca 1 dla dóbr
modowanych dla **każdej** jednostki, więc stertę węgla może podnieść każdy mieszkaniec,
tak jak waniliowe dobra. Jeśli węgiel ma nosić **tylko** pracownik HQ (job 24), trzeba
zawęzić hook do `job == 24` — to zmiana behawioralna i wymaga zgody.

**Wątek „ekwipunku” jest zamknięty:** węgiel nie jest bronią, pancerzem, butem, amuletem
ani miksturą, więc opcja „Załóż” nie ma dla niego sensu i **nie wymaga żadnej zmiany**.
Sprawdzone: `0x473695` (caller `0x4736BA`, gdzie `[gate 42DA65] job=56 AL=1`) to
**wykonawca akcji jednostki** (przy odmowie zeruje zadanie `[unit+0x374]`), a nie lista
ekwipunku; jedyne okno z listą dóbr (`0x4C7260`) kończy pętlę na 55, więc węgla tam nie ma.

### 5.1. Dwie różne mechaniki — nie mieszać

| | **Niesienie** (to mamy) | **Ekwipunek** (nie dotyczy węgla) |
|---|---|---|
| Opcode | `0x53` | `0x16` |
| Warunki | `0x42DB20` + bramka `0x42DA65`/`0x42DB76` → fallback `0x435CDD` bierze dobro z `0x510C60[landscapetype]` i `0x45CBBE(good)`; dla 66 daje `5` → `0x53` | `can_produce[good]` **i** typ obiektu dobrany z `goodRec[good]+0x34` **musi być typem noszonym** (broń/pancerz/buty/amulet/mikstura) i pasować do slotu jednostki |
| Rekord dobra 66 | `landscapetype 88` (sterta), `landscapeToHarvest 18` (złoże) | `+0x34` = typ **złoża/landscape** (`18`), czyli **nie ma odpowiednika w żadnym slocie** |
| Efekt w logu | `[stockWrite] htype=57 -1` → `htype=1 +1` (dowóz do HQ) | brak — `op1=0x16` nie wystąpił **ani raz** w całym logu |
| UI | ikona/komenda „nieś do magazynu” przy stercie | okno `0x4C7260`, pętla **30..55** (wanilia, brak patchy) |

Wniosek: **węgla nie da się „założyć” i nigdzie nie jest zakładany** — nie dlatego, że brakuje
patcha, tylko dlatego, że jego rekord nie opisuje rzeczy noszonej. Aby węgiel *mógłby* być
ekwipunkiem, trzeba by mu nadać typ obiektu noszonego i wpisy w `vehicletype` (S2) — czego
świadomie **nie robimy**, bo to nie jest cel projektu.

## 6. Następne kroki

1. **ZROBIONE (27.11):** `0x000C634E` przywrócone na `0x38` (wpis zostaje w tabeli jako
   jawny no-op z opisem). `patches_ext.h` nadal **790** wpisów, `EtapC.dll`
   **106 496 B**, SHA256 `2DB1DDBB1CEF3A17A8F7FE6A3DBF393BFF87794FB2E0ECBD110EBCD5E98CD4C3`.
   Backup poprzedniego DLL: `G:\Games\CnMod-backups\EtapC-20261127-193623-pre-c634e.dll`.
   Weryfikacja: `.ai/tmp/verify_c634e.py` — `0xC6350` w pliku ma `0x38`, wpis w DLL ma
   `size=1 bytes=0x38`, brak kolizji z innymi wpisami. **Do testu w grze:** start gry
   + zaznaczenie 2+ budynków (wcześniej groziło skokiem do 0).
2. **Do decyzji:** czy zawęzić `hook_gate_42db76` do `job == 24` (węgiel tylko dla HQ).
3. **Decyzja użytkownika (27.11): węgiel NIE jest i nie ma być ekwipunkiem** („gdzie to
   założymy — jako broń, pancerz, buty, amulet?"). Gałąź `0x16` jest dla węgla ślepą
   uliczką i **nie wymaga żadnej pracy**; **S2 (`vehicletype`) nie dotyczy węgla** —
   zostaje w planie tylko dla dóbr, które naprawdę mają być noszone w ekwipunku.

## 7. Powiązane

* [`HANDOFF-2026-11-26-S1C-DIAGNOSTYKA-KLIKNIECIA.md`](HANDOFF-2026-11-26-S1C-DIAGNOSTYKA-KLIKNIECIA.md) — build, przepis testu, kryteria obalenia.
* [`HANDOFF-2026-11-23-JOB24-PLANISTA-HQ-55.md`](HANDOFF-2026-11-23-JOB24-PLANISTA-HQ-55.md) — mechanizm `0x45FC5A` (HQ „zamawia").
* [`LIMIT-DOBR.md`](LIMIT-DOBR.md) §3b — dlaczego S2 (`vehicletype`) jest potrzebne do ekwipunku
  dóbr 66+ **innych niż węgiel** (węgiel jest niesiony, nie noszony).
