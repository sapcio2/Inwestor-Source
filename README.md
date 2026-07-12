# Inwestor 3.10.0 — Automatyczny Doradca i Daily Briefing

Wersja 3.10.0 domyka serię 3.x jednym raportem odpowiadającym na pytanie:
co zrobić dzisiaj?

## Nowy ekran

```text
DECYZJE → Daily Briefing
```

## Plan na dziś

Raport pokazuje:

- decyzję dnia,
- wartość i wynik portfela,
- ocenę oraz pewność danych,
- temperaturę rynku,
- gotówkę, rezerwę i planowane zakupy,
- najważniejsze priorytety,
- wydarzenia zaplanowane na dziś.

Możliwe decyzje dnia:

```text
NAJPIERW OGRANICZ RYZYKO
SĄ WARUNKOWE OKAZJE
ZACHOWAJ OSTROŻNOŚĆ PRZED WYDARZENIAMI
BRAK PILNYCH DZIAŁAŃ
```

## Plan warunkowy

Zakładka `Plan warunkowy` tworzy reguły:

```text
Jeżeli kurs pozostanie w strefie KUP 2
→ kup określoną liczbę akcji w transzach

Jeżeli raport zostanie opublikowany
→ przelicz ocenę przed decyzją

Jeżeli pozycja pozostanie przeważona
→ nie zwiększaj jej
```

## Tydzień

Program porównuje wynik ostatnich 7 dni z WIG, jeżeli dostępne są:

- migawki wartości portfela,
- pobrane dane benchmarku.

Pokazuje również temperaturę rynku na podstawie najnowszego skanera.

## Alerty

Osobna zakładka zbiera:

- ostrzeżenia pozycji,
- ryzyko koncentracji,
- pilne wydarzenia,
- sygnały wymagające redukcji lub uzupełnienia danych.

## Historia

Przycisk `Zapisz briefing` przechowuje:

- decyzję dnia,
- wartość portfela,
- ocenę i pewność,
- gotówkę i rezerwę,
- planowane zakupy,
- ocenę rynku,
- pełny raport.

## Instalacja

```bash
cd ~
unzip ~/Pobrane/Inwestor_3.10.0_Debian.zip
cd ~/Inwestor_3.10.0
chmod +x install.sh start.sh install_desktop.sh run_tests.py
./install.sh
./start.sh
```

Dane pozostają w:

```text
~/.local/share/inwestor/
```

Schemat bazy zostanie podniesiony do wersji 310.

## Przed wygenerowaniem briefingu

Dla najlepszych wyników:

1. Zaktualizuj notowania.
2. Uruchom skaner.
3. Pobierz fundamenty.
4. Przelicz wyceny.
5. Pobierz wydarzenia.
6. Zapisuj codzienne migawki portfela.
7. Wpisz aktualną gotówkę i kliknij `Generuj briefing`.

Raport nie składa zleceń i nie stanowi rekomendacji inwestycyjnej.
