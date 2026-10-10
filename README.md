# Inwestor 5.0 RC1

**Inwestor** to aplikacja do zarządzania portfelem inwestycyjnym, analizy spółek oraz wspomagania decyzji inwestycyjnych.

Wersja **5.0 RC1** rozwija projekt w kierunku kompletnej aplikacji webowej działającej na własnym serwerze. Łączy portfel, dane rynkowe, analizę fundamentalną i techniczną, wyceny, raporty, automatyzację oraz integrację z Home Assistant.

> **Status:** Release Candidate
> **Platforma:** Debian Linux, amd64
> **Pakiet:** `inwestor 5.0.rc1`

## ☕ Wesprzyj rozwój Inwestora 5.0

Inwestor 5.0 jest darmowym projektem open-source, udostępnianym na licencji GPLv3.

Jeśli aplikacja jest dla Ciebie przydatna, możesz dobrowolnie wesprzeć jej dalszy rozwój.

[![Buy Me a Coffee](https://img.shields.io/badge/Buy_Me_a_Coffee-Wesprzyj_projekt-FFDD00?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/inwestor5)

Wsparcie jest całkowicie dobrowolne i nie jest wymagane do korzystania z aplikacji.

## Zrzuty ekranu

Zrzuty prezentują interfejs aplikacji, w tym konto demonstracyjne. Oceny raportów i spółek nie stanowią rekomendacji inwestycyjnych.

### Dashboard
![Główny Dashboard](docs/screenshots/dashboard.png)
*Główny panel aplikacji webowej.*

### AI Decision Center
![Ranking analityczny](docs/screenshots/decision_center.png)
*Ranking, priorytety i jakość danych.*

![Szczegóły analizy](docs/screenshots/decision_details.png)
*Wycena, ryzyko historyczne i filary oceny.*

### Market Intelligence
![Wyceny Fair Value](docs/screenshots/market_intelligence.png)
*Analiza fundamentalna i Fair Value.*

### Report Center
![Automatyczna ocena raportu](docs/screenshots/report_center.png)
*Ocena konkretnego raportu finansowego i jej uzasadnienie; nie jest rekomendacją kupna akcji.*

## Najważniejsze możliwości

### Portfel
- obsługa wielu rachunków inwestycyjnych,
- import operacji i transakcji XTB,
- bieżąca wartość portfela,
- wynik i historia wyników,
- analiza benchmarków,
- historia transakcji,
- plan kapitału i prywatna rezerwa gotówkowa,
- symulator portfela.

### Watchlista i rynek
- Watchlista 2.0,
- notowania GPW i USA,
- skaner rynku,
- historia kursu spółki,
- wskaźniki techniczne,
- podgląd arkusza zleceń BID/ASK,
- automatyczna aktualizacja danych.

### Decision Center
System wspomagający podejmowanie decyzji inwestycyjnych na podstawie wielu niezależnych źródeł danych.

Obejmuje m.in. poziomy decyzji i sygnały kupna, historię decyzji, ocenę jakości i kompletności danych, Decision Evidence, kolejkę działań oraz priorytety inwestycyjne.

Inwestor nie składa automatycznie zleceń maklerskich.

### Composite Rating
Composite Rating łączy wyniki różnych obszarów analizy w jeden widok pomagający porównywać spółki i ustalać priorytety. Obejmuje ranking, priorytety, szczegóły decyzji, ocenę jakości danych i kolejkę działań.

### Market Intelligence
Moduł analizy fundamentalnej obejmuje dane fundamentalne, sprawozdania finansowe, automatyczne pobieranie danych, Fair Value, wyceny porównawcze, kartę spółki oraz historię danych.

### Financial Health
Ocena kondycji finansowej spółek wykorzystuje m.in.:
- **Piotroski F-Score**,
- **Altman Z-Score**,
- **Beneish M-Score**.

Silnik kontroluje również kompletność danych potrzebnych do wyliczenia poszczególnych modeli.

### Dividend Center
Centrum Dywidend łączy rzeczywiste wypłaty zaimportowane z XTB, nadchodzące dywidendy, informacje o posiadanych akcjach, prognozowane kwoty brutto oraz filtrowanie według rachunku.

### Report Center
Centrum Raportów prezentuje nadchodzące publikacje wyników spółek i łączy je z kontekstem portfela, Watchlisty, danych fundamentalnych i ocen spółek.

### Automatyzacja
Inwestor posiada backend automatyzacji umożliwiający okresowe odświeżanie danych rynkowych i wykonywanie pełnych aktualizacji. System rozróżnia m.in. sesje GPW i USA oraz stan aktualności danych.

### Home Assistant

[Instrukcja instalacji i konfiguracji integracji Home Assistant](docs/HOME_ASSISTANT.md)
Integracja z Home Assistant obejmuje m.in. bezpieczny dostęp przez API token, monitoring stanu Inwestora, kontrolę aktualności danych, dane rynkowe, sygnały kupna, historię zmian sygnałów, dane dywidendowe, karty i sensory oraz powiadomienia mobilne dla wybranych zdarzeń.

### Wielu użytkowników
Wersja 5.0 posiada system użytkowników i mechanizmy izolacji prywatnych danych pomiędzy kontami, w tym logowanie, administratora, zarządzanie użytkownikami, sesje, API tokeny oraz prywatne Watchlisty i dane użytkownika.

## Instalacja na Debianie

Najprostszą metodą instalacji jest gotowy pakiet `.deb` dostępny w sekcji **Releases** projektu.

```bash
sudo apt install ./Inwestor_5_5.0_RC1_amd64.deb
```

Pakiet instaluje aplikację w `/opt/inwestor/AppDir` oraz usługę systemd `inwestor-backend.service`.

Stan usługi:

```bash
systemctl status inwestor-backend.service
```

## Pakiet 5.0 RC1

- **Plik:** `Inwestor_5_5.0_RC1_amd64.deb`
- **Package:** `inwestor`
- **Version:** `5.0.rc1`
- **Architecture:** `amd64`

SHA256:

```text
0339cf054f1fe234f860c68386ba0855842c7205fb4efa75555717a8691c0a3c
```

Weryfikacja:

```bash
sha256sum Inwestor_5_5.0_RC1_amd64.deb
```

## Dane aplikacji

Dane użytkownika nie są częścią kodu źródłowego ani pakietu publikowanego w repozytorium. Inwestor wykorzystuje własną bazę SQLite oraz mechanizmy migracji schematu bazy danych.

Przed aktualizacją produkcyjnej instalacji zalecane jest wykonanie kopii zapasowej danych.

## Bezpieczeństwo

Repozytorium nie powinno zawierać baz danych użytkownika, raportów XTB użytkownika, tokenów API, haseł, plików `.env`, prywatnych kluczy ani certyfikatów.

Nigdy nie publikuj takich danych w zgłoszeniach GitHub ani w commitach.

## Wersja RC

**5.0 RC1 jest wersją Release Candidate.**

Projekt jest aktywnie rozwijany. Przed użyciem nowej wersji na danych produkcyjnych zalecane jest posiadanie aktualnej kopii zapasowej.

## Zastrzeżenie

Inwestor jest narzędziem analitycznym i wspomagającym zarządzanie portfelem.

Prezentowane oceny, wyceny, sygnały, rankingi i inne wyniki analiz **nie stanowią rekomendacji inwestycyjnej**. Decyzje inwestycyjne użytkownik podejmuje samodzielnie.

## Pierwsze uruchomienie i automatyczne aktualizacje

Po instalacji pakietu Debian `.deb` aplikacja działa jako usługa systemowa z dedykowanym użytkownikiem systemowym `inwestor`. **Nie jest to konto do logowania w interfejsie WWW.**

1. Otwórz interfejs WWW Inwestora pod adresem serwera i portem skonfigurowanym podczas instalacji (zwykle `http://ADRES_SERWERA:8000`).
2. Przy pierwszym wejściu utwórz **pierwszego administratora aplikacji**. Wybierz nazwę użytkownika i hasło (minimum 12 znaków). To osobne konto aplikacyjne, niezależne od konta systemowego `inwestor`.
3. Zaloguj się na utworzone konto.
4. Zaimportuj własny raport transakcji z **XTB** w odpowiedniej funkcji importu. **Import XTB nie jest częścią automatycznej pełnej aktualizacji** — bez importu historia transakcji i stan portfela mogą być niekompletne.

### Automatyczna pełna aktualizacja

Inwestor ma harmonogram pełnej aktualizacji danych. **Domyślny termin to 03:00 czasu `Europe/Warsaw`**; w konkretnej instalacji godzina może zostać zmieniona. Aktualizacja obejmuje m.in. notowania, skaner rynku, dane fundamentalne i rankingi. Wykonywanie pełnej aktualizacji **przy każdym uruchomieniu aplikacji nie jest tu deklarowane**.

Pierwsze pobranie danych może potrwać dłużej. Aktualizacja danych rynkowych **nie pobiera automatycznie raportów XTB**. Po aktualizacji pakietu warto sprawdzić ustawienia harmonogramu, jeżeli były dostosowywane do lokalnych zadań kopii zapasowych.
