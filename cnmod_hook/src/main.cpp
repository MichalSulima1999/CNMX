// ============================================================================
// cnmod_hook.dll - Faza 1.6: diagnostyczne hooki (MinHook) dla CN.PLMOD.exe
//
// Cel: READ-ONLY obserwacja sciezki produkcji - rozstrzygniecie hipotezy:
//   A) produkcja idzie przez FUN_00473461 (unit tick, case38/case39)
//   B) produkcja idzie przez dyspozytor 0x46BAD7 -> handler zdarzen
// Log tez odpowiada, czy job 56 (smolarz) trafia do handlera produkcji
// (patch 614 w EtapC przekierowuje >47 -> 0x46BDC1 -> FUN_00473695).
//
// Podzial pracy z EtapC.dll:
//   - EtapC  = patche danych/limitow tabel w binarce (bez zmian)
//   - cnmod_hook = hooki zachowan przez MinHook (bez patchy kodu)
//
// Budowanie: cnmod_hook\build.bat (MinGW i686 + MinHook - jak etapc\build.bat)
// Injector:  modlauncher.exe wstrzykuje obie DLL (EtapC + cnmod_hook)
// Log:       logs\cnmod_hook.log
// ============================================================================

#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <cstdint>
#include <cstdio>
#include <cstdarg>
#include <cstring>
#include <string>
#include <unordered_map>
#include <MinHook.h>
#include "cnmod_hook.h"

// ============================================================================
// Adresy VA (ImageBase 0x400000) - potwierdzone deasemblerem 2026-10-19
// ============================================================================

// Sygnatury (ustalone z prologow i wywolan):
//   unit_tick  0x473461: thiscall(void* unit, int32_t delta)   - 1 arg ze stacka
//   dispatcher 0x46BAD7: thiscall(void* unit)                  - 0 argow
//   potter     0x46D53A: thiscall(void* unit)                  - 0 argow
//   case>47    0x473695: thiscall(void* unit)                  - 0 argow
//                              (cel przekierowania patcha 614 z 0x46BDC1)
//   find_owner 0x43267F: thiscall(void* building, uint32 key)  - ret 4, zwraca
//                              wsk. na owner entry lub NULL (→ AV na 0x4734C6!)
//   stock_add  0x44B910: thiscall(void* stockobj, int good, int qty) - ret 8
//
// Uwaga ABI: thiscall (this w ECX, argi na stacku) == fastcall z dodatkowym
// paramorem-pelniaczem w EDX. Detour i wywolanie oryginalu przez wskazniki
// __fastcall sa wiec ABI-zgodne (EDX przepuszczamy bez zmian do oryginalu).

static const uintptr_t VA_UNIT_TICK  = 0x473461;
static const uintptr_t VA_DISPATCHER = 0x46BAD7;
static const uintptr_t VA_POTTER     = 0x46D53A;
static const uintptr_t VA_CASE46BDC1 = 0x473695;
static const uintptr_t VA_FIND_OWNER = 0x43267F;
static const uintptr_t VA_STOCK_ADD  = 0x44B910;
static const uintptr_t VA_DRAW_GOOD_ICON = 0x0047E381; // FUN_0047e381: rysowanie ikony dobra
static const uintptr_t VA_INIT_LANDSCAPE_TABLE = 0x412b62; // FUN_00412b62: inicjalizuje tabelę 0x510c60 (landscapetype -> good ID)

// Bramki na sciezce FUN_00473695 (rozklad 2026-10-19) - ktora zatrzymuje produkcje:
//   0x47369f: call 42C6F0 gate ogolny (bool)
//   0x4736b5: call 42DA65 thiscall(unit, selgood)      - bramka produkcji gooda
//   0x473715: call 44B58A thiscall(unit, selgood)      - czy good niedozwolony?
//   0x47373a: call 42C977 thiscall(unit)               - stan jednostki
//   0x47375c: call 4316F3 thiscall(building, good, 1)   - REVMap bramka budynku
//   0x47377c: call 431DDF thiscall(building, selgood)  - druga bramka
// Stany +0xACC: 0->praca w tle, 2/4->powrot, 5->zajety praca (0x473791)
static const uintptr_t VA_GATE_42DA65 = 0x42DA65;
static const uintptr_t VA_SCHED_44A0D9 = 0x44A0D9;
static const uintptr_t VA_GATE_42DB20 = 0x42DB20;  // czy good na liscie produkcyjnej joba?
static const uintptr_t VA_GATE_42DB76 = 0x42DB76;  // czy jednostka "zna/obsluguje" dobro (tablica +0x1E0)
static const uintptr_t VA_GATE_44B58A = 0x44B58A;
static const uintptr_t VA_GATE_42C977 = 0x42C977;
static const uintptr_t VA_GATE_4316F3 = 0x4316F3;
static const uintptr_t VA_GATE_431DDF = 0x431DDF;
static const uintptr_t VA_TICK_473618 = 0x473618;  // handler +0xAB8==0x5A (sasiad 473461)

// Faza 1.6 - rozwiazanie kolizji w bramce 431DDF (ret 4 potwierdzone dis16)
static const uintptr_t VA_GATE_431CED = 0x431CED;  // wymagana ilosc; arg = SLOT (nie dobro!)
static const uintptr_t VA_GATE_431F37 = 0x431F37;  // revmap dobro->slot; arg = good (brak boundsu!)

// Transport (2026-11-14) - kontener logistyczny jednostki (tragarz job 24).
// Kontener = [0x510BE0] + [unit+0xB48]*0x54C; pole +0x1E8 wybiera rekord
// Data/logic/vehicletypes.ini (0x511310, stride 0x1DC).
//   0x4374F0: thiscall(container) -> wsk. rekordu vehicletype (bez arg. stosu)
//   0x44B9BD: thiscall(container, good) -> slot (revmap[good]), ret 4
static const uintptr_t VA_VT_GET_4374F0 = 0x4374F0;
static const uintptr_t VA_SLOT_44B9BD    = 0x44B9BD;
static const uint32_t  VT_GOOD_COUNT     = 0x28;   // liczba wpisow logicgood
static const uint32_t  VT_GOOD_FLAG      = 0x2C;   // flagi logicgood dobr 1..66 (+good)
static const uint32_t  VT_GOOD_FLAG_S2_1 = 0xB4;   // flagi logicgood dobr 67..126 (S2-1):
// 0xB4+67=0xF7 .. 0xB4+126=0x132 - martwa strefa po S2a (dawny revmap DWORD-owy
// 0x78..0x17F; S2a zajela tylko 0x78..0xF6). +0x70..+0x77 = stockvector (ZYWE,
// INI stsv - potwierdzone w parserze FUN_00414DE0), wiec flagi 67+ nie moga tam rec.
static const int32_t   VT_FLAG_MAX_S2A   = 66;     // dobra z flaga pod 0x2C+good (S2a: 56..66)
static const int32_t   VT_FLAG_MAX       = 126;    // S2-1: maksymalna flaga logicgood (0xB4+good)
static const uint32_t  CT_VT_INDEX       = 0x1E8;  // indeks rekordu vehicletypes w kontenerze

// Diagnostyka transportu (2026-11-18) - TYLKO LOG, zero zmian stanu.
//   0x45ED3A: thiscall(unit, good) -> "czy w promieniu 0x28 pol jest zrodlo dobra",
//             ret 4. To OSTATNIA bramka akcji 5 (0x46D265) przed [unit+0xAD0]=good.
//   0x46D265: thiscall(unit) - akcja 5 "przynies dobro do budynku"; 0 arg. stosu.
static const uintptr_t VA_ED3A_45ED3A    = 0x45ED3A;
static const uintptr_t VA_ACT5_46D265    = 0x46D265;
// Porownanie piekarnia vs chata smolarza (2026-11-22) - TYLKO LOG:
//   0x45FC5A(unit, o1, o2, oGood, list) ret 0x10 - wybor dobra z budynku,
//            w ktorym stoi jednostka; galaz B iteruje dobra 1..55 (0x2CB0).
//   0x45EE0C(unit, good, oGood, oBld, list) ret 0x10 - szukanie budynku-zrodla.
static const uintptr_t VA_FC5A_45FC5A    = 0x45FC5A;
static const uintptr_t VA_EE0C_45EE0C    = 0x45EE0C;
// Diagnostyka transportu (2026-11-18): 0x44B9FD(unit, containerIdx) - bramka
// "czy jednostka moze wejsc do kontenera". Wołana z 0x41DB9F i 0x43D4D5,
// czyli dokladnie z dwoch miejsc, ktore potem pisuja [unit+0xB48].
static const uintptr_t VA_CANENTER_44B9FD = 0x44B9FD;
// 2026-11-26 (diagnostyka): 0x435554 - komenda z klikniecia (klasa celu ->
// opcode akcji). Tylko odczyt; rozstrzyga "Zmień Ekwipunek" (0x16) vs "zanieś".
static const uintptr_t VA_CMD_435554      = 0x435554;

// Faza 3 - lancuch ZAKONCZENIA produkcji (odkryty 2026-10-19 wieczorem):
//   0x45C17B: thiscall(unit, actionId, param) ret 8
//             actionId = rekord receptury +0x4C; bramka: byte[jobRec+0x24+actionId] != 0.
//             Ustawia unit[0xAB8]=actionId, unit[0xABC]=1, unit[0xAC0]=idx akcji.
//   0x468BAE: thiscall(unit) - "zakoncz produkcje": 431B53(bldg, selgood, amount/10, amount%10, 0)
//   0x431B53: thiscall(bldg, good, amount, frac, flag) ret 0x10
//             JEDYNY zapis do magazynu: [bldg+slot*4+0x118] += amount,
//             [bldg+slot*4+0x220] = frac (ulamek /10, clamp 1000).
static const uintptr_t VA_SET_ACTION   = 0x45C17B;
static const uintptr_t VA_PROD_FINISH  = 0x468BAE;
static const uintptr_t VA_STOCK_WRITE  = 0x431B53;
static const uintptr_t VA_CATEGORIZE   = 0x45CBBE;   // kategoryzacja dobra (FUN_0045CBBE)
static const uintptr_t VA_CATBUILD     = 0x4A82BB;   // budowa listy goods dla kategorii (FUN_004a82bb)
static const uintptr_t VA_0x419587_QTY = 0x419587;   // FUN_00419587: good active? (rec[+4]!=0 || rec[+0xc]!=0)
static const uintptr_t VA_CARRY_RENDER_42D575 = 0x42D575;
static const uintptr_t VA_PICKUP_4760BF = 0x4760BF;   // inicjacja niesienia dobra
static const uintptr_t VA_CARRY_FRAMES_42CEA6 = 0x42CEA6; // para klatek animacji niesienia (thiscall, 0 arg.)
static const uintptr_t VA_ANIM_LOOKUP_45D14F = 0x45D14F; // szuka wariantu animacji (thiscall, ret 8)
static const uintptr_t VA_ANIM_SETUP_45C23E  = 0x45C23E; // setup sprite'a niesienia (thiscall, ret 8)
static const uintptr_t VA_GATE_46B696 = 0x46B696;     // brama do carry render (if [unit+0xAD4]==0 call 0x42D575)
static const uintptr_t VA_CARRY_LOOKUP_45C94B = 0x45C94B; // lookup carry animation slot
static const uintptr_t VA_ACTION_LOOP_46B621 = 0x46B621;   // main action loop (FUN_0046b621)
// UWAGA (2026-10-30): NIE hookowac 0x4E15B3 ani 0x4E162E.
//   0x4E15B3 (FUN_004e15b3) to lookup TABLICY STRINGOW (zwraca char*, przy braku
//   wpisu zwraca "<%d:%d:NOT DEFINED>"), a 0x4E162E (FUN_004e162e) to
//   FUN_004e15b3(4, x). Wczesniejsze detoury (29.10) mialy zla sygnature,
//   zwracaly smieci i psuly rysowanie.
//   Ikone węgla rysuje parser tagu {gfxgood:%d,1} (FUN_004e1e3f) na podstawie
//   good_types[g]+0x24; pole wypelnia FUN_00415e8a. Patch danych 0x0015EB2
//   (patches_ext.h) rozszerza jego petle na wszystkie rekordy. Bez hooka.

// Diagnostyka wczytywania zapisu (2026-10-28) - TYLKO LOG (osobny plik cnmod_diag.log)
static const uintptr_t VA_WORLD_INIT      = 0x40704B; // cdecl(short,short,char,void*,uchar) - tworzy wszystkie singletony
static const uintptr_t VA_WORLD_CLEANUP   = 0x407291; // cdecl() - niszczy wszystkie singletony
static const uintptr_t VA_GSMX_NEW        = 0x4190AE; // thiscall() -> twórca singletona gsmx (0x740 B)
static const uintptr_t VA_GSMX_LOAD       = 0x41912C; // thiscall(reader) ret 4 -> load-constructor gsmx
static const uintptr_t VA_SAVE_LOADER     = 0x425EC5; // cdecl(reader, uchar) - loader zapisu (petla chunkow)
static const uintptr_t VA_CHUNK_READ      = 0x42A28D; // thiscall(reader) -> naglowek "hoix"+class id
static const uintptr_t VA_STACK_POOL_LOAD = 0x42688A; // thiscall(reader) ret 4 - loader puli stosow (FUN_0042688a)
static const uintptr_t VA_VEHICLE_POOL_LOAD = 0x40B7B1; // thiscall(reader) ret 4 - loader puli pojazdow (FUN_0040b7b1)
static const uintptr_t VA_DRAW_BUILDING   = 0x4B74C8; // thiscall(a,b) ret 8 - rysowanie budynku (uzywa gsmx)
static const uintptr_t VA_DAT_WORLD_FLAG  = 0x5109F0; // byte: 1 = swiat zainicjowany
static const uintptr_t VA_DAT_GSMX        = 0x5116D4; // ptr: singleton gsmx

// Globals gry
static const uintptr_t VA_PBUILDINGS   = 0x510BD0;  // [0x510BD0] = wsk. na tablice instancji budynkow
static const size_t    STRIDE_BUILDING = 0x7E0;
static const uintptr_t VA_PHOUSE       = 0x5113A0;  // [0x5113A0] = tablica house_types
static const size_t    STRIDE_HOUSE    = 0x624;      // rekord house_type
static const uintptr_t VA_PPRODLIST    = 0x511200;   // tablica list produkcyjnych jobow
static const size_t    STRIDE_PLIST    = 0x215E0;    // * p (plemie jednostki, unit+0x14) - po relokacji EtapC (NEW_REC_SIZE)
static const size_t    OFF_PLIST_JOB   = 0x6928;     // + job*0x400; count @+4, lista dword @+0xD8
static const uint32_t  OFF_STOCK_CNT   = 0x118;      // stock_count[] w budynku
static const uint32_t  OFF_STOCK_LIST  = 0x60;       // house_type: licznik wpisow logicstock
static const uint32_t  STOCK_ENTRY_SIZE= 0x0C;       // wpis logicstock: {good, qty, flag}
static const uint32_t  OFF_REV_MAP     = 0x37C;      // stock_revmap[] w house_type (S1: mapa BAJTOWA 127)
static const uintptr_t VA_PJOBS        = 0x511180;   // [0x511180] = tablica rekordow jobow
static const size_t    STRIDE_JOB      = 0x88;       // rekord joba
static const uint32_t  OFF_JOB_ALLOW   = 0x24;       // +0x24..+0x87: 100 bajtow = dozwolone actionId

// Offsety w jednostce (z RE - re_summary.md / potwierdzone w disasm)
static const uint32_t U_JOB        = 0x18;    // job ID
static const uint32_t U_SELGOOD    = 0x1C;    // selected good
static const uint32_t U_TIMER      = 0x158;   // production timer
static const uint32_t U_BLDG_IDX   = 0xB34;   // building index (disasm 0x473470)
static const uint32_t U_CANPROD    = 0x195;   // can_produce[good] (bajty)
static const uint32_t B_HOUSETYPE  = 0x14;    // house_type index w instancji budynku

// Domyslne dobro awaryjne (uzywane tylko gdy brak pliku cnmx_goods.ini).
// Wlasciwy rejestr dobr modowanych: CN.PLMOD\types\cnmx_goods.ini.
static const uint32_t GOOD_COAL    = 66;      // wegiel (fallback)

// ============================================================================
// Log (logs\cnmod_hook.log, z limitem linii - bez spamu)
// ============================================================================

static FILE*      g_log    = nullptr;
static uint32_t   g_lines  = 0;
static const uint32_t MAX_LINES = 500000;

static void clog(const char* fmt, ...)
{
    if (!g_log) return;
    if (g_lines >= MAX_LINES) {
        if (g_lines == MAX_LINES) {
            fputs("[cnmod] LIMIT linii osiagniety - dalsze logi wylaczone\n", g_log);
            fflush(g_log);
        }
        g_lines++;
        return;
    }
    va_list ap;
    va_start(ap, fmt);
    vfprintf(g_log, fmt, ap);
    va_end(ap);
    fflush(g_log);
    g_lines++;
}

// ============================================================================
// Stan diagnostyczny
// ============================================================================

// liczniki ogolne (dump przy detach)
static uint64_t g_nUnitTick = 0, g_nDispatcher = 0, g_nPotter = 0;
static uint64_t g_nCase46BDC1 = 0, g_nFindOwner = 0, g_nFindOwnerNull = 0;
static uint64_t g_nStock66P = 0, g_nStock66N = 0;
static int64_t  g_sum66P = 0, g_sum66N = 0;

// cache jednostek (logowanie tylko na zmianie / co N tickow)
struct UnitCache { void* unit; uint32_t job; uint32_t htype; uint32_t calls; };
static UnitCache g_ucache[512];
static uint32_t  g_ucacheN = 0;

// cache owner-entry (fun 0x43267F)
struct OwnerCache { void* bldg; uint32_t key; void* ret; };
static OwnerCache g_ocache[128];
static uint32_t   g_ocacheN = 0;
static bool       g_b644Dumped = false;
static bool       g_good66Dumped = false;
static int        g_landscapeDiagCalls = 0;   // limit logow diag_good_landscape po init tabeli
static uint32_t   g_tablePatchMask = 0;   // bit i = wpis g_modGoods[i] juz wpisany do 0x512750
static int        g_carryLookupCalls = 0;
static int        g_actionLoopCalls = 0;

// --- Mapowanie landscapetype -> good ID (ini-configurable) --------------------

static std::unordered_map<uint32_t,uint32_t> g_landscapeGoodMap;
static bool g_landscapeMapLoaded = false;

static void LoadLandscapeGoodMapIni()
{
    const char* path = "CN.PLMOD\\types\\landscape_good_map.ini";
    FILE* f = fopen(path, "r");
    if (!f) { clog("[lgm] Nie mozna wczytac %s\n", path); return; }
    char line[256];
    bool inSec = false;
    while (fgets(line, sizeof(line), f)) {
        char* p = line;
        while (*p==' '||*p=='\t') p++;
        if (*p=='[') {
            if (strncmp(p, "[landscape_good_map]", 20)==0) inSec=true; else inSec=false;
            continue;
        }
        if (!inSec) continue;
        if (*p=='\0'||*p==';'||*p=='#'||*p=='\n'||*p=='\r') continue;
        char* eq = strchr(p, '=');
        if (!eq) continue;
        *eq = '\0';
        uint32_t lt = (uint32_t)atoi(p);
        uint32_t good = (uint32_t)atoi(eq+1);
        g_landscapeGoodMap[lt] = good;
        clog("[lgm] INI: landscapetype=%u -> good=%u\n", lt, good);
    }
    fclose(f);
    g_landscapeMapLoaded = true;
    clog("[lgm] Wczytano %u wpisow z %s\n", (uint32_t)g_landscapeGoodMap.size(), path);
}

// --- Rejestr dobr modowanych (CN.PLMOD\types\cnmx_goods.ini) ------------------
//
// Kazde dobro dodane modem opisuje jeden blok:
//   [modded_good]
//   good            66    ; ID dobra (0..66 - limit silnika, patrz handoff)
//   landscapetype   88    ; typ krajobrazu (sterta/zasob na mapie)
//   job             56    ; zawod, ktory je produkuje
//   house           57    ; typ budynku produkujacego
//   carry_type      19    ; indeks wpisu w tabeli renderu niesienia (0x512750)
//   carry_source    20    ; wpis-zrodlo kopiowany do carry_type
//   icon_fallback   3     ; dobro-ikona, gdy brak gfxgood; -1 = brak
//
// Brak pliku => jeden wbudowany wpis (wegiel 66) - zachowanie jak dotychczas.

