# Inwestor 4.0 RC1

> Osobiste Centrum Dowodzenia Inwestora

---

# O projekcie

Inwestor 4.0 jest aplikacją desktopową wspomagającą podejmowanie decyzji inwestycyjnych.

Projekt powstał z bardzo prostego powodu.

Autor nie ma czasu codziennie analizować wszystkich interesujących go spółek oraz śledzić setek informacji napływających z rynku.

Zamiast przeglądać dziesiątki stron internetowych, raportów i komunikatów, chce w ciągu kilkudziesięciu sekund otrzymać odpowiedź na jedno pytanie:

> **Czy dzisiaj jest coś, co wymaga mojej uwagi?**

To jest główny cel projektu.

---

# Misja

Inwestor 4.0 monitoruje rynek, portfel oraz wydarzenia giełdowe.

Nie pokazuje wszystkich informacji.

Pokazuje wyłącznie te informacje, które mogą mieć wpływ na decyzje inwestycyjne użytkownika.

Program nie ma zastępować inwestora.

Ma oszczędzać jego czas.

---

# Główne cele

Po uruchomieniu programu użytkownik powinien wiedzieć:

- jaka jest wartość portfela,
- czy pojawiła się okazja zakupu,
- czy któraś pozycja wymaga przeglądu,
- jakie wydarzenia giełdowe są istotne,
- jaki jest poziom ryzyka,
- czy może spokojnie zamknąć program.

---

# Filozofia

Inwestor 3.x odpowiadał na pytanie:

> Co dzieje się w moim portfelu?

Inwestor 4.0 odpowiada na pytanie:

> Co powinienem zrobić dzisiaj?

To jest podstawowa różnica pomiędzy obiema generacjami programu.

---

# Architektura

Program składa się z pięciu głównych warstw.

```
Centrum Dowodzenia

↓

Widgety

↓

Services

↓

Silniki analityczne

↓

Baza danych
```

Każda warstwa ma jedną odpowiedzialność.

---

# Najważniejsze zasady

- UI nie komunikuje się bezpośrednio z bazą danych.
- Dane są udostępniane przez Services.
- Widgety pobierają dane wyłącznie z Services.
- Każda nowa funkcja musi realizować misję projektu.
- Kod ma być prosty do testowania.
- Git jest jedynym źródłem historii zmian.

---

# Status projektu

Aktualna wersja:

**Inwestor 4.0 RC1**

Projekt rozwijany jest metodą małych, testowalnych kroków.

Każdy etap kończy się:

- działającą aplikacją,
- testem,
- commitem Git.
