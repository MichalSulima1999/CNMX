# RE — Analiza partia 4 (20 funkcji, 0x403572–0x403fdf)

| Adres | Opis (roboczy) | Wywołania kluczowe | Stringi |
|---|---|---|---|
| 0x403572 | Helper (brak callees) | — | — |
| 0x403584 | Main entry/init | FUN_00401000, FUN_00401603, FUN_004023a2, FUN_00402401, FUN_00402471, FUN_00479121, FUN_0047a0d1, FUN_0047a106 | — |
| 0x403620 | memset helper | _memset | — |
| 0x40365d | Wrapper → 0x403679 | FUN_00403679, FUN_004e5628 | — |
| 0x403679 | Wrapper → 0x40381b | FUN_0040381b, FUN_004e5628 | — |
| 0x4036b2 | DMManager init (DirectMusic) | KERNEL32::LoadLibraryA, KERNEL32::GetProcAddress, FUN_00411559, _memset, FUN_004e5628 | DMManager: geInitSynthesizer failed, geCreateInstance failed, GetProcAddress failed, GetInterface2, LoadLibrary failed, gedx8musicdrv.dll |
| 0x40381b | DMManager destroy | KERNEL32::FreeLibrary, FUN_00403aaf, FUN_00411559, _memset, FUN_004e5628 | DMManager: geDestroyAudiopath/Activate/DestroySegment failed |
| 0x403937 | DMManager volume | FUN_00411559, WINMM::timeGetTime, FUN_004e5628 | DMManager: geSetVolumeOfAudiopath failed |
| 0x403998 | DMManager segment manager | FUN_00403aaf, FUN_00403adf, FUN_00403ce2 | — |
| 0x403a09 | Helper (brak callees) | — | — |
| 0x403a0d | DMManager master volume | FUN_00403aaf, FUN_00411559, FUN_004e5628, FUN_004e6624, __ftol | DMManager: geSetMasterVolume failed |
| 0x403aaf | Helper (brak callees) | — | — |
| 0x403adf | DMManager audiopath create | FUN_00403aaf, FUN_00403ce2, FUN_00403e34, FUN_00403ed8, FUN_00411559, _memset, FUN_004e5628 | DMManager: geActivateAudiopath/CreateAudiopath/LoadCachedObject failed, No free segment entry |
| 0x403ce2 | DMManager playback | FUN_00403ed8, FUN_00411559, WINMM::timeGetTime, FUN_004e5628 | data\gui\fonts\font10.fnt, DMManager: geSetVolumeOfAudiopath/StartSegmentPlayback/GetPlaybackStateOfSegment failed |
| 0x403e34 | Helper (brak callees) | — | — |
| 0x403ed8 | Helper (brak callees) | — | — |
| 0x403f0d | memset helper | _memset | — |
| 0x403f2a | Wrapper → 0x403fdf | FUN_00403fdf | — |
| 0x403f37 | MCI (muzyka) | WINMM::mciSendCommandA, FUN_004040da, FUN_00404337, FUN_0040437b, FUN_004e556b, _memset | — |
| 0x403fdf | MCI (muzyka) | WINMM::mciSendCommandA, WINMM::mixerClose, FUN_004040da, FUN_0040412c, FUN_004042ca, _memset | — |

Uwagi: to audio/muzyka (DirectMusic/MCI). Rdzeń produkcji/budynków zaczyna się od 0x43xxxx.