struct ModdedGood {
    uint32_t good;
    uint32_t landscapetype;
    uint32_t job;
    uint32_t house;
    uint32_t carryType;
    uint32_t carrySource;
    int32_t  iconFallback;
};

static const uint32_t MAX_MODDED_GOODS = 32;
static ModdedGood     g_modGoods[MAX_MODDED_GOODS];
static uint32_t       g_modGoodN = 0;
static bool           g_modGoodsLoaded = false;

// revmap[] w house_type ma DOKLADNIE 66 wpisow (0..65). Dobra >= 66 wymagaja
// uniwersalnego skanu logicstock w hook_gate_431f37 - to stala silnika, nie moda.
static const uint32_t REVMAP_COUNT = 66;
// Od etapu S1 (24.11) revmap[] jest mapa BAJTOWA 127 wpisow: indeks = dobro
// 0..126, wartosc 0..125 = slot logicstock, 0xFF = brak wpisu.
static const uint32_t REVMAP_BYTES = 127;

static void AddModdedGood(const ModdedGood& g)
{
    if (g_modGoodN >= MAX_MODDED_GOODS) {
        clog("[goods] LIMIT %u wpisow - pomijam good=%u\n", MAX_MODDED_GOODS, g.good);
        return;
    }
    g_modGoods[g_modGoodN++] = g;
}

static const ModdedGood* FindModdedGood(uint32_t good)
{
    for (uint32_t i = 0; i < g_modGoodN; i++)
        if (g_modGoods[i].good == good) return &g_modGoods[i];
    return nullptr;
}

static const ModdedGood* FindModdedGoodByJob(uint32_t job)
{
    for (uint32_t i = 0; i < g_modGoodN; i++)
        if (g_modGoods[i].job == job) return &g_modGoods[i];
    return nullptr;
}

static const ModdedGood* FindModdedGoodByHouse(uint32_t house)
{
    for (uint32_t i = 0; i < g_modGoodN; i++)
        if (g_modGoods[i].house == house) return &g_modGoods[i];
    return nullptr;
}

static bool IsModdedGood(uint32_t good) { return FindModdedGood(good) != nullptr; }
static bool IsModdedJob(uint32_t job)   { return FindModdedGoodByJob(job) != nullptr; }
static bool IsModdedHouse(uint32_t house) { return FindModdedGoodByHouse(house) != nullptr; }

// Dobro uzywane w diagnostyce zbiorczej (pierwszy wpis z INI).
static uint32_t ModdedSampleGood() { return g_modGoodN ? g_modGoods[0].good : GOOD_COAL; }

static void LoadModdedGoodsIni()
{
    const char* path = "CN.PLMOD\\types\\cnmx_goods.ini";
    FILE* f = fopen(path, "r");

    ModdedGood cur;
    memset(&cur, 0, sizeof cur);
    cur.iconFallback = -1;
    bool have = false;

    if (f) {
        char line[256];
        while (fgets(line, sizeof(line), f)) {
            char* p = line;
            while (*p == ' ' || *p == '\t') p++;
            if (*p == '[') {
                if (have) { AddModdedGood(cur); have = false; }
                memset(&cur, 0, sizeof cur);
                cur.iconFallback = -1;
                continue;
            }
            if (*p == '\0' || *p == ';' || *p == '#' || *p == '\n' || *p == '\r') continue;

            char* key = p;
            while (*p && *p != ' ' && *p != '\t' && *p != '=') p++;
            if (!*p) continue;
            *p++ = '\0';
            while (*p == ' ' || *p == '\t' || *p == '=') p++;
            if (*p == '"') {
                char* q = p + 1;
                while (*q && *q != '"') q++;
                if (*q) *q = '\0';
                p++;
            }

            int v = atoi(p);
            if      (strcmp(key, "good")          == 0) { cur.good = (uint32_t)v; have = true; }
            else if (strcmp(key, "landscapetype") == 0) cur.landscapetype = (uint32_t)v;
            else if (strcmp(key, "job")           == 0) cur.job = (uint32_t)v;
            else if (strcmp(key, "house")         == 0) cur.house = (uint32_t)v;
            else if (strcmp(key, "carry_type")    == 0) cur.carryType = (uint32_t)v;
            else if (strcmp(key, "carry_source")  == 0) cur.carrySource = (uint32_t)v;
            else if (strcmp(key, "icon_fallback") == 0) cur.iconFallback = v;
        }
        fclose(f);
    }
    if (have) AddModdedGood(cur);

    if (g_modGoodN == 0) {
        // Fallback: wbudowany wegiel - identycznie jak przed wprowadzeniem INI.
        ModdedGood coal;
        coal.good          = 66;
        coal.landscapetype = 88;
        coal.job           = 56;
        coal.house         = 57;
        coal.carryType     = 19;
        coal.carrySource   = 20;
        coal.iconFallback  = 3;
        AddModdedGood(coal);
        clog("[goods] Brak %s - uzywam wbudowanego wpisu good=66 (wegiel)\n", path);
    }

    g_modGoodsLoaded = true;
    clog("[goods] Wczytano %u dobr modowanych z %s\n", g_modGoodN, path);
    for (uint32_t i = 0; i < g_modGoodN; i++) {
        const ModdedGood& g = g_modGoods[i];
        clog("[goods]   good=%u landscapetype=%u job=%u house=%u carry=%u/%u icon_fallback=%d\n",
             g.good, g.landscapetype, g.job, g.house, g.carryType, g.carrySource, g.iconFallback);
        if (g.good > 66) {
            clog("[goods]   UWAGA: good=%u > 66 - silnik trzyma stan jednostki w 66-wpisowej\n"
                 "[goods]   tablicy (unit+0x21C). Dobra >66 wymagaja relokacji tablic (Etap C).\n", g.good);
        }
    }
}

// --- Kategoria dobra (ini-configurable) ---------------------------------------

static bool ucache_get(void* u, UnitCache** out)
{
    for (uint32_t i = 0; i < g_ucacheN; i++)
        if (g_ucache[i].unit == u) { *out = &g_ucache[i]; return true; }
    return false;
}

static uint32_t house_type_of(void* unit)
{
    uint32_t idx = *(uint32_t*)((char*)unit + U_BLDG_IDX);
    uintptr_t base = *(uintptr_t*)VA_PBUILDINGS;
    if (!base || idx > 0x4000) return 0xFFFFFFFF;
    return *(uint32_t*)(base + (size_t)idx * STRIDE_BUILDING + B_HOUSETYPE);
}

// Rekord joba (tablica [0x511180], stride 0x88). Zwraca nullptr gdy job poza zakresem.
static char* job_rec(uint32_t job)
{
    uintptr_t base = *(uintptr_t*)VA_PJOBS;
    if (!base || job > 0x200) return nullptr;
    return (char*)base + (size_t)job * STRIDE_JOB;
}

static char* house_rec(uint32_t htype)
{
    uintptr_t base = *(uintptr_t*)VA_PHOUSE;
    if (!base || htype > 0x400) return nullptr;
    return (char*)base + (size_t)htype * STRIDE_HOUSE;
}

// ============================================================================
// Typy oryginalow + wskazniki trampolin (MinHook)
// ============================================================================

typedef void   (__fastcall *FnUnitTick) (void* self, void* edx, int32_t delta);
typedef void   (__fastcall *FnUnit0)    (void* self, void* edx);
typedef void*  (__fastcall *FnFindOwner)(void* self, void* edx, uint32_t key);
typedef void   (__fastcall *FnStockAdd) (void* self, void* edx, int32_t good, int32_t qty);
typedef int32_t (__fastcall *FnGateUG)  (void* self, void* edx, int32_t good);              // 42DA65, 44B58A
typedef int32_t (__fastcall *FnGateU)   (void* self, void* edx);                            // 42C977
typedef int32_t (__fastcall *FnGateBG)  (void* self, void* edx, int32_t good, int32_t flag);// 4316F3
typedef int32_t (__fastcall *FnGateBG1) (void* self, void* edx, int32_t good);              // 431DDF
typedef int32_t (__fastcall *FnGateList)(void* self, void* edx, int32_t good);              // 42DB20
typedef int32_t (__fastcall *FnGateUGF) (void* self, void* edx, int32_t good, int32_t flag);// 42DB76
typedef int32_t (__fastcall *FnSetAction)(void* self, void* edx, int32_t actionId, int32_t param); // 45C17B
typedef int32_t (__fastcall *FnStockWrite)(void* self, void* edx, int32_t good, int32_t amount,
                                            int32_t frac, int32_t flag);                     // 431B53
typedef int (__cdecl *FnCategorize)(int good);
typedef void (__fastcall *FnCatBuild)(void* self, void* edx);
typedef uint32_t (__fastcall *Fn0x419587)(void* self, void* edx, int good);
typedef void* (__fastcall *FnDrawGoodIcon)(void* self, int good, ...);
typedef void   (__fastcall *FnInitLandscapeTable)(void* self, void* edx);  // 0x412b62: inicjalizuje tabelę 0x510c60

static FnUnitTick  o_unit_tick  = nullptr;
static FnInitLandscapeTable o_init_landscape_table = nullptr;
static FnUnit0     o_dispatcher = nullptr;
static FnUnit0     o_potter     = nullptr;
static FnUnit0     o_case46bdc1 = nullptr;
static FnFindOwner o_find_owner = nullptr;
static FnStockAdd  o_stock_add  = nullptr;
static FnGateUG    o_gate_42da65 = nullptr;
static FnGateUGF   o_gate_42db76 = nullptr;
static FnUnit0     o_sched_44a0d9 = nullptr;
static FnGateUG    o_gate_44b58a = nullptr;
static FnGateU     o_gate_42c977 = nullptr;
static FnGateBG    o_gate_4316f3 = nullptr;
static FnGateBG1   o_gate_431ddf = nullptr;
static FnUnitTick  o_tick_473618 = nullptr;
static FnGateBG1   o_gate_431ced = nullptr;   // Faza 1.6
static FnGateBG1   o_gate_431f37 = nullptr;   // Faza 1.6
// Transport (2026-11-14): 0x4374F0 (rekord vehicletype) i 0x44B9BD (good -> slot).
// 0x4374F0 nie jest hookowane - wolamy je bezposrednio (czysty odczyt, ecx=self,
// zero argumentow stosu, zwraca eax).
typedef char*   (__fastcall *FnVtGetRaw)(void* self);
typedef int32_t (__fastcall *FnSlotGet)(void* self, void* edx, int32_t good);
static FnSlotGet o_slot_44b9bd  = nullptr;
static uint64_t g_nSlot66 = 0;        // wywolania dla good >= 66
static uint32_t g_nSlot66Log = 0;     // limit linii logu (bez spamu)
// Diagnostyka transportu (2026-11-18)
typedef int32_t (__fastcall *FnEd3a)(void* self, void* edx, int32_t good);
static FnEd3a   o_ed3a_45ed3a = nullptr;
typedef void    (__thiscall *FnAct5)(void* self);
static FnAct5   o_act5_46d265 = nullptr;
// 0x44B9FD: thiscall(container, unitIdx) -> bool, ret 4 (NIE ret 8 - zweryfikowane objdumpem 2026-12-19)
typedef int32_t (__fastcall *FnCanEnter)(void* self, void* edx, uint32_t unitIdx);
static FnCanEnter o_canenter_44b9fd = nullptr;
static uint64_t g_nEd3a = 0, g_nEd3aLog = 0;
static uint64_t g_nAct5 = 0, g_nAct5Log = 0;
static uint64_t g_nCanEnter = 0, g_nCanEnterLog = 0;
static FnSetAction o_set_action  = nullptr;   // Faza 3
typedef void (__thiscall *FnCarryRender)(void* self, int param);
static FnCarryRender o_carry_render_42d575 = nullptr;
// FUN_004760BF: thiscall, ZERO argumentow stosu (konczy sie `ret`) - patrz objdump.
typedef void (__thiscall *FnPickup)(void* self);
static FnPickup    o_pickup_4760bf = nullptr;
// FUN_0042CEA6: thiscall, ZERO argumentow stosu, zwraca wskaznik na pare klatek
// animacji niesienia (dla jednostki poza budynkiem: jobs[unit+0xC]+0x12).
typedef int* (__thiscall *FnCarryFrames)(void* self);
static FnCarryFrames o_carry_frames_42cea6 = nullptr;
// FUN_0045D14F / FUN_0045C23E: thiscall, 2 arg. stosu, `ret 8` (sprzata wywolywany).
typedef bool (__thiscall *FnAnimPair)(void* self, short* a, short* b);
static FnAnimPair o_anim_lookup_45d14f = nullptr;
static FnAnimPair o_anim_setup_45c23e  = nullptr;
static void(__thiscall* o_action_loop_46b621)(void*, int) = nullptr;

// zdefiniowana nizej - zrzut tabeli renderu niesionego dobra
static void dump_carry_table_once();

// ============================================================================
// Detour: FUN_00473461 - unit tick (logowanie na wejsciu)
// ============================================================================
static FnUnit0     o_prod_finish = nullptr;   // Faza 3
static FnStockWrite o_stock_write = nullptr;  // Faza 3
static FnCategorize o_categorize = nullptr;   // kategoryzacja dobra
static FnCatBuild   o_catbuild   = nullptr;   // budowa listy goods dla kategorii
static Fn0x419587   o_0x419587_qty = nullptr; // FUN_00419587 oryginalny

// Hook na FUN_0047e381 - rysowanie ikony dobra na mapie / niesionego (case 0xA).
// good 66 (wegiel) nie ma wpisu w tabeli goodgraphics (DAT_00568740, wczytywana
// z goodgraphics.cif) - FUN_0047e381 czytalby -1 i mogl crashowac. Dlatego
// przekierowujemy na good 3 (kamien), ktory ma poprawny wpis.
static FnDrawGoodIcon o_draw_good_icon = nullptr;

// ============================================================================
// Detour: FUN_00473461 - unit tick (logowanie na wejsciu)
// ============================================================================

static void __fastcall hook_unit_tick(void* self, void* edx, int32_t delta)
{
    g_nUnitTick++;

    uint32_t job    = *(uint32_t*)((char*)self + U_JOB);
    uint32_t htype  = house_type_of(self);

    UnitCache* c = nullptr;
    bool isNew = !ucache_get(self, &c);
    if (isNew && g_ucacheN < 512) {
        c = &g_ucache[g_ucacheN++];
        c->unit = self; c->job = 0xFFFFFFFF; c->htype = 0xFFFFFFFF; c->calls = 0;
    }
    if (c) {
        c->calls++;
        bool changed = (c->job != job || c->htype != htype);
        bool interesting = (IsModdedJob(job) || IsModdedHouse(htype));
        bool heartbeat = interesting && (c->calls % 500 == 0);

        if (isNew && g_nUnitTick <= 300) {
            clog("[tick#1] unit=%p job=%u htype=%u (delta=%d)\n",
                 self, job, htype, delta);
        } else if (changed) {
            clog("[tick] unit=%p job=%u->%u htype=%u->%u\n",
                 self, c->job, job, c->htype, htype);
        } else if (heartbeat) {
            uint32_t timer = *(uint32_t*)((char*)self + U_TIMER);
            uint32_t sel   = *(uint32_t*)((char*)self + U_SELGOOD);
            uint8_t  cp    = *((uint8_t*)self + U_CANPROD + ModdedSampleGood());
            clog("[tick#hb] unit=%p job=%u htype=%u timer=%u selgood=%u canprod[%u]=%u\n",
                 self, job, htype, timer, sel, ModdedSampleGood(), cp);
        }
        if (changed || isNew) { c->job = job; c->htype = htype; }
    }

    o_unit_tick(self, edx, delta);
}

// ============================================================================
// Detour: FUN_0046BAD7 - dyspozytor (logowanie na wejsciu)
// ============================================================================

static void __fastcall hook_dispatcher(void* self, void* edx)
{
    g_nDispatcher++;
    uint32_t job = *(uint32_t*)((char*)self + U_JOB);

    if (IsModdedJob(job)) {
        clog("[disp] SMOLARZ unit=%p state+0xACC=%u +0xAB8=%u +0xAD4=%u htype=%u (wywolanie %llu)\n",
             self,
             *(uint32_t*)((char*)self + 0xACC),
             *(uint32_t*)((char*)self + 0xAB8),
             *(uint32_t*)((char*)self + 0xAD4),
             house_type_of(self),
             (unsigned long long)g_nDispatcher);
    } else if (g_nDispatcher % 5000 == 0) {
        clog("[disp#hb] unit=%p job=%u (wywolanie %llu)\n",
             self, job, (unsigned long long)g_nDispatcher);
    }
    o_dispatcher(self, edx);
}

// ============================================================================
// Detour: FUN_0046D53A - potter handler (czy produkcja jest wywolywana?)
// ============================================================================

static void __fastcall hook_potter(void* self, void* edx)
{
    g_nPotter++;
    uint32_t job = *(uint32_t*)((char*)self + U_JOB);
    if (IsModdedJob(job)) {
        clog("[potter] SMOLARZ unit=%p htype=%u (wywolanie %llu)\n",
             self, house_type_of(self), (unsigned long long)g_nPotter);
    } else if (g_nPotter % 5000 == 0) {
        clog("[potter#hb] unit=%p job=%u\n", self, job);
    }
    o_potter(self, edx);
}

// ============================================================================
// Detour: FUN_00473695 - cel przekierowania patcha 614 (>47 -> 0x46BDC1)
// To jest wlasciwy kandydat na "handler produkcji joba 56".
// ============================================================================

static void __fastcall hook_case46bdc1(void* self, void* edx)
{
    g_nCase46BDC1++;
    uint32_t job = *(uint32_t*)((char*)self + U_JOB);
    uint32_t sel = *(uint32_t*)((char*)self + U_SELGOOD);

    if (IsModdedJob(job)) {
        clog("[case46BDC1] SMOLARZ unit=%p htype=%u selgood=%u timer=%u acc=%u (wywolanie %llu)\n",
             self, house_type_of(self), sel,
             *(uint32_t*)((char*)self + U_TIMER),
             *(uint32_t*)((char*)self + 0xACC),
             (unsigned long long)g_nCase46BDC1);
    } else if (g_nCase46BDC1 % 5000 == 0) {
        clog("[case46BDC1#hb] unit=%p job=%u\n", self, job);
    }
    o_case46bdc1(self, edx);
    if (IsModdedJob(job)) {
        clog("[case46BDC1] SMOLARZ PO: unit=%p acc=%u +0x36c=%u +0x374=%u +0xAD0=%u\n",
             self,
             *(uint32_t*)((char*)self + 0xACC),
             *(uint32_t*)((char*)self + 0x36C),
             *(uint32_t*)((char*)self + 0x374),
             *(uint32_t*)((char*)self + 0xAD0));
    }
}

// ============================================================================
// Detour: FUN_0043267F - find owner entry (case38); zwraca NULL → AV na 0x4734C6
// ============================================================================

