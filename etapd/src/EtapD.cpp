// EtapD.cpp
#define __USE_MINGW_ANSI_STDIO 1
#include <windows.h>
#include "patches.h"
#include "MinHook.h"

static const char* DLL_NAME = "EtapD.dll";

static void etapd_minhook_init(void)
{
    MH_STATUS st = MH_Initialize();
    if (st != MH_OK) {
        etapd_log("[%s] MinHook MH_Initialize failed: %d\n", DLL_NAME, (int)st);
        return;
    }
    etapd_log("[%s] MinHook initialized\n", DLL_NAME);
}

extern "C" __declspec(dllexport) BOOL WINAPI EtapD_TestExport(void)
{
    return TRUE;
}

BOOL WINAPI DllMain(HINSTANCE hInst, DWORD reason, LPVOID)
{
    (void)hInst;
    if (reason == DLL_PROCESS_ATTACH) {
        DisableThreadLibraryCalls(hInst);
        etapd_log("[%s] loaded, PID=%lu\n", DLL_NAME, GetCurrentProcessId());
        int ok = etapd_apply_patches();
        etapd_log("[%s] patches applied: %d/%u ok\n", DLL_NAME, ok, (unsigned)PATCH_COUNT_ED);
        etapd_minhook_init();
    }
    return TRUE;
}