# Architektura Inwestora 4.0

## Cel architektury

Architektura Inwestora 4.0 została zaprojektowana tak, aby oddzielić:

- prezentację danych,
- logikę biznesową,
- analizę,
- przechowywanie danych.

Dzięki temu każda warstwa posiada jedną odpowiedzialność i może być rozwijana niezależnie.

---

# Główna architektura systemu

```
                    Inwestor 4.0

              Centrum Dowodzenia
                       │
                       ▼
                  Status Dnia
                       │
                       ▼
                Priority Engine
                       │
      ┌────────────────┼────────────────┐
      ▼                ▼                ▼
 PortfolioService   RiskService   CalendarService
      │                │                │
      └────────────────┼────────────────┘
                       ▼
               Pozostałe Services
                       │
                       ▼
                  Baza danych
```

---

# Warstwy systemu

## 1. UI

Odpowiada wyłącznie za prezentację danych.

Nie wykonuje analiz.

Nie komunikuje się bezpośrednio z bazą danych.

Przykłady:

- MainWindow
- zakładki
- okna dialogowe

---

## 2. Centrum Dowodzenia

Nowy ekran główny programu.

Jego zadaniem jest pokazanie wyłącznie informacji wymagających uwagi.

Centrum Dowodzenia nie wykonuje obliczeń.

Korzysta z widgetów.

---

## 3. Widgety

Każdy widget odpowiada za prezentację jednego obszaru.

Przykłady:

- StatusWidget
- PortfolioWidget
- OpportunitiesWidget
- ReviewWidget
- RiskWidget
- EventsWidget

Widget nigdy nie pobiera danych bezpośrednio z bazy.

---

## 4. Services

Services stanowią jedyne źródło danych dla interfejsu użytkownika.

Przykłady:

PortfolioService

RiskService

CalendarService

WatchlistService

MarketService

Services mogą korzystać z bazy danych oraz zewnętrznych źródeł danych.

---

## 5. Priority Engine

Priority Engine jest sercem Inwestora 4.0.

Jego zadaniem jest:

- analiza danych,
- ustalanie priorytetów,
- wybór informacji wymagających uwagi,
- przygotowanie komunikatów dla Centrum Dowodzenia.

Priority Engine nie wyświetla danych.

Priority Engine nie komunikuje się z użytkownikiem.

---

## 6. Database

Warstwa odpowiedzialna za trwałe przechowywanie danych.

Przykłady:

- portfel
- historia transakcji
- notowania
- kalendarz wydarzeń
- konfiguracja
- profile użytkownika

---

# Przepływ danych

Przykład:

```
Baza danych

↓

PortfolioService

↓

Priority Engine

↓

PortfolioWidget

↓

Centrum Dowodzenia

↓

Użytkownik
```

Każda informacja przechodzi przez jasno określone warstwy.

---

# Zależności

Dozwolone:

```
UI

↓

Widget

↓

Service

↓

Database
```

Niedozwolone:

```
UI

↓

Database
```

oraz:

```
Widget

↓

SQL
```

---

# Najważniejsze zasady architektoniczne

1. UI nie zna bazy danych.

2. Widgety nie zawierają logiki biznesowej.

3. Services udostępniają dane.

4. Priority Engine ustala priorytety informacji.

5. Centrum Dowodzenia pokazuje wyłącznie informacje wymagające uwagi.

6. Każdy moduł posiada jedną odpowiedzialność.

7. Nowe funkcje rozwijają istniejącą architekturę.

8. Działające moduły 3.10 pozostają do czasu pełnej migracji.

---

# Rozwój projektu

Inwestor 4.0 rozwijany jest ewolucyjnie.

Nowe komponenty powstają obok istniejących.

Po zakończeniu migracji starsze moduły mogą zostać uproszczone lub usunięte.

Priorytetem jest zachowanie stabilności aplikacji podczas całego procesu rozwoju.