static void* __fastcall hook_find_owner(void* self, void* edx, uint32_t key)
{
    g_nFindOwner++;
    void* ret = o_find_owner(self, edx, key);

    uint32_t htype = *(uint32_t*)((char*)self + B_HOUSETYPE);

    // Diagnostyka: jednorazowy zrzut tablicy wlascicieli dla smolarni.
    // Pokazuje, jakie wpisy (owner/tribe) budynek faktycznie ma w +0x644.
    if (!g_b644Dumped && IsModdedHouse(htype)) {
        g_b644Dumped = true;
        clog("[owner] DUMP +0x644 htype=%u key=0x%X ret=%p\n", htype, key, ret);
        for (uint32_t i = 0; i < 20; i++) {
            uint32_t v = *(uint32_t*)((char*)self + 0x644 + i * 4);
            if (v)
                clog("   +0x%03X [%02u] = %u (0x%X)\n", 0x644 + i * 4, i, v, v);
        }
    }

    bool interesting = (IsModdedHouse(htype) || ret == nullptr);

    // cache: loguj tylko na zmianie (albo zawsze dla NULL - bezpiecznictwo)
    bool changed = false;
    if (interesting) {
        bool found = false;
        for (uint32_t i = 0; i < g_ocacheN; i++) {
            if (g_ocache[i].bldg == self) {
                if (g_ocache[i].key != key || g_ocache[i].ret != ret) changed = true;
                g_ocache[i].key = key; g_ocache[i].ret = ret;
                found = true; break;
            }
        }
        if (!found && g_ocacheN < 128) {
            g_ocache[g_ocacheN].bldg = self;
            g_ocache[g_ocacheN].key  = key;
            g_ocache[g_ocacheN].ret  = ret;
            g_ocacheN++;
            changed = true;
        }
    }

    if (ret == nullptr) {
        g_nFindOwnerNull++;
        // Inne miejsca wywolujace te funkcje tez dostaja NULL (gra to obsluguje)
        // - logujemy tylko budynki modowane i pierwszych 20, zeby nie zalac logu.
        if (IsModdedHouse(htype) || g_nFindOwnerNull <= 20) {
            clog("[owner] NULL! building=%p key=0x%X htype=%u (licznik=%llu)\n",
                 self, key, htype, (unsigned long long)g_nFindOwnerNull);
        }
    } else if (IsModdedHouse(htype) && changed) {
        uint32_t f8  = *(uint32_t*)((char*)ret + 8);
        uint32_t f12 = *(uint32_t*)((char*)ret + 0xC);
        clog("[owner] SMOLARNIA building=%p key=0x%X ret=%p "
             "[ret+8]=%u (=prawd. 'good') [ret+0xC]=%u (htype=%u)\n",
             self, key, ret, f8, f12, htype);
    }
    return ret;
}

// ============================================================================
// Detour: FUN_0044B910 - dodanie/odejmienie towaru w stocku
// Tu WIDAC produkcje: good 66 z qty>0 = powstal wegiel!
// ============================================================================

static void __fastcall hook_stock_add(void* self, void* edx, int32_t good, int32_t qty)
{
    if (IsModdedGood((uint32_t)good)) {
        if (qty >= 0) { g_nStock66P++; g_sum66P += qty; }
        else          { g_nStock66N++; g_sum66N += qty; }
        clog("[stock] MODDED good=%d qty=%+d stockobj=%p (prod #%llu / zuzyc #%llu, bilans=%lld)\n",
             good, qty, self,
             (unsigned long long)g_nStock66P,
             (unsigned long long)g_nStock66N,
             (long long)(g_sum66P + g_sum66N));
    }
    o_stock_add(self, edx, good, qty);
}

// ============================================================================
// Detoury bramek sciezki produkcji (ktora zatrzymuje smolarnie?)
// Logujemy tylko good==66 (wegiel) lub budynki htype 57 - bez spamu.
// ============================================================================

static uint64_t g_nG42DA65 = 0, g_nG44B58A = 0, g_nG42C977 = 0, g_nG4316F3 = 0, g_nG431DDF = 0;
static uint64_t g_nTick473618 = 0;
// 2026-11-22: osobny licznik dla sondy porownawczej 0x4316F3 (tylko caller
// 0x45FCBD = petla 1..55 w 0x45FC5A, oraz 0x46D351 = petla 1..66 w 0x46D265).
static uint64_t g_nCmpGate = 0;

// 2026-11-19: "tragarz ignoruje wegiel nawet na ziemi" - 0x42DA65 jest bramka
// w 0x41DF91 (podnoszenie obiektu z mapy); gdy zwroci 0, 0x41DF9A kasuje
// [unit+0x1C]/[unit+0x218]/[unit+0x38C] i po cichu przerywa.
// UWAGA: 0x42DA65 ustawia TYLKO AL - gorze EAX to smiec. Dlatego logujemy
// "AL=%d", a nie cale EAX (wczesniejsze "-> 206679808" znaczylo AL=0!).
// Logujemy tez dobra NIEmodowane, ktore tragarz obsluguje (3=kamien, 5=drewno,
// 6=zelazo) - bez tego nie da sie porownac "dziala" z "nie dziala".
static uint64_t g_nG42DA65Log = 0;

static int32_t __fastcall hook_gate_42da65(void* self, void* edx, int32_t good)
{
    int32_t r = o_gate_42da65(self, edx, good);
    g_nG42DA65++;
    if (self && good >= 0 && good < 0x83) {
        uint32_t ujob = *(uint32_t*)((char*)self + U_JOB);
        void*    ret  = __builtin_return_address(0);
        // caller 0x41DF96 = powrot z 0x41DF91 (podniesienie obiektu z mapy).
        // Logujemy TEN przypadek niezaleznie od dobra: jesli dobro wyszlo 0,
        // znaczy ze obiekt na komorce nie jest rozpoznany jako wegiel.
        // 14.12.2026: usunięto gałąź testową dobra 67 (smoła wycofana z moda)
        bool interesting = IsModdedGood((uint32_t)good) ||
                           (ujob == 24 &&
                            (good == 3 || good == 5 || good == 6 || good == 66)) ||
                           ((uintptr_t)ret == 0x41DF96);
        bool log_it = g_nG42DA65Log < 1200;
        if (interesting && log_it) {
            g_nG42DA65Log++;
            // Faza 1.6 (U1): listCount z [0x511200]+p*0x1AE08+0x6928+job*0x400+4
            uint32_t p    = *(uint32_t*)((char*)self + 0x14);
            uintptr_t tb  = *(uintptr_t*)VA_PPRODLIST;
            uint32_t cnt = 0xFFFFFFFF, l0 = 0, l1 = 0, l2 = 0;
            if (tb && p < 0x100 && ujob < 512) {
                uintptr_t sl = tb + (uintptr_t)p * STRIDE_PLIST + OFF_PLIST_JOB + (uintptr_t)ujob * 0x400;
                cnt = *(uint32_t*)(sl + 4);
                l0  = *(uint32_t*)(sl + 0xD8);
                l1  = *(uint32_t*)(sl + 0xDC);
                l2  = *(uint32_t*)(sl + 0xE0);
            }
            uint8_t cp = *((uint8_t*)self + U_CANPROD + (uint32_t)good);
            // 0x42DA65 przy braku miejsca pracy (unit+0xB34 == -1) konczy sie na
            // [pJobs + job*0x88 + 0x83] == 0. Logujemy te flage, zeby od razu
            // widziec, czy po dodaniu wpisu do listy dobr zawodu bramka przejdzie.
            char* jr = job_rec(ujob);
            uint32_t jobflag = jr ? (uint32_t)(uint8_t)jr[0x83] : 0xFFFFFFFFu;
            clog("[gate 42DA65] unit=%p job=%u good=%d AL=%d listCount=%u "
                 "list=[%u,%u,%u] canprod[%d]=%u jobflag=[%u] caller=%p (#%llu)\n",
                 self, ujob, good, (int)(r & 0xFF), cnt, l0, l1, l2, good, cp,
                 jobflag, ret, (unsigned long long)g_nG42DA65);
        }
    }
    return r;
}

// ============================================================================
// 2026-11-20: 0x42DB76(self, good, flag) - "czy jednostka zna/obsluguje dobro".
// Sprawdza [self+0x1E0+good], ale ta tablica ma TYLKO 56 bajtow:
//   memset(self+0x1E0, 0, 0x38) @0x44B1EB  -> dobra 0..55.
// Dla dobra 66 indeks trafia w self+0x222 = 3. bajt status[1], ktory 0x44B226
// wypelnia stalymi 0xB..0xE (gorny bajt zawsze 0). Skutek: bramka ZAWSZE
// odmawia dla wegla, a podniesienie sterty z ziemi (0x435D0B -> 0x435D12)
// konczy sie cicho w 0x435E2C - dokladnie "tragarz ignoruje wegiel".
// Poprawka: dla dobr spoza tablicy (>=56) zarejestrowanych w rejestrze moda
// zwracamy 1 - to odpowiednik wpisu "tablica != 0". Reszta bez zmian.
//
// 2026-11-27: WYJATEK dla dwoch callerow budowy akcji kursora:
//   0x435D0B -> powrot 0x435D10  (obiekt na mapie: sterta/zloze wegla)
//   0x43629D -> powrot 0x4362A2  (budynek: chata smolarza)
// Tam bramka decyduje, czy pokazac akcje 0x1A. Kod 0x1A mapuje sie przez
// tablice 0x4E17C3 (wpis 0x1A -> 0x4E1747 -> push 0x15) na misclogic 21,
// czyli tekst "Zmien ekwipunek" - mimo ze opcode to 0x53 ("zanies").
// Wymuszenie 1 dla dobra 66 dawalo wiec tooltip "Zmien Ekwipunek" na weglu
// (66 to jedyne dobro na granicy, bo dla 0..55 tablica +0x1E0 jest prawdziwa).
// Transport HQ dziala przez planiste 0x45FC5A i nie wola tej bramki
// ([db76] caller=00435d10 tylko), wiec w tych dwoch miejscach oddajemy
// decyzje oryginalowi - rezygnujemy z recznego "zanies" z kursora na weglu.
// ============================================================================
static uint64_t g_nDb76 = 0, g_nDb76Log = 0;

static int32_t __fastcall hook_gate_42db76(void* self, void* edx, int32_t good, int32_t flag)
{
    void* ret = __builtin_return_address(0);
    bool modded  = (self != nullptr && good >= 56 && IsModdedGood((uint32_t)good));
    bool cursor  = ((uintptr_t)ret == 0x435D10 || (uintptr_t)ret == 0x4362A2);

    if (modded && !cursor) {
        g_nDb76++;
        if (g_nDb76Log < 400) {
            g_nDb76Log++;
            uint32_t job = *(uint32_t*)((char*)self + U_JOB);
            unsigned  oob = (unsigned)((uint8_t*)self)[0x1E0 + (uint32_t)good];
            clog("[db76] unit=%p job=%u good=%d flag=%d byte@1E0+good=%u caller=%p -> 1 (#%llu)\n",
                 self, job, good, flag, oob,
                 ret, (unsigned long long)g_nDb76);
        }
        return 1;
    }

    int32_t r = o_gate_42db76(self, edx, good, flag);
    if (modded) {
        g_nDb76++;
        if (g_nDb76Log < 400) {
            g_nDb76Log++;
            uint32_t job = *(uint32_t*)((char*)self + U_JOB);
            unsigned  oob = (unsigned)((uint8_t*)self)[0x1E0 + (uint32_t)good];
            clog("[db76] unit=%p job=%u good=%d flag=%d byte@1E0+good=%u caller=%p -> %d (#%llu)\n",
                 self, job, good, flag, oob,
                 ret, (int)r, (unsigned long long)g_nDb76);
        }
    }
    return r;
}

static int32_t __fastcall hook_gate_44b58a(void* self, void* edx, int32_t good)
{
    int32_t r = o_gate_44b58a(self, edx, good);
    g_nG44B58A++;
    if (IsModdedGood((uint32_t)good)) {
        clog("[gate 44B58A] unit=%p good=%d -> %d (wywolanie %llu)\n",
             self, good, r, (unsigned long long)g_nG44B58A);
    }
    return r;
}

static int32_t __fastcall hook_gate_42c977(void* self, void* edx)
{
    int32_t r = o_gate_42c977(self, edx);
    g_nG42C977++;
    if (r == 0 && g_nG42C977 % 3000 == 0) {
        clog("[gate 42C977] unit=%p job=%u -> 0 (hibernacja? wywolanie %llu)\n",
             self, *(uint32_t*)((char*)self + U_JOB), (unsigned long long)g_nG42C977);
    }
    return r;
}

static int32_t __fastcall hook_gate_4316f3(void* self, void* edx, int32_t good, int32_t flag)
{
    int32_t r = o_gate_4316f3(self, edx, good, flag);
    g_nG4316F3++;
    if (IsModdedGood((uint32_t)good)) {
        // 2026-11-18: adres wywolujacego - pozwala ustalic, ktora sciezka
        // (0x46D34C = petla 0x46D265, czy cos innego) pyta o wegiel.
        void* ret = __builtin_return_address(0);
        clog("[gate 4316F3 REVMap] building=%p htype=%u good=%d flag=%d -> %d caller=%p (wywolanie %llu)\n",
             self, *(uint32_t*)((char*)self + B_HOUSETYPE), good, flag, r, ret,
             (unsigned long long)g_nG4316F3);
    } else {
        // 2026-11-22 (porownanie piekarnia vs chata smolarza): dla dobr < 66
        // logujemy TYLKO dwie petle wyboru dobra, bo tylko one decyduja o transporcie:
        //   0x45FCBD - galaz B w 0x45FC5A, petla dobr 1..55 (limit 0x2CB0)
        //   0x46D351 - petla dobr 1..66 w 0x46D265 (patch 0x6D386: 0x37 -> 0x42)
        uintptr_t ret = (uintptr_t)__builtin_return_address(0);
        if ((ret == 0x45FCBD || ret == 0x46D351) && g_nCmpGate < 5000) {
            g_nCmpGate++;
            clog("[cmp-gate] caller=%p htype=%u good=%d flag=%d -> %d\n",
                 (void*)ret, *(uint32_t*)((char*)self + B_HOUSETYPE), good, flag, r);
        }
    }
    return r;
}

// --- Faza 1.6: rozwiazanie kolizji przy good 66 ------------------------------
// 431DDF loguje: smolarnie (htype 57, KAŻDE dobro), good 66 z dowolnego
// budynku (dostawa do magazynu = U3) + probke piekarni/mlyna (htype 13/14)
// jako wzorzec dzialania vanilla.
// slotR = revmap[good] czytane jako BAJT (S1: mapa bajtowa 127, 0xFF = brak).
// Dla towarow specjalnych 18-22 oryginal 431F37 czyta revmap[16]/[17] przez
// stuby S1b - prawdziwy slot widac wtedy w logu [g431CED].
static uint64_t g_nG431CED = 0, g_nG431F37 = 0;
static uint32_t g_smpCED1314 = 0, g_smpCED79 = 0, g_smpDDF1314 = 0;

static int32_t __fastcall hook_gate_431ddf(void* self, void* edx, int32_t good)
{
    int32_t r = o_gate_431ddf(self, edx, good);
    g_nG431DDF++;
    uint32_t htype = *(uint32_t*)((char*)self + B_HOUSETYPE);
    bool log = (IsModdedHouse(htype) || IsModdedGood((uint32_t)good));
    if (!log && (htype == 13 || htype == 14) && g_smpDDF1314 < 300) {
        log = true; g_smpDDF1314++;
    }
    if (log) {
        uint32_t slotR = 0xFFFFFFFF;
        int32_t  stock = -1;
        uint32_t field0 = 0, mult = 1, req = 0;
        char* rec = house_rec(htype);
        if (rec && good >= 0 && good < (int32_t)REVMAP_BYTES) {
            // 2026-11-26 (S1): revmap[] jest mapa BAJTOWA 127 wpisow, 0xFF = brak.
            // Stary odczyt dword (+0x37C+good*4) po S1 zwracal smieci z 4 bajtow.
            int32_t sByte = (int32_t)(int8_t)rec[OFF_REV_MAP + (size_t)good];
            slotR = (sByte < 0) ? 0xFFFFFFFFu : (uint32_t)sByte;
            if (slotR < 122)
                stock = (int32_t)*(uint32_t*)((char*)self + OFF_STOCK_CNT + (size_t)slotR * 4);
            // 2026-11-18 (H4): dokladna wartosc wymagana - WOLAMY oryginal
            // FUN_00431CED przez trampoline (moja replika mnoznika byla bledna:
            // [0x510BC4]+0x5D200 nie jest staly w czasie).
            if (slotR < 122 && o_gate_431ced != nullptr) {
                field0 = *(uint32_t*)(rec + 0x68 + (size_t)slotR * 12);
                req = (uint32_t)o_gate_431ced(self, nullptr, (int32_t)slotR);
                mult = (field0 > 0) ? (req / field0) : 0;
            }
        }
        clog("[g431DDF] bldg=%p htype=%u good=%d slotR=%d stock=%d field0=%u mult=%u req=%d -> %d caller=%p (#%llu)\n",
             self, htype, good, (int32_t)slotR, stock, field0, mult, (int32_t)req, r,
             __builtin_return_address(0), (unsigned long long)g_nG431DDF);
    }
    return r;
}

// FUN_00431CED - wymagana ilosc = house_types[htype].field_0x68[slot].dword0 * mult
// (mult z [0x510BC4]+0x5d200: 1->2, 2->5, inaczej 1). Log: surowe pola + wynik.
static int32_t __fastcall hook_gate_431ced(void* self, void* edx, int32_t slot)
{
    int32_t r = o_gate_431ced(self, edx, slot);
    g_nG431CED++;
    uint32_t htype = *(uint32_t*)((char*)self + B_HOUSETYPE);
    bool log = IsModdedHouse(htype);
    if (!log && (htype == 13 || htype == 14) && g_smpCED1314 < 150) { log = true; g_smpCED1314++; }
    if (!log && htype >= 7 && htype <= 9 && g_smpCED79 < 50)        { log = true; g_smpCED79++; }
    if (log) {
        uint32_t raw0 = 0, raw1 = 0;
        char* rec = house_rec(htype);
        if (rec && slot >= 0 && slot < 122) {
            raw0 = *(uint32_t*)(rec + 0x68 + (size_t)slot * 12);
            raw1 = *(uint32_t*)(rec + 0x68 + (size_t)slot * 12 + 4);
        }
        clog("[g431CED] bldg=%p htype=%u slot=%d field0=%u field1=%d -> req=%d (#%llu)\n",
             self, htype, slot, raw0, (int32_t)raw1, r,
             (unsigned long long)g_nG431CED);
    }
    return r;
}

// ============================================================================
// Diagnostyka stosow wegla (HANDOFF-2026-11-08-ANALIZA-STOSOW-WEGLA)
//
// Rekord dobra: baza [0x511420], stride 0xD0. Parser FUN_0041592E wypelnia:
//   +0x20 landscapetype       +0x24 indeks wpisu rejestru typow krajobrazu
//   +0x30 isInputGood         +0x34 landscapeToHarvest
//   +0x38 landscapeToPickup   +0x3C landscapeToStore
// Pole +0x24 = FUN_0047FEF0(landscapetype, 1). Gdy typ nie jest jeszcze
// zarejestrowany, funkcja zwraca -1, a parser NIE sprawdza wyniku. Konsumenci
// licza wtedy array + (-1)*0x8C, czyli czytaja smieci jako typ krajobrazu.
// Dlatego logujemy +0x24 i replikujemy lookup (rejestr: count @0x568C20,
// wsk. tablicy @0x568C24, stride wpisu 0x8C, dopasowanie po +0x38).
// ============================================================================

static const uintptr_t VA_GOOD_RECORDS    = 0x511420;
static const size_t    STRIDE_GOOD_RECORD = 0xD0;
static const uintptr_t VA_LT_REG_COUNT    = 0x568C20;
static const uintptr_t VA_LT_REG_ARRAY    = 0x568C24;
static const size_t    STRIDE_LT_ENTRY    = 0x8C;
static const uint32_t  OFF_LT_ENTRY_TYPE  = 0x38;

static const uint32_t OFF_GOOD_LANDSCAPETYPE = 0x20;
static const uint32_t OFF_GOOD_LT_ENTRY      = 0x24;
static const uint32_t OFF_GOOD_IS_INPUT      = 0x30;
static const uint32_t OFF_GOOD_HARVEST       = 0x34;
static const uint32_t OFF_GOOD_PICKUP        = 0x38;
static const uint32_t OFF_GOOD_STORE         = 0x3C;

static bool diag_readable(const void* p, size_t n)
{
    if (!p || n == 0) return false;
    MEMORY_BASIC_INFORMATION mbi;
    if (VirtualQuery(p, &mbi, sizeof(mbi)) == 0) return false;
    if (mbi.State != MEM_COMMIT) return false;
    if (mbi.Protect & (PAGE_NOACCESS | PAGE_GUARD)) return false;
    uintptr_t lo = (uintptr_t)p;
    uintptr_t hi = (uintptr_t)mbi.BaseAddress + mbi.RegionSize;
    return lo + n <= hi;
}

