# 02_PRINCIPLES.md

# Zasady Projektowe Inwestora 4.0

## Cel dokumentu

Dokument definiuje zasady, których należy przestrzegać podczas rozwoju Inwestora 4.0.

Każda nowa funkcjonalność powinna być zgodna z poniższymi zasadami.

---

# 1. Program oszczędza czas inwestora

Najważniejszym zadaniem Inwestora 4.0 jest ograniczenie ilości czasu potrzebnego na codzienną analizę rynku.

Program monitoruje dane automatycznie i pokazuje wyłącznie informacje wymagające uwagi.

---

# 2. Centrum Dowodzenia jest najważniejszym ekranem

Po uruchomieniu programu użytkownik powinien w ciągu około 30 sekund wiedzieć:

- czy powinien coś kupić,
- czy powinien coś sprzedać,
- czy ryzyko portfela jest akceptowalne,
- jakie wydarzenia wymagają uwagi,
- czy może zakończyć analizę.

---

# 3. Widgety nie zawierają logiki biznesowej

Widget odpowiada wyłącznie za prezentację danych.

Cała logika biznesowa znajduje się w warstwie Services oraz Decision Engine.

---

# 4. Services są jedynym źródłem danych dla interfejsu

UI nigdy nie komunikuje się bezpośrednio z bazą danych.

Schemat przepływu danych:

UI

↓

Widget

↓

Service

↓

Decision Engine

↓

Database

---

# 5. Jedna odpowiedzialność

Każdy moduł powinien mieć jedno, jasno określone zadanie.

Przykłady:

PortfolioService
→ zarządzanie portfelem

RiskService
→ analiza ryzyka

CalendarService
→ wydarzenia giełdowe

DecisionEngine
→ rekomendacje

---

# 6. Nie dublujemy logiki

Jeżeli dana funkcja już istnieje, należy ją wykorzystać.

Nie tworzymy drugiej implementacji tego samego algorytmu.

---

# 7. AI nie podejmuje decyzji

AI nie decyduje za inwestora.

AI:

- wyjaśnia rekomendacje,
- tłumaczy wyniki analiz,
- pomaga interpretować dane.

Ostateczna decyzja zawsze należy do użytkownika.

---

# 8. Każda funkcja musi mieć wartość biznesową

Przed rozpoczęciem implementacji należy odpowiedzieć na pytania:

- Jaki problem rozwiązuje?
- Czy oszczędza czas inwestora?
- Czy poprawia jakość decyzji?

Jeżeli odpowiedź brzmi "nie", funkcja nie powinna być implementowana.

---

# 9. Każdy etap kończy się działającą aplikacją

Każdy commit powinien spełniać następujące warunki:

- aplikacja uruchamia się poprawnie,
- zmiana została przetestowana,
- Git nie zawiera niepotrzebnych plików,
- dokumentacja jest aktualna.

---

# 10. Architektura jest ważniejsza niż ilość kodu

Kod można zawsze dopisać.

Źle zaprojektowaną architekturę bardzo trudno naprawić.

Dlatego każda większa zmiana powinna być poprzedzona analizą wpływu na cały system.

---

# Motto projektu

> Nie budujemy programu pokazującego dane.

> Budujemy osobiste Centrum Dowodzenia inwestora.

Każda nowa funkcja powinna przybliżać projekt do realizacji tej wizji.

# 11. Ewolucja zamiast rewolucji

Inwestor 4.0 rozwijany jest jako ewolucja Inwestora 3.10.

Działające moduły nie są usuwane, dopóki ich następcy nie zostaną ukończeni i przetestowani.

Nowe funkcje powstają jako rozszerzenie istniejącej architektury, a nie jej całkowite zastąpienie.
