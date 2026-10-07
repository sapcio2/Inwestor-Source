# Inwestor 5.0 RC1

**Inwestor** to aplikacja do zarządzania portfelem inwestycyjnym, analizy spółek oraz wspomagania decyzji inwestycyjnych.

Wersja **5.0 RC1** rozwija projekt w kierunku kompletnej aplikacji webowej działającej na własnym serwerze. Łączy portfel, dane rynkowe, analizę fundamentalną i techniczną, wyceny, raporty, automatyzację oraz integrację z Home Assistant.

> **Status:** Release Candidate
> **Platforma:** Debian Linux, amd64
> **Pakiet:** `inwestor 5.0.rc1`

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
69ea6d2bcb85d998d4a18aa7b8ba7a48b83f3e151dcdb7d50d040845193f560d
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