// Replikacja FUN_0047FEF0(type, 1): zwraca indeks wpisu rejestru, -1 gdy
// typu nie ma, -2 gdy rejestr jest pusty lub nieczytelny.
static int32_t diag_lt_lookup(uint32_t type, const char** baseName)
{
    if (baseName) *baseName = "brak";
    uint32_t cnt = *(uint32_t*)VA_LT_REG_COUNT;
    if (cnt == 0 || cnt > 0x1000) return -2;

    // [0x568C24] to wskaznik na tablice wpisow; jesli nieczytelny, sprawdzamy
    // wariant "tablica lezy pod samym adresem" (bezpiecznik diagnostyczny).
    char* base = (char*)*(void**)VA_LT_REG_ARRAY;
    const char* name = "[0x568C24]";
    if (!diag_readable(base, (size_t)cnt * STRIDE_LT_ENTRY)) {
        base = (char*)VA_LT_REG_ARRAY;
        name = "@0x568C24";
        if (!diag_readable(base, (size_t)cnt * STRIDE_LT_ENTRY)) return -2;
    }
    if (baseName) *baseName = name;
    for (uint32_t i = 0; i < cnt; i++) {
        if (*(uint32_t*)(base + (size_t)i * STRIDE_LT_ENTRY + OFF_LT_ENTRY_TYPE) == type)
            return (int32_t)i;
    }
    return -1;
}

static void diag_good_landscape(const char* tag, uint32_t good)
{
    char** tblp = (char**)VA_GOOD_RECORDS;
    if (!diag_readable(tblp, sizeof(char*)) || !*tblp ||
        !diag_readable(*tblp + (size_t)good * STRIDE_GOOD_RECORD, STRIDE_GOOD_RECORD)) {
        clog("[good%u] %s: rekord dobra niedostepny (baza 0x%X)\n",
             good, tag, (unsigned)VA_GOOD_RECORDS);
        return;
    }
    char* rec        = *tblp + (size_t)good * STRIDE_GOOD_RECORD;
    uint32_t lt      = *(uint32_t*)(rec + OFF_GOOD_LANDSCAPETYPE);
    int32_t  ltEntry = *(int32_t*)(rec + OFF_GOOD_LT_ENTRY);
    uint32_t isInput = *(uint32_t*)(rec + OFF_GOOD_IS_INPUT);
    uint32_t harv    = *(uint32_t*)(rec + OFF_GOOD_HARVEST);
    uint32_t pick    = *(uint32_t*)(rec + OFF_GOOD_PICKUP);
    uint32_t store   = *(uint32_t*)(rec + OFF_GOOD_STORE);
    const char* baseName = "brak";
    int32_t found = diag_lt_lookup(lt, &baseName);
    clog("[good%u] %s: landscapetype=%u entry(+0x24)=%d lookup=%d(base=%s) "
         "isInput=0x%02X harvest=%u pickup=%u store=%u\n",
         good, tag, lt, ltEntry, found, baseName,
         isInput & 0xFF, harv, pick, store);
}

// FUN_00431F37 - revmap[good] (oryginal bez boundsu - good 66 czyta +0x484!)
//
// BUG (znaleziony 22.10.2026): tablica revmap w rekordzie house_type ma tylko
// 66 wpisow (dobra 0..65). Dla dobra 66 odczyt trafia w pole +0x484, czyli
// LICZNIK listy "logicproduction". Skutek: KAZDE dobro >= 66 mapuje sie na
// slot rowny liczbie produktow (zwykle 1) w KAZDYM budynku - np. wegiel
// trafial do piekarni do slotu 1, ktory jest slotem MAKI ("wegiel zamienia
// sie w make").
//
// Strażnik: dziala tylko dla dobr >= 66. Sprawdza, czy zwrocony slot
// faktycznie przechowuje to dobro wg tablicy logicstock tego htype
// (count @ +0x60, wpisy {good, qty, flag} po 12 bajtow od +0x64).
// Jesli nie - zwraca -1 (budynek nie przyjmuje tego dobra).
//   chata smolarza (ht 57): slot1 -> good 66  -> przepuszcza (poprawnie)
//   piekarnia      (ht 13): slot1 -> good 11  -> blokuje
static int32_t __fastcall hook_gate_431f37(void* self, void* edx, int32_t good)
{
    // Dobra >= REVMAP_COUNT (wegiel i nowe surowce) leza poza revmap[] (66 wpisow,
    // 0..65). Skanujemy logicstock budynku uniwersalnie, zamiast czytac poza tablica.
    if (good >= (int32_t)REVMAP_COUNT) {
        g_nG431F37++;
        uint32_t htype = *(uint32_t*)((char*)self + B_HOUSETYPE);
        char* rec = house_rec(htype);
        if (rec) {
            uint32_t cnt = *(uint32_t*)(rec + OFF_STOCK_LIST);
            for (uint32_t i = 0; i < cnt; i++) {
                if (*(int32_t*)(rec + OFF_STOCK_LIST + 4 + (size_t)i * STOCK_ENTRY_SIZE) == good) {
                    clog("[g431F37] universal: bldg=%p htype=%u good=%d -> slot=%u\n", self, htype, good, i);
                    return (int32_t)i;
                }
            }
        }
        clog("[g431F37] universal: bldg=%p htype=%u good=%d -> NOT FOUND\n", self, htype, good);
        return -1;
    }

    int32_t r = o_gate_431f37(self, edx, good);
    g_nG431F37++;

    if (IsModdedGood((uint32_t)good)) {
        clog("[g431F37] bldg=%p htype=%u good=%d -> slot=%d (#%llu)\n",
             self, *(uint32_t*)((char*)self + B_HOUSETYPE), good, r,
             (unsigned long long)g_nG431F37);
    }

    if (!g_good66Dumped) {
        g_good66Dumped = true;
        const ModdedGood* p = g_modGoodN ? &g_modGoods[0] : nullptr;
        uint32_t sample = p ? p->good : GOOD_COAL;
        void** gga = (void**)0x568740;
        intptr_t pal = -1;
        if (gga && *gga) pal = *(intptr_t*)((char*)*gga + sample * 4);
        diag_good_landscape("bramka431F37", sample);
        clog("[good%u] palette=%p (basePal=%p)\n", sample, (void*)pal, (void*)*gga);
    }

    // Patch tabeli renderu niesienia (0x512750, stride 0x184): dla kazdego dobra
    // z rejestru kopiujemy wpis carry_source -> carry_type i ustawiamy +0x10 = good.
    // Dawniej zaszyte: carry_type 19 (sterta wegla), carry_source 20 (zelazo).
    if (g_modGoodsLoaded) {
        void** tbl = (void**)0x512750;
        if (tbl && *tbl) {
            char* base = (char*)*tbl;
            for (uint32_t i = 0; i < g_modGoodN; i++) {
                if (g_tablePatchMask & (1u << i)) continue;   // juz zalatwiony
                const ModdedGood& g = g_modGoods[i];
                // FIX S2-1 (20.12): wpisy z carry_type/carry_source == 0 nie maja
                // jawnej tabeli niesienia - POMIJAMY. Wcześniej dst=src=rekord 0:
                // "self-copy" + stemplik +0x10=good na bazowym rekordzie (korupcja
                // rekordu 0 = good 70 na końcu pętli) oraz BRAK ramek niesienia dla
                // dobr 67..69 -> tragarze "sunący" po mapie i kandydat w crashu
                // (log 20.12: [table] good=67..70: typ 0 <- 0).
                if (g.carryType == 0 || g.carrySource == 0) {
                    g_tablePatchMask |= (1u << i);
                    clog("[table] good=%u: pomijam tabele niesienia (carry_type/source=0)\n",
                         g.good);
                    continue;
                }
                char* dst = base + g.carryType * 0x184;
                char* src = base + g.carrySource * 0x184;
                if (src[0] != 0) {
                    memcpy(dst, src, 0x184);
                    *(uint32_t*)(dst + 0x10) = g.good;
                    clog("[table] good=%u: typ %u <- %u (first=%d)\n",
                         g.good, g.carryType, g.carrySource, dst[0]);
                    g_tablePatchMask |= (1u << i);
                    continue;
                }
                // zrodlo puste: jesli tablica ma juz jakies wpisy, kopiuj z typu 0
                int filled = 0;
                for (int t = 0; t < 88; t++) if (base[t * 0x184] != 0) filled++;
                if (dst[0] != 0) {                            // wpis juz poprawny
                    g_tablePatchMask |= (1u << i);
                } else if (filled > 0) {
                    memcpy(dst, base, 0x184);
                    *(uint32_t*)(dst + 0x10) = g.good;
                    clog("[table] good=%u: MANUAL typ %u <- typ 0 (first=%d)\n",
                         g.good, g.carryType, (unsigned char)dst[0]);
                    g_tablePatchMask |= (1u << i);
                }
            }
            static uint64_t tb_cnt = 0;
            if (g_tablePatchMask != ((g_modGoodN >= 32) ? 0xFFFFFFFFu : ((1u << g_modGoodN) - 1u))
                && (++tb_cnt % 5000 == 0)) {
                clog("[table] czekam na tabele 0x512750 (mask=0x%X, n=%u)\n",
                     g_tablePatchMask, g_modGoodN);
            }
        }
    }
    return r;
}

// ============================================================================
// Detour: FUN_0045c94b (0x45C94B) - lookup carry animation slot for good.
// Jesli dobro modowane nie ma slotu w 4 wpisach, wypelniamy pusty slot.
// ============================================================================
static int __thiscall hook_carry_lookup_45c94b(void* self, int good)
{
    g_carryLookupCalls++;
    
    int* slots = (int*)((char*)self + 0xAF4);  // [0]=good0, [1]=count0, [2]=good1, [3]=count1, ...
    
    // log ALL calls
    if (IsModdedGood((uint32_t)good) || g_carryLookupCalls < 20) {
        clog("[carryLookup] #%d unit=%p good=%d slots: ", g_carryLookupCalls, self, good);
        for (int i = 0; i < 4; i++) {
            clog("%d:(g=%d c=%d) ", i, slots[i*2], slots[i*2+1]);
        }
        clog("\n");
    }
    
    for (int i = 0; i < 4; i++) {
        if (slots[i * 2] == good && slots[i * 2 + 1] >= 1) {
            return i;  // found
        }
    }
    // not found - dla dobr modowanych wypelniamy pierwszy pusty slot
    if (IsModdedGood((uint32_t)good)) {
        for (int i = 0; i < 4; i++) {
            if (slots[i * 2] == 0) {  // empty slot
                slots[i * 2] = good;
                slots[i * 2 + 1] = 100;  // count = 100 (required by FUN_0045caa8)
                clog("[carrySlot] populated slot %d for good=%d (unit=%p)\n", i, good, self);
                return i;
            }
        }
    }
    return -1;  // not found, no empty slot
}

// ============================================================================
// Detour: FUN_0046b621 (0x46B621) - main action loop.
// Naprawa animacji niesienia węgla: dla smolarza niosącego węgiel,
// tymczasowo zerujemy +0xAD4 (blokuje ścieżkę kat 5), wypełniamy slot carry
// (+0xAF4/+0xAF8, count=100) i ustawiamy +0xAD0=66. Oryginał wtedy przechodzi
// przez FUN_0045C94b → FUN_0045caa8 → FUN_0045c62b → animacja niesienia.
// Po powrocie przywracamy +0xAD4 (dostawa musi działać dalej).
// ============================================================================
static void __fastcall hook_action_loop_46b621(void* self, void* edx, int param_1)
{
    // Zabezpieczenie: self == nullptr podczas inicjalizacji gry
    if (self == nullptr) {
        o_action_loop_46b621(self, param_1);
        return;
    }

    g_actionLoopCalls++;
    uint32_t job = *(uint32_t*)((char*)self + U_JOB);
    uint32_t ad0 = *(uint32_t*)((char*)self + 0xAD0);
    uint32_t ad4 = *(uint32_t*)((char*)self + 0xAD4);
    bool saved_ad4 = false;
    uint32_t orig_ad4 = 0;

    // Logowanie kazdego modowanego zawodu (diagnostyka)
    const ModdedGood* mg = FindModdedGoodByJob(job);
    if (mg) {
        clog("[anim] MODDED unit=%p job=%u good=%u ad0=%u ad4=%u param=%d\n",
             self, job, mg->good, ad0, ad4, param_1);
    }

    if (mg && (ad0 == mg->good || ad4 == mg->good)) {
        const uint32_t mgood = mg->good;
        orig_ad4 = ad4;
        saved_ad4 = true;

        // Wypelnij slot carry dla dobra modowanego (count=100)
        int* slots = (int*)((char*)self + 0xAF4);
        int empty = -1;
        bool already = false;
        for (int i = 0; i < 4; i++) {
            if (slots[i * 2] == (int)mgood && slots[i * 2 + 1] >= 1) { already = true; break; }
            if (slots[i * 2] == 0 && empty < 0) empty = i;
        }
        if (!already && empty >= 0) {
            slots[empty * 2] = (int)mgood;
            slots[empty * 2 + 1] = 100;
            clog("[anim] slot %d wypelniony dla good=%u (unit=%p)\n", empty, mgood, self);
        }

        // Ustaw +0xAD0 = produkowane dobro
        if (ad0 != mgood) {
            *(uint32_t*)((char*)self + 0xAD0) = mgood;
        }

        // Zeruj +0xAD4 żeby ścieżka kat 5 była osiągalna (oryginał ma +0xAD4!=0 → idzie do dostawy)
        *(uint32_t*)((char*)self + 0xAD4) = 0;

        clog("[anim] przygotowano good=%u: ad0=%u ad4=0 (unit=%p)\n",
             mgood, *(uint32_t*)((char*)self + 0xAD0), self);
    }

    // call original via MinHook trampoline (avoids recursion)
    o_action_loop_46b621(self, param_1);

    // Przywróć +0xAD4 jeśli był zapisany
    if (saved_ad4) {
        *(uint32_t*)((char*)self + 0xAD4) = orig_ad4;
    }
}

// ============================================================================
// Detour: 0x46B696 - wywoluje 0x42D575 (carry render) gdy [unit+0xAD4]==0.
// To jest BRAMA do carry render. Logujemy, czy smolarz tutaj trafia.
// ============================================================================
static void __fastcall hook_gate_46b696(void* self, void* edx, int a)
{
    // Zabezpieczenie: self == nullptr podczas inicjalizacji gry
    if (self == nullptr) {
        // wywolujemy oryginalna logike bez trampoliny (nie ma o_gate_46b696)
        // 0x46B696 to wewnetrzna brama, nie ma oryginalnej funkcji do wywolania
        // tylko sprawdzamy warunek i ewentualnie wywolujemy carry_render przez trampoline
        uint32_t ad4 = 0;  // nie wiemy, zakladamy 0
        if (ad4 == 0 && o_carry_render_42d575 != nullptr) {
            o_carry_render_42d575(self, a);
        }
        return;
    }

    // self = unit (ESI), a = param (push edx w caller)
    // sprawdzamy [self+0xAD4] - czy == 0?
    uint32_t ad4 = *(uint32_t*)((char*)self + 0xAD4);
    uint32_t ad0 = *(uint32_t*)((char*)self + 0xAD0);
    if (IsModdedGood(ad0)) {
        clog("[gate46B696] unit=%p ad4=%u ad0=%u (dobro modowane) call_carry_render=%s\n",
             self, ad4, ad0, (ad4 == 0) ? "TAK (ad4==0)" : "NIE (ad4!=0)");
    }
    // oryginalna logika: if (ad4 == 0) call 0x42D575
    if (ad4 == 0 && o_carry_render_42d575 != nullptr) {
        o_carry_render_42d575(self, a);
    }
}

// ============================================================================
// Detour: FUN_004760BF - inicjacja podniesienia/niesienia dobra przez jednostke.
// SYGNATURA: thiscall, ZERO argumentow stosu (konczy sie `ret`, nie `ret N`).// TYLKO LOG - zero modyfikacji stanu gry (poprzednia wersja z 4 arg. rozjechala
// stos i powodowala crash przy starcie).
// ============================================================================
static void __thiscall hook_pickup_4760bf(void* self)
{
    if (self == nullptr) { o_pickup_4760bf(self); return; }

    uint32_t sel     = *(uint32_t*)((char*)self + 0x1C);
    uint32_t job     = *(uint32_t*)((char*)self + 0x18);
    uint32_t atomic_ = *(uint32_t*)((char*)self + 0x0C);
    uint32_t ad0     = *(uint32_t*)((char*)self + 0xAD0);
    uint32_t ad4     = *(uint32_t*)((char*)self + 0xAD4);

    // 2026-11-19: POPRZEDNI FILTR NAS OSLEPIAL. Logowal tylko 30 pierwszych
    // wywolan w calej sesji (+ dobra modowane). Te 30 zjadali rolnicy (job 18),
    // wiec podnoszenia drewna (5) przez tragarza nie bylo widac wcale.
    // Teraz: tragarz (job 24) logowany ZAWSZE, z limitem 300 linii.
    static uint64_t nPickup24 = 0;
    bool logJob24 = (job == 24 && nPickup24 < 300);
    if (job == 24) nPickup24++;

    o_pickup_4760bf(self);

    // logujemy tylko wybrane dobra (modowane) albo pierwsze 30 wywolan dowolnych
    static int nPickup = 0;
    nPickup++;
    if (logJob24 || IsModdedGood(sel) || IsModdedGood(ad4) || nPickup <= 30) {
        clog("[pickup] unit=%p sel=%u job=%u atomic=%u | PRZED ad0=%u ad4=%u | "
             "PO ad0=%u ad4=%u caller=%p\n",
             self, sel, job, atomic_, ad0, ad4,
             *(uint32_t*)((char*)self + 0xAD0), *(uint32_t*)((char*)self + 0xAD4),
             __builtin_return_address(0));
    }
}

// ============================================================================
// Detour: FUN_0042CEA6 - zwraca pare klatek animacji niesienia.
// SYGNATURA: thiscall, ZERO argumentow stosu, zwraca int*.
//   - jednostka W budynku: klatki z rekordu budynku (0x54C) / 0x437851 / 0x4411CA
//   - jednostka POZA budynkiem: [0x510BF0] + [unit+0xC]*0x58 + 0x12  <- para short
// To jest miejsce, ktore decyduje, czy niesione dobro ma animacje.
// TYLKO LOG.
// ============================================================================
static int* __thiscall hook_carry_frames_42cea6(void* self)
{
    if (self == nullptr) return o_carry_frames_42cea6(self);

    uint32_t ad4 = *(uint32_t*)((char*)self + 0xAD4);
    uint32_t ad0 = *(uint32_t*)((char*)self + 0xAD0);

    int* ret = o_carry_frames_42cea6(self);

    // logujemy tylko gdy jednostka cos niesie (ad4 != 0) - inaczej zalew logu
    if (ad4 == 0) return ret;

    // przy pierwszym niesieniu zrzucamy tabele renderu (budowana po zaladowaniu danych)
    dump_carry_table_once();

    // deduplikacja: (unit, ad4, atomic, wartosc) - max 96 roznych kombinacji
    uint32_t atomic_ = *(uint32_t*)((char*)self + 0x0C);
    uint32_t job     = *(uint32_t*)((char*)self + 0x18);
    uint16_t v0 = ret ? *(uint16_t*)((char*)ret + 0) : 0xFFFF;
    uint16_t v1 = ret ? *(uint16_t*)((char*)ret + 2) : 0xFFFF;

    struct Key { void* u; uint32_t ad4, atomic_, job; uint16_t a, b; };
    static Key seen[96];
    static int nSeen = 0;
    Key k = { self, ad4, atomic_, job, v0, v1 };
    for (int i = 0; i < nSeen; i++) {
        if (seen[i].u == k.u && seen[i].ad4 == k.ad4 && seen[i].atomic_ == k.atomic_
            && seen[i].job == k.job && seen[i].a == k.a && seen[i].b == k.b) return ret;
    }
    if (nSeen < 96) seen[nSeen++] = k;

    uint32_t base = *(uint32_t*)0x510BF0;
    clog("[frames] unit=%p job=%u atomic=%u ad0=%u ad4=%u -> ret=%p (base=0x%08X +%u*0x58+0x12) v0=%u v1=%u%s\n",
         self, job, atomic_, ad0, ad4, ret, base, atomic_, v0, v1,
         (v0 == 0 && v1 == 0) ? "  <<< PUSTE (brak animacji!)" : "");
    return ret;
}

