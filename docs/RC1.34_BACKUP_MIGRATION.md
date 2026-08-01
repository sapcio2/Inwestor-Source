# RC1.34 — Backup i migracja profilu

## Przeniesienie Inwestora na drugi komputer

1. Na dotychczasowym komputerze otwórz zakładkę **Profil i przenoszenie**.
2. Kliknij **Utwórz backup .inv**.
3. Zapisz plik `.inv` na nośniku USB, zasobie sieciowym albo innym bezpiecznym miejscu.
4. Zainstaluj tę samą lub nowszą zgodną wersję Inwestora na drugim komputerze.
5. Otwórz **Profil i przenoszenie** i wybierz **Przywróć backup .inv**.
6. Kreator sprawdzi integralność, wersję schematu i ewentualną potrzebę migracji.
7. Przed zastąpieniem bieżącego profilu aplikacja utworzy automatyczny backup bezpieczeństwa.
8. Po zakończeniu sprawdź komunikat końcowy oraz podstawowe dane portfela i Watchlisty.

## Zasady bezpieczeństwa

- Ręczne backupy są przechowywane niezależnie od automatycznej retencji.
- Automatyczne kopie bezpieczeństwa powstają przed importem profilu.
- Przywracanie jest transakcyjne. W razie błędu dotychczasowy profil jest odtwarzany.
- Profil z nowszą, nieobsługiwaną wersją schematu zostaje odrzucony przed zmianą danych.
- Archiwum jest kontrolowane pod kątem niebezpiecznych ścieżek, linków symbolicznych, rozmiaru i sum kontrolnych.
- Po migracji wykonywane są kontrole integralności SQLite i kluczy obcych.

## Zakres walidacji RC1.34.6c

Automatyczne testy symulują dwa oddzielne komputery w katalogach tymczasowych i sprawdzają:

- eksport kompletnego profilu,
- inspekcję manifestu,
- przywrócenie aktualnego profilu,
- migrację starszego schematu,
- zachowanie konfiguracji, skanera, raportów i plików XTB,
- utworzenie backupu przed importem,
- odrzucenie nowszego schematu,
- rollback po błędzie podczas podmiany plików,
- pełną kolejność zdarzeń kreatora migracji.

Testy nie korzystają z prawdziwej bazy ani konfiguracji użytkownika.
