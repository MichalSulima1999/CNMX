# RE — Analiza partia 5 (20 funkcji, 0x404041–0x404816)

| Adres | Opis (roboczy) | Wywołania kluczowe | Stringi |
|---|---|---|---|
| 0x404041 | MCI (muzyka) | WINMM::mciSendCommandA, FUN_00403f37, FUN_00403fdf, FUN_0040424a, FUN_00404337 | — |
| 0x4040da | MCI (muzyka) | WINMM::mciSendCommandA, FUN_00403f37, FUN_0040412c, FUN_00404337 | — |
| 0x40412c | MCI (muzyka) | WINMM::mciSendCommandA, FUN_00403f37, FUN_00404337, _memset | — |
| 0x4041a7 | MCI helper | FUN_00403f37, FUN_00404041, FUN_0040412c, FUN_0040424a | — |
| 0x40424a | MCI (muzyka) | WINMM::mciSendCommandA, FUN_00403f37, FUN_00404337 | — |
| 0x404292 | Mixer (volume) | WINMM::mixerGetControlDetailsA, FUN_00403f37 | — |
| 0x4042ca | Mixer (volume) | WINMM::mixerSetControlDetails, FUN_00403f37 | — |
| 0x40430a | Wrapper → 0x40412c | FUN_0040412c | — |
| 0x404337 | MCI error reporting | WINMM::mciGetErrorStringA, FUN_004e5400, FUN_004e5410 | CCDAudioManager error: |
| 0x40437b | Mixer init | WINMM::mixerGetControlDetailsA, WINMM::mixerGetLineControlsA, WINMM::mixerGetLineInfoA, WINMM::mixerOpen, WINMM::mixerGetNumDevs, _memset | — |
| 0x404506 | memset helper | _memset | — |
| 0x404520 | Helper | FUN_0040467f, FUN_00404710 | — |
| 0x404538 | DirectShow/OLE init | KERNEL32::MultiByteToWideChar, OLE32::CoCreateInstance, FUN_0040467f, FUN_0040478e, FUN_00406621 | — |
| 0x40467f | Helper (brak callees) | — | — |
| 0x4046e9 | Helper (brak callees) | — | — |
| 0x404710 | Helper (brak callees) | — | — |
| 0x404730 | Helper (brak callees) | — | — |
| 0x40478e | OLE/COM init | OLE32::CoInitialize, OLE32::CoCreateInstance | — |
| 0x4047d3 | Helper init | FUN_00404998, _memset | — |
| 0x404816 | Helper | FUN_00404c99, FUN_0040504e, FUN_00405208 | — |

Uwagi: audio (MCI/mixer) i COM. Rdzeń produkcji/budynków zaczyna się od 0x43xxxx. Kolejne partie będą szły dalej; po zakończeniu 0x40xxxx przejdziemy do 0x41xxxx itd.