// ============================================================================
// Detour: FUN_0045D14F - szuka wariantu animacji niesienia (thiscall, 2 arg., ret 8).
// TYLKO LOG zwrotki: jesli dla wegla zwraca 0, to lookup animacji nie znajduje wpisu.
// ============================================================================
static bool __thiscall hook_anim_lookup_45d14f(void* self, short* a, short* b)
{
    if (self == nullptr) return o_anim_lookup_45d14f(self, a, b);

    uint32_t ad4 = *(uint32_t*)((char*)self + 0xAD4);
    short ia = a ? *a : -1, ib = b ? *b : -1;

    bool r = o_anim_lookup_45d14f(self, a, b);

    static int n = 0; n++;
    static int nModded = 0;
    if (IsModdedGood(ad4)) nModded++;
    if ((IsModdedGood(ad4) && nModded <= 60) || n <= 40) {
        clog("[d14f] ad4=%u in=(%d,%d) -> ret=%d%s\n", ad4, ia, ib, (int)r,
             (IsModdedGood(ad4) && !r) ? "  <<< MODDED: BRAK WARIANTU" : "");
    }
    return r;
}

// ============================================================================
// Detour: FUN_0045C23E - wlasciwy setup sprite'a niesienia (thiscall, 2 arg., ret 8).
// TYLKO LOG zwrotki: ret=0 oznacza, ze animacja NIE zostala ustawiona.
// ============================================================================
static bool __thiscall hook_anim_setup_45c23e(void* self, short* a, short* b)
{
    if (self == nullptr) return o_anim_setup_45c23e(self, a, b);

    uint32_t ad4 = *(uint32_t*)((char*)self + 0xAD4);
    short ia = a ? *a : -1, ib = b ? *b : -1;

    bool r = o_anim_setup_45c23e(self, a, b);

    static int n = 0; n++;
    static int nModded = 0;
    if (IsModdedGood(ad4)) nModded++;
    if ((IsModdedGood(ad4) && nModded <= 60) || n <= 40) {
        clog("[c23e] ad4=%u in=(%d,%d) -> ret=%d stan368=%u%s\n", ad4, ia, ib, (int)r,
             *(uint32_t*)((char*)self + 0x368),
             (IsModdedGood(ad4) && !r) ? "  <<< MODDED: SETUP ODRZUCONY" : "");
    }
    return r;
}

// ============================================================================
// Jednorazowy zrzut tabeli renderu niesionego dobra (0x512750, stride 0x184).
// entry+0x00 = flaga "wpis istnieje", entry+0x10 = good.
// To ta tabela decyduje, czy niesiony przedmiot jest w ogole rysowany.
// ============================================================================
static void dump_carry_table_once()
{
    static bool done = false;
    if (done) return;
    done = true;

    uint32_t base = *(uint32_t*)0x512750;
    clog("[table] base=0x%08X (0x512750)\n", base);
    if (base == 0) { clog("[table] BRAK TABLICY\n"); return; }

    for (int t = 0; t < 24; t++) {
        unsigned char* e = (unsigned char*)(base + (uint32_t)t * 0x184);
        clog("[table] type %2d: f00=%u f04=%u f08=%u f0C=%u good10=%u\n",
             t, *(uint32_t*)(e + 0x00), *(uint32_t*)(e + 0x04),
             *(uint32_t*)(e + 0x08), *(uint32_t*)(e + 0x0C),
             *(uint32_t*)(e + 0x10));
    }

    // DIAG: read DAT_00569274 (render context) fields
    uint32_t rc = *(uint32_t*)0x569274;
    clog("[diag] DAT_00569274 = 0x%08X\n", rc);
    if (rc != 0) {
        clog("[diag] *rc (tribe?) = %u, rc+4 (mode?) = %u, rc+0xe1 = %u\n",
             *(uint32_t*)rc, *(uint32_t*)(rc+4), *(uint8_t*)(rc+0xe1));
    }

    // Diagnostyka: pokaz wpisy renderu dla dobr z rejestru INI (bez zaszytego typu).
    for (uint32_t i = 0; i < g_modGoodN; i++) {
        const ModdedGood& g = g_modGoods[i];
        unsigned char* e = (unsigned char*)(base + (uint32_t)g.carryType * 0x184);
        clog("[table] good=%u typ=%u: f00=%u f04=%u f08=%u f0C=%u good10=%u\n",
             g.good, g.carryType,
             *(uint32_t*)(e + 0x00), *(uint32_t*)(e + 0x04),
             *(uint32_t*)(e + 0x08), *(uint32_t*)(e + 0x0C),
             *(uint32_t*)(e + 0x10));
    }
}
static void __thiscall hook_carry_render_42d575(void* self, int param)
{
    uint32_t carried = *(uint32_t*)((char*)self + 0xAD0);
    uint32_t job = *(uint32_t*)((char*)self + U_JOB);
    uint32_t htype = house_type_of(self);
    if (IsModdedGood(carried) || IsModdedJob(job) || IsModdedGood((uint32_t)param)) {
        clog("[carry] unit=%p job=%u htype=%u carried=%u param=%d ad4=%u\n",
             self, job, htype, carried, param, *(uint32_t*)((char*)self + 0xAD4));
    }
    o_carry_render_42d575(self, param);
}

// Alternatywny tick +0xAB8==0x5A (sasiad 473461) - czy smolarz w ogole tu wchodzi?
static void __fastcall hook_tick_473618(void* self, void* edx, int32_t delta)
{
    g_nTick473618++;
    uint32_t job = *(uint32_t*)((char*)self + U_JOB);
    if (IsModdedJob(job)) {
        clog("[tick473618] SMOLARZ unit=%p htype=%u delta=%d (wywolanie %llu)\n",
             self, house_type_of(self), delta, (unsigned long long)g_nTick473618);
    }
    o_tick_473618(self, edx, delta);
}

// ============================================================================
// Faza 3 - hooki lancucha zakonczenia produkcji
// ============================================================================

static uint64_t g_nSetAction = 0, g_nProdFinish = 0, g_nStockWrite = 0;

// 45C17B(unit, actionId, param): actionId = rec[+0x4C]; zwraca 0 gdy whitelista
// joba (byte[jobRec+0x24+actionId]) == 0. Dla smolarza actionId = 38.
static int32_t __fastcall hook_set_action(void* self, void* edx, int32_t actionId, int32_t param)
{
    g_nSetAction++;
    int32_t r = o_set_action(self, edx, actionId, param);
    uint32_t job = *(uint32_t*)((char*)self + U_JOB);
    if (IsModdedJob(job) || actionId == 6 || actionId == 0x16 || IsModdedGood((uint32_t)param)) {
        uint32_t jobRecOff = 0x24 + (uint32_t)actionId;
        uint32_t allow = 0xFF;   // 0xFF = actionId poza rekordem joba
        char* jr = job_rec(job);
        if (jr && actionId >= 0 && actionId < 100) allow = *(uint8_t*)(jr + jobRecOff);
        clog("[setAction] SMOLARZ unit=%p actionId=%d allow=%u param=%d -> %d"
             " | ab8=%u abc=%u ac0=%u ac8=%u ad0=%u\n",
             self, actionId, allow, param, r,
             *(uint32_t*)((char*)self + 0xAB8),
             (uint32_t)*(uint8_t*)((char*)self + 0xABC),
             *(uint32_t*)((char*)self + 0xAC0),
             *(uint32_t*)((char*)self + 0xAC8),
             *(uint32_t*)((char*)self + 0xAD0));
    }
    return r;
}

// 468BAE(unit): zakonczenie produkcji - dodaje wyjscie do magazynu.
static void __fastcall hook_prod_finish(void* self, void* edx)
{
    g_nProdFinish++;
    uint32_t job = *(uint32_t*)((char*)self + U_JOB);
    if (IsModdedJob(job)) {
        clog("[prodFinish] SMOLARZ unit=%p selgood=%u 36c=%u acc=%u ad0=%u\n",
             self, *(uint32_t*)((char*)self + U_SELGOOD),
             *(uint32_t*)((char*)self + 0x36C),
             *(uint32_t*)((char*)self + 0xACC),
             *(uint32_t*)((char*)self + 0xAD0));
    }
    o_prod_finish(self, edx);
}

// 431B53(bldg, good, amount, frac, flag): jedyny zapis do magazynu budynku.
static int32_t __fastcall hook_stock_write(void* self, void* edx, int32_t good, int32_t amount,
                                           int32_t frac, int32_t flag)
{
    g_nStockWrite++;
    int32_t r = o_stock_write(self, edx, good, amount, frac, flag);
    uint32_t htype = *(uint32_t*)((char*)self + B_HOUSETYPE);
    if (IsModdedHouse(htype) || IsModdedGood((uint32_t)good)) {
        clog("[stockWrite] bldg=%p htype=%u good=%d amount=%d frac=%d flag=%d -> %d\n",
             self, htype, good, amount, frac, flag, r);
    }
    return r;
}

// ============================================================================
// Hook: kategoryzacja dobra (FUN_0045CBBE) - passthrough (kategoria wynika z grup w FUN_004a82bb)
static int __cdecl hook_categorize(int good)
{
    return o_categorize(good);
}

// ============================================================================
// Hook: FUN_00419587 (0x419587) - wymagaj qty > 0 w panelu HQ max surowce
//
// Oryginał zwraca 1 jesli rec[good*0x14+4]!=0 LUB rec[good*0x14+0xc]!=0.
// W panelu HQ (zakladka "max surowce", caller w FUN_004c3ea4, this = DAT_005116d4)
// chcemy pokazywac dobro TYLKO gdy ilosc > 0 (pole +0xc). W innych miejscach
// zachowanie niezmienione. Sprawdzamy self zamiast return address, bo MinHook
// podmienia return address na trampoline.
// ============================================================================
static uint32_t __fastcall hook_0x419587_qty(void* self, void* edx, int good)
{
    // NIC NIE FILTRUJEMY. Panel HQ "najwieksza ilosc surowcow" nie korzysta z tej
    // funkcji - patrz .ai/docs/RE-ANALIZA-PANEL-HQ-MAX-SUROWCOW.md.
    // Hook pozostaje jako miejsce na przyszla diagnostyke (pass-through).
    (void)self; (void)edx; (void)good;
    return o_0x419587_qty ? o_0x419587_qty(self, edx, good) : 0;
}

// ============================================================================
// Detour: FUN_0047e381 - rysowanie ikony dobra w panelu HQ / wierszu zapasu.
// Jesli dobro modowane nie ma wlasnego zasobu gfxgood w ls_goods.bmd, rysujemy
// ikone dobra zapasowego z INI (icon_fallback, dla wegla = 3 kamien).
// ============================================================================
static void* __fastcall hook_draw_good_icon(void* self, int good)
{
    const ModdedGood* mg = FindModdedGood((uint32_t)good);
    if (mg && mg->iconFallback >= 0) good = mg->iconFallback;
    return o_draw_good_icon(self, good);
}

// ============================================================================
// Globalna mapa good->kategoria z INI
static std::unordered_map<uint32_t,uint32_t> g_goodCategoryMap;
static bool g_catIniLoaded = false;

static void LoadGoodCategoriesIni()
{
    const char* path = "CN.PLMOD\\types\\goodcategories.ini";
    FILE* f = fopen(path, "r");
    if (!f) { clog("[cat] Nie mozna wczytac %s\n", path); return; }
    char line[256];
    bool inSec = false;
    while (fgets(line, sizeof(line), f)) {
        // trim
        char* p = line;
        while (*p==' '||*p=='\t') p++;
        if (*p=='[') {
            if (strncmp(p, "[goodcategories]", 16)==0) inSec=true; else inSec=false;
            continue;
        }
        if (!inSec) continue;
        if (*p=='\0'||*p==';'||*p=='#'||*p=='\n'||*p=='\r') continue;
        char* eq = strchr(p, '=');
        if (!eq) continue;
        *eq = '\0';
        uint32_t good = (uint32_t)atoi(p);
        uint32_t cat = (uint32_t)atoi(eq+1);
        if (cat <= 6) {
            g_goodCategoryMap[good] = cat;
            clog("[cat] INI: good=%u -> kategoria %u\n", good, cat);
        }
    }
    fclose(f);
    g_catIniLoaded = true;
    clog("[cat] Wczytano %u wpisow z %s\n", (uint32_t)g_goodCategoryMap.size(), path);
}

// Hook: budowa listy goods dla kategorii (FUN_004a82bb) - dynamicznie z INI
static void __fastcall hook_catbuild(void* self, void* edx)
{
    o_catbuild(self, edx);
    if (!g_catIniLoaded) return;
    for (auto& kv : g_goodCategoryMap) {
        uint32_t good = kv.first;
        uint32_t cat = kv.second;
        if (cat > 6) continue;
        // Kategoria 0 (self+0x180) NIE jest lista reczna - to grupa "najwieksza
        // ilosc surowcow" budowana i sortowana przez FUN_004a847a (malejaco,
        // tylko qty != 0). Dopisanie tam dobra psuje sort i pokazuje je przy 0.
        // Wlaczenie dobra 66 do tej grupy robi patch limitu w FUN_004a847a.
        if (cat == 0) continue;
        int base = 0x180 + (int)cat * 0x38;
        int* slots = (int*)((char*)self + base);
        bool found = false;
        for (int i = 0; i < 14; i++) {
            if (slots[i] == (int)good) { found = true; break; }
        }
        if (found) continue;
        for (int i = 0; i < 14; i++) {
            if (slots[i] == 0) {
                slots[i] = (int)good;
                clog("[catbuild] added good %u to category %u slot %d\n", good, cat, i);
                break;
            }
        }
    }
}

// ============================================================================
// Hook: ustawia can_produce[good]=1 dla wszystkich dobr z rejestru INI
// po kazdym wywolaniu 0x44a0d9 (dispatcher produkcji)
static void __fastcall hook_sched_44a0d9(void* self, void* edx)
{
    if (o_sched_44a0d9) o_sched_44a0d9(self, edx);
    if (self) {
        // can_produce[] to tablica bajtow od unit+0x195; bezpieczny zakres do 0x218
        // (0x195 + 131), wiec dobra <= 126 nie wychodza poza rekord jednostki.
        for (uint32_t i = 0; i < g_modGoodN; i++) {
            uint32_t g = g_modGoods[i].good;
            if (g < 0x83)
                *(unsigned char*)((char*)self + U_CANPROD + g) = 1;
        }
    }
}

// ============================================================================
// DIAGNOSTYKA WCZYTANIA ZAPISU (2026-10-28)
//
// Cel: ustalic, DLACZEGO singleton gsmx (DAT_005116d4) jest NULL w chwili
// rysowania budynku (crash EIP=0x4B7574, AV READ @ 0).
// Hipotezy do rozstrzygniecia:
//   H1: FUN_0040704b (INIT) nie zostal wywolany po ostatnim FUN_00407291 (CLEANUP)
//   H2: INIT byl, ale operator_new(0x740) zwrocil NULL (brak pamieci)
//   H3: loader zapisu (FUN_00425ec5) nie doszedl do chunku "gsmx"
//   H4: ktos wywoluje CLEANUP w trakcie gry (poza sciezka loadera)
//
// Zapis WYLACZNIE do logs\cnmod_diag.log (maly, czyszczony przy starcie procesu).
// Zero modyfikacji stanu gry poza jednym wyjatkiem: hook_draw_building pomija
// rysowanie budynku, gdy gsmx == NULL - tylko po to, by nie tracic przebiegu.
// ============================================================================

static FILE* g_diag = nullptr;
static uint64_t g_nDiagDrawSkip = 0;
static uint64_t g_nDiagChunk = 0;

static void dlog(const char* fmt, ...)
{
    if (!g_diag) return;
    va_list ap;
    va_start(ap, fmt);
    vfprintf(g_diag, fmt, ap);
    va_end(ap);
    fflush(g_diag);
}

static void diag_open()
{
    if (g_diag) return;
    g_diag = fopen("logs\\cnmod_diag.log", "w");
    if (g_diag) {
        dlog("[diag] ===== start PID=%lu tick=%llu =====\n",
             (unsigned long)GetCurrentProcessId(),
             (unsigned long long)GetTickCount64());
    }
}

static void diag_close()
{
    if (!g_diag) return;
    dlog("[diag] ===== koniec tick=%llu (pominiete rysowania=%llu, chunki=%llu) =====\n",
         (unsigned long long)GetTickCount64(),
         (unsigned long long)g_nDiagDrawSkip, (unsigned long long)g_nDiagChunk);
    fclose(g_diag);
    g_diag = nullptr;
}

// 0x40704B - globalna inicjalizacja swiata (tworzy m.in. gsmx)
typedef void (__cdecl *FnWorldInit)(short, short, char, void*, unsigned char);
static FnWorldInit o_world_init = nullptr;

static void __cdecl hook_world_init(short w, short h, char p3, void* p4, unsigned char p5)
{
    void* ra = __builtin_return_address(0);
    void* gsmx_before = *(void**)VA_DAT_GSMX;
    unsigned char flag = *(unsigned char*)VA_DAT_WORLD_FLAG;
    dlog("[world] INIT wejscie ra=%p args=(%d,%d,%d,%p,%u) flag=%u gsmx=%p\n",
         ra, (int)w, (int)h, (int)p3, p4, (unsigned)p5, (unsigned)flag, gsmx_before);
    if (o_world_init) o_world_init(w, h, p3, p4, p5);
    dlog("[world] INIT wyjscie flag=%u gsmx=%p\n",
         (unsigned)*(unsigned char*)VA_DAT_WORLD_FLAG, *(void**)VA_DAT_GSMX);
}

// 0x407291 - cleanup swiata (niszczy m.in. gsmx); logujemy KTO wola
typedef void (__cdecl *FnWorldCleanup)();
static FnWorldCleanup o_world_cleanup = nullptr;

static void __cdecl hook_world_cleanup()
{
    void* ra = __builtin_return_address(0);
    dlog("[world] CLEANUP wejscie ra=%p flag=%u gsmx=%p\n",
         ra, (unsigned)*(unsigned char*)VA_DAT_WORLD_FLAG, *(void**)VA_DAT_GSMX);
    if (o_world_cleanup) o_world_cleanup();
    dlog("[world] CLEANUP wyjscie flag=%u gsmx=%p\n",
         (unsigned)*(unsigned char*)VA_DAT_WORLD_FLAG, *(void**)VA_DAT_GSMX);
}

// 0x4190AE - tworzenie singletona gsmx (thiscall: ECX = this)
typedef void* (__fastcall *FnGsmxNew)(void*, void*);
static FnGsmxNew o_gsmx_new = nullptr;

static void* __fastcall hook_gsmx_new(void* self, void* edx)
{
    void* r = o_gsmx_new ? o_gsmx_new(self, edx) : nullptr;
    dlog("[gsmx] NEW self=%p ret=%p -> DAT=%p\n", self, r, *(void**)VA_DAT_GSMX);
    return r;
}

// 0x41912C - load-constructor gsmx z zapisu (thiscall, 1 arg. stosu, ret 4)
typedef void* (__fastcall *FnGsmxLoad)(void*, void*, void*);
static FnGsmxLoad o_gsmx_load = nullptr;

static void* __fastcall hook_gsmx_load(void* self, void* edx, void* reader)
{
    int mode = reader ? *(int*)((char*)reader + 0x10) : -1;
    dlog("[gsmx] LOAD wejscie self=%p reader=%p tryb(param_1[4])=%d\n", self, reader, mode);
    void* r = o_gsmx_load ? o_gsmx_load(self, edx, reader) : nullptr;
    dlog("[gsmx] LOAD wyjscie DAT=%p\n", *(void**)VA_DAT_GSMX);
    return r;
}
// 0x425EC5 - loader zapisu: cdecl(reader, uchar)
// Naprawa przyczyny crashu ladowania zapisu:
//   loader wywoluje FUN_00407291() (cleanup) na starcie, niszczac wszystkie singletony
//   (gsmx, DAT_005116E4 i inne). Niektóre zapisy nie zawieraja chunkow odtwarzajacych
//   te singletony, wiec po loadzie sa NULL i gra crashuje przy renderowaniu.
// Rozwiazanie: po zakonczeniu loadera, jesli kluczowe singletony sa NULL,
// tymczasowo zerujemy flague swiata i wywolujemy FUN_0040704b (tworzy wszystkie
// singletony od nowa, bez ponownego cleanup).
typedef void (__cdecl *FnSaveLoader)(int*, unsigned char);
static FnSaveLoader o_save_loader = nullptr;

