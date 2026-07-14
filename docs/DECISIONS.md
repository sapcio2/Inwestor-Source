# Dziennik decyzji architektonicznych

Dokument zawiera najważniejsze decyzje podjęte podczas rozwoju Inwestora 4.0.

---

## 2026-07-14

### Rozpoczęcie projektu Inwestor 4.0 RC1

Decyzja:

Rozwijamy Inwestora 4.0 jako ewolucję wersji 3.10.

Powód:

Wersja 3.10 zawiera stabilne moduły, które będą stopniowo wykorzystywane przez nową architekturę.

---

## Dokumentacja

Decyzja:

Najpierw tworzona jest architektura projektu, dopiero później implementacja nowych funkcji.

Powód:

Spójna architektura ogranicza ryzyko powstawania przypadkowego kodu.

---

## Centrum Dowodzenia

Decyzja:

Nowym ekranem głównym programu jest Centrum Dowodzenia.

Powód:

Użytkownik powinien otrzymać najważniejsze informacje w ciągu około 30 sekund.

---

## Widgety

Decyzja:

Widgety odpowiadają wyłącznie za prezentację danych.

Powód:

Rozdzielenie logiki biznesowej od interfejsu użytkownika.

---

## Services

Decyzja:

Warstwa Services jest jedynym źródłem danych dla UI.

Powód:

Łatwiejsze testowanie oraz utrzymanie projektu.

---

## Priority Engine

Decyzja:

Silnik ustala priorytety informacji zamiast podejmować decyzje inwestycyjne.

Powód:

Program wspiera inwestora, ale nie zastępuje jego oceny.

---

## Rozwój projektu

Decyzja:

Projekt rozwijany jest metodą małych, działających kroków.

Każdy etap kończy się:

- działającą aplikacją,
- testami,
- aktualizacją dokumentacji,
- commitem Git.

---

## Główna zasada projektu

Każda nowa funkcja musi odpowiadać na pytanie:

> Czy oszczędza czas inwestora lub pomaga mu podjąć lepszą decyzję?

Jeżeli odpowiedź brzmi "nie", funkcja nie trafia do Centrum Dowodzenia.
