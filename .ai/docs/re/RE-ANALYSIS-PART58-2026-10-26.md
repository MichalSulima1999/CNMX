# RE — Analiza partia 58 (wyszukiwanie wywołań kluczowych funkcji)

Wyszukiwanie po pseudokodzie (Select-String):

| Funkcja | Wynik |\n|---|---|\n| 0x42da65 (bramka produkcji) | tylko sama siebie (brak bezpośrednich wywołań w pseudokodzie) |\n| 0x44a98a (scheduler produkcji) | tylko sama siebie |\n| 0x43e8a7 (job assignment) | tylko sama siebie |\n

Uwagi:
- Brak bezpośrednich wywołań sugeruje wywołanie pośrednie (vtable / wskaźnik funkcji / dispatcher 0x46bad7).
- Warto sprawdzić dispatcher 0x46bad7 i 0x44319a (tick jednostki).

Następny krok: partia 59 lub zakończenie.