static void __cdecl hook_save_loader(int* reader, unsigned char mode)
{
    void* ra = __builtin_return_address(0);
    dlog("[load] START reader=%p mode=%u ra=%p flag=%u gsmx=%p\n",
         reader, (unsigned)mode, ra,
         (unsigned)*(unsigned char*)VA_DAT_WORLD_FLAG, *(void**)VA_DAT_GSMX);
    if (o_save_loader) o_save_loader(reader, mode);
    // --- naprawa przyczyny: odtworz singletony zniszczone przez cleanup w loaderze ---
    unsigned char flag = *(unsigned char*)VA_DAT_WORLD_FLAG;
    void* gsmx = *(void**)VA_DAT_GSMX;
    void* dat_e4 = *(void**)0x005116E4;
    dlog("[load] END flag=%u gsmx=%p dat_e4=%p\n", flag, gsmx, dat_e4);
    if (flag == 1 && (gsmx == nullptr || dat_e4 == nullptr)) {
        // Tymczasowo zeruj flage, zeby FUN_0040704b pominiel galez z cleanup
        unsigned char* flag_ptr = (unsigned char*)VA_DAT_WORLD_FLAG;
        *flag_ptr = 0;
        typedef void (__cdecl *FnWorldInit)(short, short, char, void*, unsigned char);
        static FnWorldInit p_world_init = (FnWorldInit)0x0040704B;
        dlog("[load] REPAIR wywoluje FUN_0040704b (gsmx=%p, dat_e4=%p)\n", gsmx, dat_e4);
        p_world_init(250, 250, 0, nullptr, 0);
        dlog("[load] REPAIR po FUN_0040704b: gsmx=%p, dat_e4=%p, flag=%u\n",
             *(void**)VA_DAT_GSMX, *(void**)0x005116E4, (unsigned)*flag_ptr);
    }
}

// 0x42A28D - odczyt naglowka kolejnego chunku ("hoix" + 4-znakowy class id)
// thiscall(reader) -> bool; [reader+0x0C] = class id po odczycie
typedef unsigned char (__fastcall *FnChunkRead)(void*, void*);
static FnChunkRead o_chunk_read = nullptr;

static unsigned char __fastcall hook_chunk_read(void* self, void* edx)
{
    unsigned char r = o_chunk_read ? o_chunk_read(self, edx) : 0;
    if (r && self) {
        unsigned int cls = *(unsigned int*)((char*)self + 0x0C);
        char tag[5];
        tag[0] = (char)(cls & 0xFF);
        tag[1] = (char)((cls >> 8) & 0xFF);
        tag[2] = (char)((cls >> 16) & 0xFF);
        tag[3] = (char)((cls >> 24) & 0xFF);
        tag[4] = 0;
        bool printable = true;
        for (int i = 0; i < 4; ++i) {
            unsigned char c = (unsigned char)tag[i];
            if (c < 0x20 || c > 0x7E) printable = false;
        }
        dlog("[load] chunk #%llu class=0x%08X (%s) off=0x%X\n",
             (unsigned long long)++g_nDiagChunk, cls,
             printable ? tag : "????", (unsigned)*(unsigned int*)((char*)self + 0x28));
    }
    return r;
}

// ============================================================================
// 2026-12-14: MIGRACJA STARYCH ZAPISOW - pula stosow dóbr (0x512750)
// ============================================================================
// Dlaczego to musi byc: format zapisu puli stosow PRZYCHOWUJE rozmiar rekordu
// w pliku:
//   blok "agdx" -> count, blok "ahax" -> naglowek 0x18 B = [count, stride, ...]
// Loader (FUN_00430d1b) czyta stride Z PLIKU i adresuje rekordy jako
//   baza + stride*index, a zapis (FUN_00430dd0) zapisuje this+0x08 (stride).
// S4a (13.12) zmienil rekord stosu 0x184/0x188 -> 0x278 (naglowek 0x7C + spis
// dobr 66/67 -> 127 dwordow; spis jest na koncu rekordu), a kod gry adresuje
// rekordy stride'em 0x278. Stare zapisy wczytaja sie pod starym stride'em,
// wiec rekord czytany pod 0x278 trafia w SMIECI - w symulacji user_005.sav
// rekord 8 daje kidcnt=21 i indeks dziecka 2621909, a kod liczy
//   baza + 2621909*0x278 = 0x7DD20EF0
// co jest dokladnie adresem z logs/crash.txt (EIP 0x447333, ESI=0x7DD20EF0).
// Stary uklad jest PREFIXEM nowego (naglowek 0x7C + spis na koncu), wiec
// migracja = przeniesienie prefiksu na nowy offset + wyzerowanie ogona.
// To jest logika wczytania zapisu -> cnmod_hook (EtapC = dane/limity).
// ============================================================================
static const uint32_t STACK_RECORD_SIZE_NEW = 0x278; // 0x7C + 127*4 (S4a)
static const uint32_t STACK_RECORD_SIZE_184  = 0x184; // wanilia: spis 66 dwordow
static const uint32_t STACK_RECORD_SIZE_188  = 0x188; // po 17.11: spis 67 dwordow
static const uint32_t STACK_POOL_MAX_RECS    = 400;   // liczba rekordow puli

typedef void* (__thiscall *FnStackPoolLoad)(void* self, void* reader);
static FnStackPoolLoad o_stack_pool_load = nullptr;
static uint64_t g_nStackPoolLoad = 0, g_nStackPoolMigrated = 0;

static void* __thiscall hook_stack_pool_load(void* self, void* reader)
{
    // Oryginal konczy sie `ret $0x4` (sprzata argument ze stacku) - ten sam
    // thiscall, wiec stos jest zbalansowany (detour `ret 4` + oryginal `ret 4`).
    // Oryginal zwraca `this` (menedzer) w EAX - detour zwraca to samo.
    if (!o_stack_pool_load) return self;
    void* ret = o_stack_pool_load(self, reader);
    g_nStackPoolLoad++;
    if (!self) return ret;
    uint32_t* mgr = (uint32_t*)self;
    uint32_t       count     = mgr[1];               // this+0x04 - liczba rekordow
    uint32_t       oldStride = mgr[2];               // this+0x08 - stride Z PLIKU
    unsigned char* pool      = (unsigned char*)mgr[7]; // this+0x1C - baza puli

    if (oldStride == 0) {
        clog("[save] pula stosow: brak bloku w zapisie (stride=0) - pomijam\n");
        return ret;
    }
    if (oldStride == STACK_RECORD_SIZE_NEW) {
        clog("[save] pula stosow: stride 0x278 (zapis aktualny) - bez migracji\n");
        return ret;
    }
    if (oldStride != STACK_RECORD_SIZE_184 && oldStride != STACK_RECORD_SIZE_188) {
        clog("[save] BLAD pula stosow: nieznany stride 0x%X w zapisie (pula=%p count=%u)\n",
             oldStride, (void*)pool, count);
        return ret;
    }
    if (!pool || count == 0 || count > STACK_POOL_MAX_RECS) {
        clog("[save] BLAD pula stosow: migracja niemozliwa (pula=%p count=%u stride=0x%X)\n",
             (void*)pool, count, oldStride);
        return ret;
    }
    // Migracja: rekord i z i*old -> i*0x278, ogon (nowe sloty spisu) = 0.
    // Idziemy od konca: nowy offset >= stary, wiec zrodlo nie jest niszczone.
    for (int i = (int)count - 1; i >= 0; --i) {
        unsigned char* dst = pool + (size_t)i * STACK_RECORD_SIZE_NEW;
        unsigned char* src = pool + (size_t)i * oldStride;
        memmove(dst, src, oldStride);
        memset(dst + oldStride, 0, STACK_RECORD_SIZE_NEW - oldStride);
    }
    mgr[2] = STACK_RECORD_SIZE_NEW;   // manager zapisze juz rekordy 0x278
    g_nStackPoolMigrated++;
    clog("[save] pula stosow: MIGRACJA stride 0x%X -> 0x%X (%u rekordow)\n",
         oldStride, STACK_RECORD_SIZE_NEW, count);
    return ret;
}

// ============================================================================
// 2026-12-21: MIGRACJA STARYCH ZAPISOW - pula instancji pojazdow (0x510BE0)
// ============================================================================
// S2-2 powieksza rekord instancji pojazdu 0x54C -> 0x6D0 (3 tablice ilosci na
// slot 66 -> 127 B przeniesione do nowego ogona +0x54C/+0x5CB/+0x64A; prefiks
// +0x000..+0x337 i manifest +0x400..+0x4FC bez zmian; stare miejsce tablic
// +0x338..+0x3FF = padding). Format zapisu przechowuje stride w naglowku
// bloku "ahax" (loader FUN_00430d1b czyta go do this+0x08 i adresuje rekordy
// baza + stride*i; saver FUN_00430dd0 zapisuje this+0x08).
// Stary zapis ma stride 0x54C, a kod gry po S2-2 liczy juz *0x6D0 -> rekordy
// trafialyby w smieci. Hook loadera FUN_0040B7B1 (po oryginale): gdy
// this+0x08 == 0x54C, przenosi rekordy od konca (i*0x54C -> i*0x6D0),
// remapuje tablice (stare 66 B na nowe offsety, reszta nowej tablicy = 0),
// zeruje stare +0x338..+0x3FF i ustawia this+0x08 = 0x6D0.
// Alokacja w loaderze jest juz po nowemu (count*0x6D0; patch 0x40B7F2), jak
// rowniez nowa gra (FUN_0040B608: 200*0x6D0, patch 0x40B633/0x40B687).
// ============================================================================
static const uint32_t VEH_RECORD_SIZE_NEW = 0x6D0;
static const uint32_t VEH_RECORD_SIZE_OLD = 0x54C;
static const uint32_t VEH_POOL_MAX_RECS   = 200;   // nowa gra: 200 rekordow (FUN_0040B608)
static const uint32_t VEH_TBL_LEN_OLD     = 66;
static const uint32_t VEH_TBL_LEN_NEW     = 127;
static const uint32_t VEH_T1_OLD = 0x338, VEH_T2_OLD = 0x37A, VEH_T3_OLD = 0x3BC;
static const uint32_t VEH_T1_NEW = 0x54C, VEH_T2_NEW = 0x5CB, VEH_T3_NEW = 0x64A;
static const uint32_t VEH_MANIFEST_OFF = 0x400;    // manifest zostaje (+0x338+0xC8)

typedef void* (__thiscall *FnVehiclePoolLoad)(void* self, void* reader);
static FnVehiclePoolLoad o_vehicle_pool_load = nullptr;
static uint64_t g_nVehiclePoolLoad = 0, g_nVehiclePoolMigrated = 0;

static void* __thiscall hook_vehicle_pool_load(void* self, void* reader)
{
    if (!o_vehicle_pool_load) return self;
    void* ret = o_vehicle_pool_load(self, reader);
    g_nVehiclePoolLoad++;
    if (!self) return ret;
    uint32_t* mgr = (uint32_t*)self;
    uint32_t       count     = mgr[1];                 // this+0x04 - liczba rekordow
    uint32_t       oldStride = mgr[2];                 // this+0x08 - stride Z PLIKU
    unsigned char* pool      = (unsigned char*)mgr[7]; // this+0x1C - baza puli

    if (oldStride == 0) {
        clog("[save] pula pojazdow: brak bloku w zapisie (stride=0) - pomijam\n");
        return ret;
    }
    if (oldStride == VEH_RECORD_SIZE_NEW) {
        clog("[save] pula pojazdow: stride 0x6D0 (zapis aktualny) - bez migracji\n");
        return ret;
    }
    if (oldStride != VEH_RECORD_SIZE_OLD) {
        clog("[save] BLAD pula pojazdow: nieznany stride 0x%X w zapisie (pula=%p count=%u)\n",
             oldStride, (void*)pool, count);
        return ret;
    }
    if (!pool && count != 0) {
        clog("[save] BLAD pula pojazdow: migracja niemozliwa (pula=NULL count=%u stride=0x%X)\n",
             count, oldStride);
        return ret;
    }
    if (count > VEH_POOL_MAX_RECS) {
        clog("[save] BLAD pula pojazdow: za duzo rekordow (%u > %u) - pomijam migracje\n",
             count, VEH_POOL_MAX_RECS);
        return ret;
    }
    // Migracja: rekord i z i*0x54C -> i*0x6D0 (od konca). Prefiks 0x54C B
    // (pola + manifest) kopiowany bez zmian, tablice 66 B -> nowe offsety,
    // reszta nowych tablic i stare +0x338..+0x3FF zerowane.
    for (int i = (int)count - 1; i >= 0; --i) {
        unsigned char* dst = pool + (size_t)i * VEH_RECORD_SIZE_NEW;
        unsigned char* src = pool + (size_t)i * VEH_RECORD_SIZE_OLD;
        memmove(dst, src, VEH_RECORD_SIZE_OLD);
        memcpy(dst + VEH_T1_NEW, dst + VEH_T1_OLD, VEH_TBL_LEN_OLD);
        memcpy(dst + VEH_T2_NEW, dst + VEH_T2_OLD, VEH_TBL_LEN_OLD);
        memcpy(dst + VEH_T3_NEW, dst + VEH_T3_OLD, VEH_TBL_LEN_OLD);
        memset(dst + VEH_T1_NEW + VEH_TBL_LEN_OLD, 0, VEH_TBL_LEN_NEW - VEH_TBL_LEN_OLD);
        memset(dst + VEH_T2_NEW + VEH_TBL_LEN_OLD, 0, VEH_TBL_LEN_NEW - VEH_TBL_LEN_OLD);
        memset(dst + VEH_T3_NEW + VEH_TBL_LEN_OLD, 0, VEH_TBL_LEN_NEW - VEH_TBL_LEN_OLD);
        memset(dst + VEH_T3_NEW + VEH_TBL_LEN_NEW, 0,
               VEH_RECORD_SIZE_NEW - (VEH_T3_NEW + VEH_TBL_LEN_NEW)); // wyrownanie ogona
        memset(dst + VEH_T1_OLD, 0, VEH_MANIFEST_OFF - VEH_T1_OLD);   // stare tablice + 2 B pad
    }
    mgr[2] = VEH_RECORD_SIZE_NEW;   // nastepny zapis juz z nowym stride
    g_nVehiclePoolMigrated++;
    clog("[save] pula pojazdow: MIGRACJA stride 0x%X -> 0x%X (%u rekordow)\n",
         oldStride, VEH_RECORD_SIZE_NEW, count);
    return ret;
}

// 0x4B74C8 - rysowanie budynku (thiscall 2 arg., ret 8); uzywa gsmx bez null-checku.
// Zabezpieczenie diagnostyczne: gdy gsmx == NULL -> pomijamy rysowanie (bez crashu).
typedef void (__fastcall *FnDrawBuilding)(void*, void*, void*, void*);
static FnDrawBuilding o_draw_building = nullptr;

static void __fastcall hook_draw_building(void* self, void* edx, void* a, void* b)
{
    void* gsmx = *(void**)VA_DAT_GSMX;
    if (!gsmx) {
        ++g_nDiagDrawSkip;
        if (g_nDiagDrawSkip <= 40) {
            dlog("[draw] POMINIETE 4B74C8 self=%p a=%p b=%p: gsmx=NULL (skip #%llu)\n",
                 self, a, b, (unsigned long long)g_nDiagDrawSkip);
        }
        return;
    }
    if (o_draw_building) o_draw_building(self, edx, a, b);
}

// ============================================================================
// DIAGNOSTYKA STOSOW NA MAPIE (2026-11-10) - TYLKO LOG, zero zmian zachowania
//
// Cel: ustalic, KTÓRA ścieżka i JAKIE dobro faktycznie ląduje na mapie jako
// obiekt krajobrazu (np. "coal pile 01" = landscapetype 88, dobro 66).
//
//   0x461AC5(good, count, pos, levels, flag)  - cdecl, 5 arg., `ret`.
//       Stawia do `count` obiektów wokół `pos`, potem w pierścieniach do
//       `levels`; zwraca bool w al. 15 callerów.
//   0x4618BE(good, pos*, flag)                - cdecl, 3 arg., `ret`.
//       Stawia DOKŁADNIE 1 obiekt; zwraca bool w al. 4 callery.
//
// Uwaga: 0x461AC5 woła 0x4618BE wewnętrznie (RA 0x461AE6 i 0x461B74) - takie
// wpisy pomijamy, żeby nie dublować logu (0x461AC5 loguje zbiorczo).
// ============================================================================

static const uintptr_t VA_DROP_AROUND = 0x461AC5;
static const uintptr_t VA_DROP_ONE    = 0x4618BE;

// pos = 4 bajty: x (int16, low word), y (int16, high word) - patrz 0x4238DC.
typedef int (__cdecl *FnDropAround)(int32_t good, int32_t count, uint32_t pos,
                                    int32_t levels, int32_t flag);
typedef int (__cdecl *FnDropOne)(int32_t good, uint32_t posPtr, int32_t flag);

static FnDropAround o_drop_around = nullptr;
static FnDropOne    o_drop_one    = nullptr;

static uint64_t g_nDropAround = 0, g_nDropOne = 0;
static uint64_t g_nDropCoalAR = 0, g_nDropCoalOne = 0;

// Pierwszy raz widziane pary (good, caller) - log pierwszych 5 wystąpień.
struct DropSeen { int32_t good; uint32_t caller; uint32_t n; };
static DropSeen g_dropSeen[256];
static uint32_t g_dropSeenN = 0;

// Adres powrotu -> etykieta (RA = adres `call` + 5).
static const char* drop_caller_name(uint32_t ra)
{
    switch (ra) {
    case 0x43B9F4: return "bldg-unload(43B922)";
    case 0x468675: return "carrier(468537)";
    case 0x469B05: return "unit-cargo(469306)";
    case 0x44CFDB: return "build-place(44CB26)";
    case 0x4311AA: return "f430FDA";
    case 0x4315AA: case 0x431605: case 0x43165E: case 0x4316B2:
                   return "f431394";
    case 0x43296C: return "f4328xx";
    case 0x43703A: return "f436DC9";
    case 0x4387F0: case 0x438834: case 0x43886E:
    case 0x43889C: case 0x4388D5: return "f438784";
    case 0x43891B: return "f43890D";
    case 0x461AE6: case 0x461B74: return "wnetrze-461AC5";
    default: return "?";
    }
}

// Rekord dobra: baza [0x511420] + good*0xD0; +0x20 landscapetype, +0x24 wpis
// rejestru krajobrazu (-1 = typ nieznany -> obiekt NIE powstanie).
static void good_lt_info(int32_t good, uint32_t* lt, uint32_t* entry)
{
    *lt = 0xFFFFFFFF; *entry = 0xFFFFFFFF;
    // limit tabeli dobr w runtime (EtapC podnosi 66 -> 97, patrz patches.h)
    if (good < 0 || good >= 0x61) return;
    const uint32_t base = *(const uint32_t*)0x511420;
    if (!base) return;
    const uint32_t* rec = (const uint32_t*)(base + (uint32_t)good * 0xD0u);
    *lt    = rec[0x20 / 4];
    *entry = rec[0x24 / 4];
}

static uint32_t drop_pair_count(int32_t good, uint32_t ra)
{
    for (uint32_t i = 0; i < g_dropSeenN; i++) {
        if (g_dropSeen[i].good == good && g_dropSeen[i].caller == ra)
            return ++g_dropSeen[i].n;
    }
    if (g_dropSeenN < 256) {
        g_dropSeen[g_dropSeenN].good   = good;
        g_dropSeen[g_dropSeenN].caller = ra;
        g_dropSeen[g_dropSeenN].n      = 1;
        g_dropSeenN++;
        return 1;
    }
    return 0xFFFFFFFFu;   // brak miejsca - loguj mimo to
}

static void drop_log(const char* tag, int32_t good, int32_t a2, int32_t levels,
                     int32_t flag, int32_t x, int32_t y, uint32_t ra)
{
    uint32_t lt = 0, ent = 0;
    good_lt_info(good, &lt, &ent);
    dlog("[drop] %s good=%d lt=%d ltEntry=%d arg2=%d levels=%d flag=%d "
         "pos=(%d,%d) caller=0x%X %s\n",
         tag, good, (int)lt, (int)ent, a2, levels, flag, x, y, ra,
         drop_caller_name(ra));
}

