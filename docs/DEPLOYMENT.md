# Deployment Inwestora 4.0

## Cel

Mechanizm deploymentu buduje paczkę instalacyjną z aktualnego, czystego commita projektu.

```bash
./build_release.sh
```

Wynik trafia do:

```text
dist/Inwestor_4_<wersja>_linux.tar.gz
```

## Zawartość wydania

Wydanie zawiera:

- kod aplikacji,
- wymagane dane startowe,
- ikonę i szablon desktop,
- konfigurację domyślną,
- zależności Pythona,
- launcher,
- instalator środowiska uruchomieniowego,
- informacje o wersji i commicie.

Wydanie nie zawiera:

- repozytorium Git,
- środowiska `.venv`,
- testów,
- narzędzi deweloperskich,
- cache Pythona,
- lokalnych baz danych,
- backupów i eksportów użytkownika.

## Dane użytkownika

Instalacja i aktualizacja kodu nie powinny usuwać ani nadpisywać:

```text
~/.local/share/inwestor
~/.config/inwestor
~/.local/state/inwestor
```

## Kolejne wydania

Po dodaniu nowych funkcji, w tym backendu webowego, należy:

1. zakończyć etap czystym commitem,
2. uruchomić pełną regresję,
3. wykonać `./build_release.sh`,
4. przekazać nową paczkę na drugi komputer.

Dzięki temu każda kolejna paczka zawiera aktualny stan projektu.