// 0x461AC5 - rozrzucanie wokół pozycji (tworzy stosy po count sztuk).
static int __cdecl hook_drop_around(int32_t good, int32_t count, uint32_t pos,
                                    int32_t levels, int32_t flag)
{
    const uint32_t ra = (uint32_t)(uintptr_t)__builtin_return_address(0);
    ++g_nDropAround;
    const bool coal = (good == (int32_t)GOOD_COAL) || IsModdedGood((uint32_t)good);
    if (coal) ++g_nDropCoalAR;
    const uint32_t seen = drop_pair_count(good, ra);
    if (coal ? (g_nDropCoalAR <= 4000) : (seen <= 5)) {
        drop_log("around", good, count, levels, flag,
                 (int16_t)(pos & 0xFFFFu), (int16_t)(pos >> 16), ra);
    }
    return o_drop_around(good, count, pos, levels, flag);
}

// 0x4618BE - pojedynczy obiekt na mapie.
static int __cdecl hook_drop_one(int32_t good, uint32_t posPtr, int32_t flag)
{
    const uint32_t ra = (uint32_t)(uintptr_t)__builtin_return_address(0);
    ++g_nDropOne;
    // Wywołania z wnętrza 0x461AC5 pomijamy (tamto loguje zbiorczo).
    if (ra >= 0x461AC5 && ra < 0x461BA7)
        return o_drop_one(good, posPtr, flag);

    const bool coal = (good == (int32_t)GOOD_COAL) || IsModdedGood((uint32_t)good);
    if (coal) ++g_nDropCoalOne;
    const uint32_t seen = drop_pair_count(good, ra | 0x80000000u);
    if (coal ? (g_nDropCoalOne <= 4000) : (seen <= 5)) {
        int32_t x = 0, y = 0;
        if (posPtr > 0x10000u && posPtr < 0x7FFFFFFFu) {
            x = *(const int16_t*)posPtr;
            y = *(const int16_t*)(posPtr + 2);
        }
        drop_log("one", good, 0, 0, flag, x, y, ra);
    }
    return o_drop_one(good, posPtr, flag);
}

// ============================================================================
// FUN_0044B9BD - slot kontenera transportu dla dobra (revmap[good])
//
// BUG (2026-11-14): revmap[] rekordu vehicletypes (0x511310, stride 0x1DC) ma
// DOKLADNIE 66 wpisow (good 0..65), zerowanych na -1 w 0x414F19 (`push 0x42`).
// Parser `logicgood` (0x415149: cmp eax,0x37 / jg) przyjmuje tylko good 1..55,
// wiec dobro 66 NIE MA slotu - odczyt [vt+0x78+66*4] = [vt+0x180] trafia w
// `passengerslots` albo w dane poza rekordem. Log z 11.11.2026:
//   [gate 42DA65] job=24 good=66 -> 206679808 listCount=0 canprod[66]=1
// Skutek: cala logistyka kontenera (0x44B9AB/0x44B8BC/0x44B746/0x44B7B5)
// dla wegla zwraca "brak", wiec tragarz nigdy nie podejmuje zlecenia.
//
// Poprawka (tylko odczyt, ZERO zmian danych): dla good >= 66 zwracamy wolny
// slot = liczbe `logicgood` rekordu ([vt+0x28]). Slot ten nie koliduje z
// zadnym istniejacym (revmap jest wypelniana gesto 0..n-1), a trzy tablice
// ilosci na kontenerze (+0x338, +0x37A, +0x3BC) maja po 66 bajtow, wiec
// indeks < 66 jest bezpieczny. Gdy rekord jest pusty (n == 0, np. typ 0),
// zwracamy -1 - czyli dokladnie zachowanie oryginalu dla dobra bez slotu.
static int32_t __fastcall hook_slot_44b9bd(void* self, void* edx, int32_t good)
{
    if (good >= (int32_t)REVMAP_COUNT) {
        // Zabezpieczenie: rekord vehicletypes wybiera pole +0x1E8 (sensowne
        // wartosci 1..6). Wartosc spoza zakresu = obiekt, ktory nie jest
        // kontenerem transportu - nie ruszamy go (zwracamy -1 jak oryginal
        // dla dobra bez slotu).
        uint32_t vtIdx = *(uint32_t*)((char*)self + CT_VT_INDEX);
        if (vtIdx >= 8) {
            g_nSlot66++;
            // 2026-11-18: ta galaz BYLA Cicha - teraz logujemy ja (H2).
            // wartosc >= 8 oznacza, ze pole +0x1E8 nie jest indeksem
            // vehicletypes, czyli self nie jest kontenerem transportu.
            if (IsModdedGood((uint32_t)good) && g_nSlot66Log < 200) {
                g_nSlot66Log++;
                clog("[slot66] container=%p good=%d -> -1 (vtIdx=%u >= 8, NIE-kontener) (#%llu)\n",
                     self, good, vtIdx, (unsigned long long)g_nSlot66);
            }
            return -1;
        }
        char* vt = ((FnVtGetRaw)VA_VT_GET_4374F0)(self);

        // S2a (2026-12-18): dobro 66 ma prawdziwy slot w mapie BAJTOWEJ revmap
        // (EtapC: 0x44B9C2 -> cave 0x4F26A0), jesli parser logicgood przyjal
        // wpis. Flaga `vt+0x2C+good` dla dobr 56..66 trafia w wolne bajty
        // rekordu 0x64..0x6E (skan: zero uzyc 0x64..0x72). Wtedy oddajemy
        // oryginalowi - inaczej wracamy do starego slotu syntetycznego.
        // S2-1 (2026-12-19): dobra 67..126 maja flage pod `vt+0xB4+good`
        // (0xF7..0x132 - martwa strefa po S2a; EtapC: parser 0x415152 -> cave
        // 0x4F26B0, pętle panelu 0x4AA454/0x4AA569 -> cave 0x4F26D0/0x4F26F0).
        int32_t flagOff = -1;
        if (good <= (int32_t)VT_FLAG_MAX_S2A) {
            flagOff = (int32_t)(VT_GOOD_FLAG + (uint32_t)good);
        } else if (good <= (int32_t)VT_FLAG_MAX) {
            flagOff = (int32_t)(VT_GOOD_FLAG_S2_1 + (uint32_t)good);
        }
        if (vt && flagOff >= 0
            && *(uint8_t*)(vt + (size_t)flagOff) != 0) {
            g_nSlot66++;
            int32_t real = o_slot_44b9bd(self, edx, good);
            if (IsModdedGood((uint32_t)good) && g_nSlot66Log < 200) {
                g_nSlot66Log++;
                clog("[slot66] container=%p vt=%p vtIdx=%u good=%d -> revmap slot=%d (S2a/S2-1) (#%llu)\n",
                     self, vt, vtIdx, good, real, (unsigned long long)g_nSlot66);
            }
            return real;
        }

        uint32_t n = vt ? *(uint32_t*)(vt + VT_GOOD_COUNT) : 0;
        if (n > 0 && n < REVMAP_COUNT) {
            g_nSlot66++;
            if (IsModdedGood((uint32_t)good) && g_nSlot66Log < 200) {
                g_nSlot66Log++;
                // H4: stock kontenera pod zwroconym slotem (+0x338).
                int32_t cstock = (int32_t)*(uint8_t*)((char*)self + 0x338 + (size_t)n);
                clog("[slot66] container=%p vt=%p vtIdx=%u good=%d -> slot=%u stock[u8]=%d (#%llu)\n",
                     self, vt, vtIdx, good, n, cstock, (unsigned long long)g_nSlot66);
            }
            return (int32_t)n;
        }
        g_nSlot66++;
        if (IsModdedGood((uint32_t)good) && g_nSlot66Log < 200) {
            g_nSlot66Log++;
            clog("[slot66] container=%p vt=%p vtIdx=%u good=%d -> -1 (logicgood=%u) (#%llu)\n",
                 self, vt, vtIdx, good, n, (unsigned long long)g_nSlot66);
        }
        return -1;
    }
    return o_slot_44b9bd(self, edx, good);
}

// ============================================================================
// Diagnostyka transportu wegla (2026-11-18) - TYLKO LOG, zero zmian stanu.
//
// 0x45ED3A(unit, good): "czy w promieniu 0x28 pol od [unit+0xB30] jest
// zrodlo dobra". Dziala na dwoch mapach (callbacki 0x45EC07 / 0x45EC99).
// To OSTATNIA bramka akcji 5 (0x46D265): jesli zwroci 0, tragarz NIE ustawia
// [unit+0xAD0] = good i rezygnuje z transportu.
// ============================================================================
static int32_t __fastcall hook_ed3a_45ed3a(void* self, void* edx, int32_t good)
{
    int32_t r = o_ed3a_45ed3a(self, edx, good);
    g_nEd3a++;
    uint32_t job = self ? *(uint32_t*)((char*)self + U_JOB) : 0xFFFFFFFFu;
    // 2026-11-22: logujemy tez KAZDE dobro dla tragarza (job 24) - bez tego
    // nie da sie porownac "piekarnia dziala, chata smolarza nie".
    if ((uint32_t)good >= REVMAP_COUNT || job == 24) {
        if (g_nEd3aLog < 2000) {
            g_nEd3aLog++;
            uint32_t ad0 = self ? *(uint32_t*)((char*)self + 0xAD0) : 0xFFFFFFFFu;
            uint32_t ad4 = self ? *(uint32_t*)((char*)self + 0xAD4) : 0xFFFFFFFFu;
            uint32_t acc = self ? *(uint32_t*)((char*)self + 0xACC) : 0xFFFFFFFFu;
            uint32_t b34 = self ? *(uint32_t*)((char*)self + 0xB34) : 0xFFFFFFFFu;
            uint32_t htp = 0xFFFFFFFFu;
            if (b34 != 0xFFFFFFFFu) {
                char* pb = *(char**)VA_PBUILDINGS;
                if (pb) htp = *(uint32_t*)(pb + (size_t)b34 * STRIDE_BUILDING + B_HOUSETYPE);
            }
            clog("[ed3a] unit=%p job=%u good=%d -> %d | acc=%u ad0=%u ad4=%u b34=%u htype=%u (#%llu)\n",
                 self, job, good, r, acc, ad0, ad4, b34, htp, (unsigned long long)g_nEd3a);
        }
    }
    return r;
}

// ============================================================================
// 0x46D265(unit): akcja 5 "przynies dobro do budynku". thiscall, 0 arg. stosu.
// Logujemy wejscie (co tragarz ma) i wyjscie (co wybral), zeby zobaczyc,
// czy w ogole dochodzi do [unit+0xAD0] = 66.
// ============================================================================
static void __thiscall hook_act5_46d265(void* self)
{
    g_nAct5++;
    uint32_t job = 0xFFFFFFFFu, ad0 = 0xFFFFFFFFu, ad4 = 0xFFFFFFFFu, acc = 0xFFFFFFFFu;
    uint32_t b34 = 0xFFFFFFFFu, b48 = 0xFFFFFFFFu, htp = 0xFFFFFFFFu;
    bool log = false;
    if (self) {
        job = *(uint32_t*)((char*)self + U_JOB);
        ad0 = *(uint32_t*)((char*)self + 0xAD0);
        ad4 = *(uint32_t*)((char*)self + 0xAD4);
        acc = *(uint32_t*)((char*)self + 0xACC);
        b34 = *(uint32_t*)((char*)self + 0xB34);   // indeks budynku
        b48 = *(uint32_t*)((char*)self + 0xB48);   // indeks kontenera
        if (b34 != 0xFFFFFFFFu) {
            char* pb = *(char**)VA_PBUILDINGS;
            if (pb) htp = *(uint32_t*)(pb + (size_t)b34 * STRIDE_BUILDING + B_HOUSETYPE);
        }
        log = (job == 24);          // tylko tragarz - bez spamu
    }
    if (log && g_nAct5Log < 1500) g_nAct5Log++;
    if (log && g_nAct5Log <= 1500)
        clog("[act5] WEJSCIE unit=%p job=%u acc=%u ad0=%u ad4=%u b34=%u htype=%u b48=%u (#%llu)\n",
             self, job, acc, ad0, ad4, b34, htp, b48, (unsigned long long)g_nAct5);

    o_act5_46d265(self);

    if (log && g_nAct5Log <= 1500) {
        uint32_t ad0b = self ? *(uint32_t*)((char*)self + 0xAD0) : 0xFFFFFFFFu;
        uint32_t ad4b = self ? *(uint32_t*)((char*)self + 0xAD4) : 0xFFFFFFFFu;
        uint32_t accb = self ? *(uint32_t*)((char*)self + 0xACC) : 0xFFFFFFFFu;
        clog("[act5] WYJSCIE unit=%p job=%u acc=%u ad0=%u ad4=%u (#%llu)\n",
             self, job, accb, ad0b, ad4b, (unsigned long long)g_nAct5);
    }
}

// ============================================================================
// POROWNANIE SCIEZEK: piekarnia (htype 14, dobro 19) vs chata smolarza
// (htype 57, dobro 66) - 2026-11-22. TYLKO LOG, zero zmian stanu.
//
// Objaw z gry: tragarz przypisany do HQ wynosi produkt z budynku produkcyjnego
// (dziala dla zwyklych dobr), ale wegla nie podnosi. Sondy odpowiadaja na dwa
// pytania: (1) ktora galaz wyboru dobra decyduje, (2) czy rozni sie tylko limit
// petli (1..55 vs 1..66), czy tez warunek wejscia w galaz.
// ============================================================================
typedef int32_t (__fastcall *FnFc5a45)(void* self, void* edx, void* o1, void* o2, void* oGood, void* list);
typedef int32_t (__fastcall *FnEe0c45)(void* self, void* edx, int32_t good, void* o1, void* o2, void* list);
static FnFc5a45 o_fc5a_45fc5a = nullptr;
static FnEe0c45 o_ee0c_45ee0c = nullptr;
static uint64_t g_nFc5a = 0, g_nFc5aLog = 0;
static uint64_t g_nEe0c = 0, g_nEe0cLog = 0;

static void cmp_unit_ctx(void* self, uint32_t* job, uint32_t* b34, uint32_t* htype, int32_t* bld2c)
{
    *job = 0xFFFFFFFFu; *b34 = 0xFFFFFFFFu; *htype = 0xFFFFFFFFu; *bld2c = -1;
    if (!self) return;
    *job = *(uint32_t*)((char*)self + U_JOB);
    *b34 = *(uint32_t*)((char*)self + 0xB34);
    if (*b34 == 0xFFFFFFFFu) return;
    char* pb = *(char**)VA_PBUILDINGS;
    if (!pb) return;
    char* bld = pb + (size_t)(*b34) * STRIDE_BUILDING;
    *htype = *(uint32_t*)(bld + B_HOUSETYPE);
    *bld2c = *(int32_t*)(bld + 0x2C);
}

// 0x45FC5A: wybor dobra z budynku, w ktorym stoi jednostka ([unit+0xB34]).
// Galaz A: [bld+0x2C] != 3 -> 0x45F87E (rekordy produkcji). Galaz B: == 3 ->
// petla dobr 1..55 (0x2CB0) z bramka 0x4316F3(bld, good, 0).
static int32_t __fastcall hook_fc5a_45fc5a(void* self, void* edx, void* o1, void* o2, void* oGood, void* list)
{
    uint32_t job, b34, htp; int32_t bld2c;
    cmp_unit_ctx(self, &job, &b34, &htp, &bld2c);
    int32_t r = o_fc5a_45fc5a(self, edx, o1, o2, oGood, list);
    g_nFc5a++;
    if (job == 24 && g_nFc5aLog < 3000) {
        g_nFc5aLog++;
        int32_t chosen = -1;
        if (oGood) chosen = *(int32_t*)oGood;
        clog("[fc5a] unit=%p job=%u b34=%u htype=%u bld2c=%d -> %d good=%d (l.%llu)\n",
             self, job, b34, htp, bld2c, r, chosen, (unsigned long long)g_nFc5a);
    }
    return r;
}

// 0x45EE0C: szukanie budynku-zrodla dobra. Callerzy: 0x473F4C (good 3),
// 0x473FC8 (good 5), 0x46B56F, 0x475101, 0x475590.
static int32_t __fastcall hook_ee0c_45ee0c(void* self, void* edx, int32_t good, void* o1, void* o2, void* list)
{
    uint32_t job, b34, htp; int32_t bld2c;
    cmp_unit_ctx(self, &job, &b34, &htp, &bld2c);
    int32_t r = o_ee0c_45ee0c(self, edx, good, o1, o2, list);
    g_nEe0c++;
    if (job == 24 && g_nEe0cLog < 2000) {
        g_nEe0cLog++;
        int32_t v1 = o1 ? *(int32_t*)o1 : -1;
        int32_t v2 = o2 ? *(int32_t*)o2 : -1;
        clog("[ee0c] unit=%p job=%u b34=%u htype=%u bld2c=%d good=%d -> %d out1=%d out2=%d (l.%llu)\n",
             self, job, b34, htp, bld2c, good, r, v1, v2, (unsigned long long)g_nEe0c);
    }
    return r;
}

// ============================================================================
// 0x44B9FD(container, unitIdx): "czy jednostka moze wejsc do kontenera".
// thiscall, 1 arg. stosu (`unitIdx`), `ret 4` (0x44BA83: c2 04 00).
// Wywolania: 0x41DB9F (push [eax+4]) i 0x43D4D5 (push [esi+4]).
// BLEDNA deklaracja ret 8 powodowala crash 0xC0000096 na mapie S2A_HANDEL
// (pierwsze trafienie attachtovehicle -> stack underflow / EIP=0x19F990).
// ============================================================================
static int32_t __fastcall hook_canenter_44b9fd(void* self, void* edx, uint32_t unitIdx)
{
    int32_t r = o_canenter_44b9fd(self, edx, unitIdx);
    g_nCanEnter++;
    // self = KONTENER (0x41DB99: add ecx,[0x510BE0]), unitIdx = indeks jednostki.
    if (g_nCanEnterLog < 300) {
        g_nCanEnterLog++;
        uint32_t vtIdx = self ? *(uint32_t*)((char*)self + CT_VT_INDEX) : 0xFFFFFFFFu;
        clog("[canenter] container=%p vtIdx=%u unitIdx=%u -> %d caller=%p (#%llu)\n",
             self, vtIdx, unitIdx, r, __builtin_return_address(0),
             (unsigned long long)g_nCanEnter);
    }
    return r;
}

// ============================================================================
// 0x435554(unit, cel, out1, out2, arg4) - "jaka komende daje klikniecie".
// thiscall, 4 arg. stosu, `ret 0x10`; zwraca kod komunikatu.
//   cel  = [arg1] +0 = klasa celu 1..9 (tab. skokow 0x436140), +8 = id obiektu
//          klasa 6 = obiekt na mapie (sterta/sklad) -> galaz 0x435BC2 -> 0x435C1A
//   out1 = rekord akcji: +0 = opcode (0x11/0x16/0x2F/0x4F..0x53), +0xC = dobro
//   out2 = drugi rekord (np. opcode 0x11 przy braku budynku pracy)
// Dlaczego: objaw "Zmień Ekwipunek" = opcode 0x16; "zanies" = 0x53. Ten log
// rozstrzyga, ktora galaz zadzialala, bez zgadywania. TYLKO ODCZYT.
// Funkcja jest wolana co klatke przy hoverze -> logujemy wylacznie ZMIANE.
// ============================================================================
typedef int32_t (__fastcall *FnCmdAt)(void* self, void* edx, void* cel,
                                      void* out1, void* out2, void* a4);
static FnCmdAt  o_cmd_at_435554 = nullptr;
static uint64_t g_nCmdAt = 0, g_nCmdAtLog = 0;
static uint32_t g_cmdAtLast = 0xFFFFFFFFu;

static int32_t __fastcall hook_cmd_at_435554(void* self, void* edx, void* cel,
                                             void* out1, void* out2, void* a4)
{
    int32_t r = o_cmd_at_435554(self, edx, cel, out1, out2, a4);
    g_nCmdAt++;
    uint32_t klasa = 0xFFFFFFFFu, celId = 0xFFFFFFFFu;
    if (cel) {
        klasa = *(uint32_t*)cel;
        celId = *(uint32_t*)((char*)cel + 8);
    }
    uint32_t op1 = 0xFFFFFFFFu, op2 = 0xFFFFFFFFu;
    int32_t  g1 = -1, g2 = -1;
    if (r != 0 && out1) {
        op1 = *(uint8_t*)out1;
        g1  = *(int32_t*)((char*)out1 + 0xC);
    }
    if (r != 0 && out2) {
        op2 = *(uint8_t*)out2;
        g2  = *(int32_t*)((char*)out2 + 0xC);
    }
    uint32_t job = self ? *(uint32_t*)((char*)self + U_JOB) : 0xFFFFFFFFu;
    uint32_t key = (uint32_t)r ^ (op1 << 8) ^ ((uint32_t)(g1 & 0xFF) << 16)
                   ^ (op2 << 24) ^ klasa ^ (job << 4);
    if (key != g_cmdAtLast && g_nCmdAtLog < 1200) {
        g_cmdAtLast = key;
        g_nCmdAtLog++;
        clog("[cmd435554] unit=%p job=%u klasa=%u celId=%u -> kod=0x%X "
             "op1=0x%X good1=%d op2=0x%X good2=%d (#%llu)\n",
             self, job, klasa, celId, (unsigned)r, op1, g1, op2, g2,
             (unsigned long long)g_nCmdAt);
    }
    return r;
}

// ============================================================================
// Instalacja hookow
// ============================================================================

static bool g_installed = false;

static bool install_one(const char* name, uintptr_t addr, LPVOID detour, LPVOID* orig)
{
    MH_STATUS st = MH_CreateHook((LPVOID)addr, detour, orig);
    if (st != MH_OK) {
        clog("[init] BLAD %s: MH_CreateHook(0x%X) = %d\n", name, (unsigned)addr, (int)st);
        return false;
    }
    clog("[init] hook %s @0x%X OK\n", name, (unsigned)addr);
    return true;
}

// ============================================================================
// Detour: FUN_00412b62 - inicjalizuje tabelę 0x510c60 (landscapetype -> good ID)
// Oryginał wypełnia wpisy tylko dla dóbr 0-55. Po oryginale wypełniamy mapowanie
// z pliku CN.PLMOD/types/landscape_good_map.ini (można dodać nowe surowce
// bez przebudowy DLL).
// ============================================================================
static void __fastcall hook_init_landscape_table(void* self, void* edx)
{
    o_init_landscape_table(self, edx);
    // Po oryginalnej inicjalizacji wypełniamy mapowanie landscapetype -> good
    // z pliku CN.PLMOD/types/landscape_good_map.ini
    if (g_landscapeMapLoaded) {
        for (auto& kv : g_landscapeGoodMap) {
            uint32_t lt = kv.first;
            uint32_t good = kv.second;
            *(uint32_t*)(0x510c60 + lt * 4u) = good;
            clog("[lgm] table[%u] = %u (landscapetype->good)\n", lt, good);
            // Diagnostyka H2: pole +0x24 rekordu dobra tuz po wypelnieniu
            // tabeli 0x510c60. Wpis -1 = lookup rejestru typow krajobrazu
            // nie znalazl typu (konsumenci czytaja smieci spod array-0x8C).
            if (g_landscapeDiagCalls < 4) {
                g_landscapeDiagCalls++;
                diag_good_landscape("init_landscape_table", good);
            }
        }
    } else {
        clog("[lgm] Mapa nie wczytana - pomijam uzupełnienie tabeli 0x510c60\n");
    }
}

static bool install_hooks()
{
    MH_STATUS st = MH_Initialize();
    if (st != MH_OK && st != MH_ERROR_ALREADY_INITIALIZED) {
        clog("[init] MH_Initialize = %d\n", (int)st);
        return false;
    }
    bool ok = true;

    // Wczytaj mapping kategorii dobra z INI (przed instalacją hooków)
    LoadGoodCategoriesIni();

    // Wczytaj mapowanie landscapetype -> good ID z INI (przed instalacją hooków)
    LoadLandscapeGoodMapIni();

    // Wczytaj rejestr dobr modowanych (zastepuje zaszyte GOOD_COAL)
    LoadModdedGoodsIni();

    ok &= install_one("unit_tick(473461)",  VA_UNIT_TICK,  (LPVOID)&hook_unit_tick,  (LPVOID*)&o_unit_tick);
    ok &= install_one("dispatcher(46BAD7)", VA_DISPATCHER, (LPVOID)&hook_dispatcher, (LPVOID*)&o_dispatcher);
    ok &= install_one("potter(46D53A)",     VA_POTTER,     (LPVOID)&hook_potter,     (LPVOID*)&o_potter);
    ok &= install_one("case46BDC1(473695)", VA_CASE46BDC1, (LPVOID)&hook_case46bdc1, (LPVOID*)&o_case46bdc1);
    ok &= install_one("find_owner(43267F)", VA_FIND_OWNER, (LPVOID)&hook_find_owner, (LPVOID*)&o_find_owner);
    ok &= install_one("stock_add(44B910)",  VA_STOCK_ADD,  (LPVOID)&hook_stock_add,  (LPVOID*)&o_stock_add);
    ok &= install_one("gate 42DA65",        VA_GATE_42DA65,(LPVOID)&hook_gate_42da65,(LPVOID*)&o_gate_42da65);
    ok &= install_one("gate 42DB76",        VA_GATE_42DB76,(LPVOID)&hook_gate_42db76,(LPVOID*)&o_gate_42db76);
    ok &= install_one("sched 44A0D9",       VA_SCHED_44A0D9,(LPVOID)&hook_sched_44a0d9,(LPVOID*)&o_sched_44a0d9);
    ok &= install_one("gate 44B58A",        VA_GATE_44B58A,(LPVOID)&hook_gate_44b58a,(LPVOID*)&o_gate_44b58a);
    ok &= install_one("gate 42C977",        VA_GATE_42C977,(LPVOID)&hook_gate_42c977,(LPVOID*)&o_gate_42c977);
    ok &= install_one("gate 4316F3",        VA_GATE_4316F3,(LPVOID)&hook_gate_4316f3,(LPVOID*)&o_gate_4316f3);
    ok &= install_one("gate 431DDF",        VA_GATE_431DDF,(LPVOID)&hook_gate_431ddf,(LPVOID*)&o_gate_431ddf);
    ok &= install_one("gate 431CED",        VA_GATE_431CED,(LPVOID)&hook_gate_431ced,(LPVOID*)&o_gate_431ced);
    ok &= install_one("gate 431F37",        VA_GATE_431F37,(LPVOID)&hook_gate_431f37,(LPVOID*)&o_gate_431f37);
    // Transport (2026-11-14): slot dobra w kontenerze (revmap good->slot).
    // 0x4374F0 (rekord vehicletypes) wolamy bezposrednio z detouru - nie hookujemy.
    ok &= install_one("slot(44B9BD)",       VA_SLOT_44B9BD, (LPVOID)&hook_slot_44b9bd, (LPVOID*)&o_slot_44b9bd);
    // Diagnostyka transportu wegla (2026-11-18) - TYLKO LOG.
    ok &= install_one("ed3a(45ED3A)",       VA_ED3A_45ED3A, (LPVOID)&hook_ed3a_45ed3a, (LPVOID*)&o_ed3a_45ed3a);
    ok &= install_one("act5(46D265)",       VA_ACT5_46D265, (LPVOID)&hook_act5_46d265, (LPVOID*)&o_act5_46d265);
    // Porownanie piekarnia vs chata smolarza (2026-11-22) - TYLKO LOG.
    ok &= install_one("fc5a(45FC5A)",       VA_FC5A_45FC5A, (LPVOID)&hook_fc5a_45fc5a, (LPVOID*)&o_fc5a_45fc5a);
    ok &= install_one("ee0c(45EE0C)",       VA_EE0C_45EE0C, (LPVOID)&hook_ee0c_45ee0c, (LPVOID*)&o_ee0c_45ee0c);
    ok &= install_one("canenter(44B9FD)",   VA_CANENTER_44B9FD, (LPVOID)&hook_canenter_44b9fd, (LPVOID*)&o_canenter_44b9fd);
    // 2026-11-26: komenda z klikniecia (tylko log) - 0x16 ekwipunek vs 0x53 zanies.
    ok &= install_one("cmd(435554)",        VA_CMD_435554, (LPVOID)&hook_cmd_at_435554, (LPVOID*)&o_cmd_at_435554);
    ok &= install_one("tick 473618",        VA_TICK_473618,(LPVOID)&hook_tick_473618,(LPVOID*)&o_tick_473618);
    ok &= install_one("set_action(45C17B)",  VA_SET_ACTION,  (LPVOID)&hook_set_action,  (LPVOID*)&o_set_action);
    ok &= install_one("prod_finish(468BAE)", VA_PROD_FINISH, (LPVOID)&hook_prod_finish, (LPVOID*)&o_prod_finish);
    ok &= install_one("stock_write(431B53)", VA_STOCK_WRITE, (LPVOID)&hook_stock_write, (LPVOID*)&o_stock_write);
ok &= install_one("categorize(45CBBE)", VA_CATEGORIZE, (LPVOID)&hook_categorize, (LPVOID*)&o_categorize);
ok &= install_one("catbuild(4A82BB)", VA_CATBUILD, (LPVOID)&hook_catbuild, (LPVOID*)&o_catbuild);
// ok &= install_one("goodicon(47e381)", VA_DRAW_GOOD_ICON, (LPVOID)&hook_draw_good_icon, (LPVOID*)&o_draw_good_icon);
// NIE instalowac detourow 0x4E15B3 / 0x4E162E / 0x42F798 - patrz komentarz przy
// stalych VA_* (zla sygnatura, zwracaly smieci). Ikona węgla = patch 0x0015EB2.
ok &= install_one("qty>0(419587)", VA_0x419587_QTY, (LPVOID)&hook_0x419587_qty, (LPVOID*)&o_0x419587_qty);
// ------ diagnostyka wczytywania zapisu (osobny plik logs\\cnmod_diag.log) ------ok &= install_one("world_init(40704B)", VA_WORLD_INIT,   (LPVOID)&hook_world_init,   (LPVOID*)&o_world_init);
ok &= install_one("world_cleanup(407291)", VA_WORLD_CLEANUP, (LPVOID)&hook_world_cleanup, (LPVOID*)&o_world_cleanup);
ok &= install_one("gsmx_new(4190AE)",   VA_GSMX_NEW,   (LPVOID)&hook_gsmx_new,   (LPVOID*)&o_gsmx_new);
ok &= install_one("gsmx_load(41912C)",  VA_GSMX_LOAD,  (LPVOID)&hook_gsmx_load,  (LPVOID*)&o_gsmx_load);
ok &= install_one("save_loader(425EC5)",VA_SAVE_LOADER,(LPVOID)&hook_save_loader,(LPVOID*)&o_save_loader);
ok &= install_one("chunk_read(42A28D)", VA_CHUNK_READ, (LPVOID)&hook_chunk_read, (LPVOID*)&o_chunk_read);
// 2026-12-14: migracja starych zapisow - rekord stosu 0x184/0x188 -> 0x278 (S4a).
ok &= install_one("stack_pool_load(42688A)", VA_STACK_POOL_LOAD, (LPVOID)&hook_stack_pool_load, (LPVOID*)&o_stack_pool_load);
// 2026-12-21: migracja starych zapisow - rekord instancji pojazdu 0x54C -> 0x6D0 (S2-2).
ok &= install_one("vehicle_pool_load(40B7B1)", VA_VEHICLE_POOL_LOAD, (LPVOID)&hook_vehicle_pool_load, (LPVOID*)&o_vehicle_pool_load);
ok &= install_one("draw_building(4B74C8)", VA_DRAW_BUILDING,(LPVOID)&hook_draw_building,(LPVOID*)&o_draw_building);
ok &= install_one("init_landscape_table(412b62)", VA_INIT_LANDSCAPE_TABLE, (LPVOID)&hook_init_landscape_table, (LPVOID*)&o_init_landscape_table);
// ------ koniec diagnostyki ------
// DIAGNOSTYKA ANIMACJI NIESIENIA (2026-10-25) - TYLKO LOG, zero modyfikacji stanu.
// Wlaczamy WYLACZNIE funkcje o ZWERYFIKOWANEJ sygnaturze (thiscall, 0 arg. stosu):
//   0x4760BF (pickup) i 0x42CEA6 (para klatek animacji niesienia).
// NIE hookowac 0x42D575 (1 arg. stosu + `ret` = sprzatanie po stronie wywolujacego)
// ani 0x46B696 (lezy WEWNATRZ FUN_0046B621) - to powodowalo crash.
ok &= install_one("pickup(4760BF)",       VA_PICKUP_4760BF, (LPVOID)&hook_pickup_4760bf, (LPVOID*)&o_pickup_4760bf);
ok &= install_one("carry_frames(42CEA6)", VA_CARRY_FRAMES_42CEA6, (LPVOID)&hook_carry_frames_42cea6, (LPVOID*)&o_carry_frames_42cea6);
ok &= install_one("anim_lookup(45D14F)",  VA_ANIM_LOOKUP_45D14F, (LPVOID)&hook_anim_lookup_45d14f, (LPVOID*)&o_anim_lookup_45d14f);
ok &= install_one("anim_setup(45C23E)",   VA_ANIM_SETUP_45C23E,  (LPVOID)&hook_anim_setup_45c23e,  (LPVOID*)&o_anim_setup_45c23e);
// ok &= install_one("carry_render(42D575)", VA_CARRY_RENDER_42D575, (LPVOID)&hook_carry_render_42d575, (LPVOID*)&o_carry_render_42d575);
// ok &= install_one("gate_46B696",          VA_GATE_46B696,   (LPVOID)&hook_gate_46b696,   (LPVOID*)nullptr);
// ok &= install_one("carry_lookup(45C94B)", VA_CARRY_LOOKUP_45C94B, (LPVOID)&hook_carry_lookup_45c94b, (LPVOID*)nullptr);
// ok &= install_one("action_loop(46B621)", VA_ACTION_LOOP_46B621, (LPVOID)&hook_action_loop_46b621, (LPVOID*)&o_action_loop_46b621);
// ------ diagnostyka stosow na mapie (2026-11-10) - TYLKO LOG, bez zmian ------
// DIAGNOSTYKA STOSOW WEGLA (2026-11-10) - USUNIETA PO WERYFIKACJI FIXA
// ok &= install_one("drop_around(461AC5)", VA_DROP_AROUND, (LPVOID)&hook_drop_around, (LPVOID*)&o_drop_around);
// ok &= install_one("drop_one(4618BE)",    VA_DROP_ONE,    (LPVOID)&hook_drop_one,    (LPVOID*)&o_drop_one);

    if (ok) {
        st = MH_EnableHook(MH_ALL_HOOKS);
        if (st != MH_OK) {
            clog("[init] MH_EnableHook = %d\n", (int)st);
            return false;
        }
        clog("[init] wszystkie hooki zainstalowane i wlaczone\n");
    }
    return ok;
}

static void shutdown_hooks()
{
    if (!g_installed) return;
    MH_DisableHook(MH_ALL_HOOKS);
    MH_Uninitialize();
    clog("[exit] === PODSUMOWANIE ===\n"
         "[exit] unit_tick=%llu dispatcher=%llu potter=%llu case46BDC1=%llu\n"
         "[exit] find_owner=%llu (NULL=%llu) stock66: prod#=%llu sum=%lld | zuż#=%llu sum=%lld\n"
         "[exit] bramki: 42DA65=%llu 44B58A=%llu 42C977=%llu 4316F3=%llu 431DDF=%llu tick473618=%llu\n"
         "[exit] Faza1.6: 431CED=%llu 431F37=%llu probki ced(13/14)=%u ced(7-9)=%u ddf(13/14)=%u\n"
         "[exit] Faza3: set_action=%llu prod_finish=%llu stock_write=%llu\n[exit] carry_lookup calls=%d actionLoop calls=%d\n"
         "[exit] transport: slot66=%llu ed3a=%llu (log=%llu) act5=%llu (log=%llu) canenter=%llu (log=%llu)\n"
         "[exit] linii logu=%u\n",
         (unsigned long long)g_nUnitTick, (unsigned long long)g_nDispatcher,
         (unsigned long long)g_nPotter,   (unsigned long long)g_nCase46BDC1,
         (unsigned long long)g_nFindOwner, (unsigned long long)g_nFindOwnerNull,
         (unsigned long long)g_nStock66P, (long long)g_sum66P,
         (unsigned long long)g_nStock66N, (long long)g_sum66N,
         (unsigned long long)g_nG42DA65, (unsigned long long)g_nG44B58A,
         (unsigned long long)g_nG42C977, (unsigned long long)g_nG4316F3,
         (unsigned long long)g_nG431DDF, (unsigned long long)g_nTick473618,
         (unsigned long long)g_nG431CED, (unsigned long long)g_nG431F37,
         g_smpCED1314, g_smpCED79, g_smpDDF1314,
         (unsigned long long)g_nSetAction, (unsigned long long)g_nProdFinish,
         (unsigned long long)g_nStockWrite,
          g_carryLookupCalls,
         g_actionLoopCalls,
         (unsigned long long)g_nSlot66, (unsigned long long)g_nEd3a,
         (unsigned long long)g_nEd3aLog, (unsigned long long)g_nAct5,
         (unsigned long long)g_nAct5Log,
         (unsigned long long)g_nCanEnter, (unsigned long long)g_nCanEnterLog,
         g_lines);
    clog("[exit] cmp: fc5a=%llu (log=%llu) ee0c=%llu (log=%llu) cmpGate=%llu\n",
         (unsigned long long)g_nFc5a, (unsigned long long)g_nFc5aLog,
         (unsigned long long)g_nEe0c, (unsigned long long)g_nEe0cLog,
         (unsigned long long)g_nCmpGate);
    clog("[exit] cmd435554: calls=%llu log=%llu\n",
         (unsigned long long)g_nCmdAt, (unsigned long long)g_nCmdAtLog);
    clog("[exit] save: stack_pool_load=%llu migracje=%llu\n",
         (unsigned long long)g_nStackPoolLoad, (unsigned long long)g_nStackPoolMigrated);
    // DIAGNOSTYKA STOSOW WEGLA (2026-11-10) - USUNIETA
    // clog("[exit] stosy na mapie: around=%llu one=%llu (wegiel: around=%llu one=%llu) par=%u\n",
    //      (unsigned long long)g_nDropAround, (unsigned long long)g_nDropOne,
    //      (unsigned long long)g_nDropCoalAR, (unsigned long long)g_nDropCoalOne,
    //      g_dropSeenN);
}

// ============================================================================
// Eksporty (zgodne z include/cnmod_hook.h)
// ============================================================================

extern "C" bool CNMod_Initialize()
{
    if (g_installed) return true;
    g_installed = install_hooks();
    return g_installed;
}

extern "C" void CNMod_Shutdown()
{
    shutdown_hooks();
    g_installed = false;
}

extern "C" bool CNMod_RegisterJob(uint32_t jobId, void* handler, void* context)
{
    (void)jobId; (void)handler; (void)context;
    return false;  // Faza 3 (rejestracja custom jobow)
}

extern "C" void CNMod_UnregisterJob(uint32_t jobId) { (void)jobId; }
extern "C" uint32_t CNMod_GetCustomJobCount() { return 0; }
extern "C" bool CNMod_IsInitialized() { return g_installed; }

// ============================================================================
// DllMain
// ============================================================================

BOOL APIENTRY DllMain(HMODULE hModule, DWORD reason, LPVOID lpReserved)
{
    (void)lpReserved;
    switch (reason) {
    case DLL_PROCESS_ATTACH: {
        DisableThreadLibraryCalls(hModule);
        char path[MAX_PATH];
        GetCurrentDirectoryA(MAX_PATH, path);
        strncat(path, "\\logs\\cnmod_hook.log", MAX_PATH - strlen(path) - 1);
        g_log = fopen(path, "a");
        if (g_log) {
            clog("\n[cnmod] ===== cnmod_hook.dll Faza 1.6 (diagnostyka+) =====\n");
            clog("[cnmod] process base=0x%X\n", (unsigned)(uintptr_t)GetModuleHandleA(nullptr));
        }
        g_installed = install_hooks();
        if (g_installed) {
            diag_open();
        }
        break;
    }
    case DLL_PROCESS_DETACH:
        shutdown_hooks();
        diag_close();
        if (g_log) { fclose(g_log); g_log = nullptr; }
        break;
    }
    return TRUE;
}
