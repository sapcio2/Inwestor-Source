# Integracja Inwestor 5.0 z Home Assistant

Integracja niestandardowa **Inwestor 5.0** umożliwia odczyt danych backendu Inwestora w Home Assistant. Wersja komponentu potwierdzona w `manifest.json`: **0.3.13**. Integracja korzysta z lokalnego odpytywania API (`local_polling`) i tokenu Bearer.

> Instrukcja dotyczy plików obecnych w repozytorium. Dostępność konkretnych sensorów i powiadomień zależy od konfiguracji backendu, uprawnień użytkownika i wersji instalacji. Nie umieszczaj tokenów API w repozytorium ani zrzutach ekranu.

## Galeria integracji

Poniższe ekrany przedstawiają konfigurację i możliwości integracji. **Portfel zawiera dane demonstracyjne, a prywatne pozycje na ekranie dywidend zostały zakryte.** Pozostałe ekrany pokazują przykładowy stan aplikacji w chwili wykonania zrzutu; wyniki analiz i alerty mogą się zmieniać.

### Konfiguracja połączenia

![Formularz połączenia Inwestor 5.0 z Home Assistant](screenshots/home_assistant/configuration.png)

### Portfel — widok demonstracyjny

![Demonstracyjny portfel Inwestora w Home Assistant](screenshots/home_assistant/portfolio_demo.png)

*Wizualizacja demonstracyjna wygenerowana na podstawie układu aplikacji; nie jest wiernym zrzutem działającej instalacji. Wszystkie wartości są fikcyjne.*

### Raporty finansowe

![Karty oceny raportów finansowych](screenshots/home_assistant/reports.png)

### Dywidendy — prywatne pozycje zakryte

![Kalendarz dywidend z zakrytymi prywatnymi pozycjami](screenshots/home_assistant/dividends_redacted.png)

### Sygnały kupna

![Sygnały KUP1 KUP2 KUP3 w Home Assistant](screenshots/home_assistant/signals.png)

### Monitoring systemu

![Status backendu oraz aktualizacji GPW i USA](screenshots/home_assistant/system.png)

## 1. Wymagania

- Uruchomiony backend Inwestor 5.0 dostępny z sieci Home Assistant, np. `http://ADRES_SERWERA:8000` (adres przykładowy — użyj własnego).
- Konto Inwestora z dostępem do danych udostępnianych Home Assistant i **token API** wygenerowany dla tego konta.
- Home Assistant z możliwością instalowania integracji niestandardowych w katalogu `/config/custom_components/`.
- Dla karty kalendarza dywidend: osobna niestandardowa karta Lovelace **`custom:button-card`** (nie jest dostarczana z integracją).

## Generowanie tokenu API i konfiguracja `secrets.yaml`

### A. Utworzenie tokenu w Inwestorze

Token tworzy **backend Inwestora**, nie Home Assistant. Endpoint `POST /api/v1/auth/api-tokens` wymaga uwierzytelnienia jako użytkownik Inwestora, przyjmuje JSON `{"name":"Home Assistant"}` i zwraca pełny sekret **tylko raz**. Token dziedziczy uprawnienia konta, na którym został utworzony.

Najprostsza metoda bez wpisywania hasła do terminala:

1. Zaloguj się do Inwestora w przeglądarce.
2. W tej samej przeglądarce otwórz `http://ADRES_SERWERA:8000/docs` (o ile dokumentacja API jest włączona).
3. Znajdź **POST `/api/v1/auth/api-tokens`**, wybierz **Try it out**, wpisz:

   ```json
   {"name": "Home Assistant"}
   ```

4. Kliknij **Execute**. Poprawna odpowiedź ma status **201** i pole `token`. **Skopiuj sekret od razu do bezpiecznego miejsca**; nie pokazuj go w zrzutach ekranu, logach ani zgłoszeniach. Jeśli otrzymasz 401/403, sprawdź, czy sesja przeglądarki jest aktywna i czy dokumentacja API używa jej uwierzytelnienia. Nie należy zakładać, że samo otwarcie `/docs` uwierzytelnia żądanie.

Alternatywnie wywołaj ten sam endpoint z dowolnego klienta HTTP mającego **ważną sesję uwierzytelnioną w Inwestorze**. Nie publikuj ciasteczek sesyjnych ani haseł. Aby wyświetlić metadane własnych tokenów (bez sekretów), użyj `GET /api/v1/auth/api-tokens`. Aby unieważnić token, użyj `DELETE /api/v1/auth/api-tokens/{token_id}`. Po unieważnieniu trzeba utworzyć nowy token i zaktualizować konfigurację HA.

### B. Zapis w Home Assistant

Otwórz `/config/secrets.yaml` w Home Assistant. Dla **dodatkowych sensorów REST** możesz przechowywać osobno sam token i kompletny nagłówek Bearer:

```yaml
inwestor_api_token: "TUTAJ_WKLEJ_TOKEN_BEZ_BEARER"
inwestor_ha_authorization: "Bearer TUTAJ_WKLEJ_TEN_SAM_TOKEN"
```

Jeśli Twoja konfiguracja sensorów REST odwołuje się do adresów z `secrets.yaml`, zachowaj również istniejące klucze `inwestor_api_sensors_url` i `inwestor_api_health_url`, podając w nich **rzeczywiste adresy endpointów zgodne z własną konfiguracją**. Nie kopiuj przykładowych końcówek URL jako gotowych adresów.

Przykładowe użycie sekretu w konfiguracji **REST YAML**:

```yaml
headers:
  Authorization: !secret inwestor_ha_authorization
```

Ten fragment jest tylko przykładem nagłówka w konfiguracji REST; musi znaleźć się w odpowiednim miejscu definicji sensora. Sam plik `secrets.yaml` **nie tworzy sensorów ani integracji**.

**Natywna integracja Inwestor 5.0:** w formularzu **Ustawienia → Urządzenia i usługi → Inwestor 5.0** wpisz **sam token bez `Bearer`**. Integracja sama tworzy nagłówek `Authorization: Bearer <token>`. Standardowe pole tekstowe formularza nie interpretuje `!secret`, więc nie wpisuj tam dosłownie `!secret inwestor_api_token`.

### C. Kontrola i bezpieczeństwo

- Po dodaniu tokenu sprawdź encje Inwestora w **Narzędzia deweloperskie → Stany** i status integracji.
- Przy błędzie **401/403** sprawdź konto, ważność tokenu i to, czy nie dodano `Bearer` podwójnie.
- Ogranicz dostęp do `/config/secrets.yaml`; nie dodawaj go do GitHuba. Nie wklejaj tokenów ani wartości nagłówka do publicznych zgłoszeń.
- Jeśli token wycieknie, unieważnij go w Inwestorze i wygeneruj nowy. Zmiana wpisu w `secrets.yaml` nie unieważnia starego tokenu.

## 2. Instalacja komponentu

W repozytorium źródła komponentu znajdują się w:

```text
integrations/home_assistant/custom_components/inwestor/
```

Skopiuj **cały katalog `inwestor`** do katalogu konfiguracji Home Assistant, tak aby powstał plik:

```text
/config/custom_components/inwestor/manifest.json
```

W katalogu powinny znajdować się również `__init__.py`, `config_flow.py`, `coordinator.py`, `sensor.py`, `binary_sensor.py`, `const.py` i `strings.json`.

Uruchom ponownie Home Assistant, aby wykrył nowy komponent. Przy aktualizacji skopiuj nową wersję plików i ponownie uruchom Home Assistant; przed aktualizacją wykonaj kopię konfiguracji.

## 3. Dodanie integracji w interfejsie

1. W Home Assistant otwórz **Ustawienia → Urządzenia i usługi → Dodaj integrację**.
2. Wyszukaj **Inwestor 5.0**.
3. Podaj **adres URL backendu**, np. `http://ADRES_SERWERA:8000`, oraz **token API** Inwestora.
4. Opcjonalnie ustaw interwał odświeżania: **15–3600 sekund**.
5. Zatwierdź konfigurację.

Integracja wysyła żądanie z nagłówkiem `Authorization: Bearer <token>` i wymaga odpowiedzi HTTP 200 z polem `status: ok`. Błędy 401/403 oznaczają problem z autoryzacją; inne błędy połączenia lub odpowiedzi mogą uniemożliwić dodanie integracji.

**Uwaga:** formularz pozwala ponownie skonfigurować adres backendu, zachowując dotychczasowy token. Nie wklejaj tokenu do publicznych zgłoszeń ani logów.

## 4. Karty Lovelace

W repozytorium są gotowe szablony YAML w katalogu:

```text
integrations/home_assistant/lovelace/
```

Dodaj nową kartę w wybranym dashboardzie Home Assistant, wybierz **Ręczna (Manual)** i wklej pełną zawartość odpowiedniego pliku YAML.

| Plik | Funkcja | Wymagania |
| --- | --- | --- |
| `inwestor_buy_signals_card.yaml` | Aktywne poziomy KUP1, KUP2 i KUP3 | `sensor.inwestor_buy_signals` |
| `inwestor_dividend_calendar_card.yaml` | Kalendarz dywidend | `custom:button-card`, `sensor.inwestor_5_0_inwestor_dywidendy` |
| `inwestor_report_notifications_card.yaml` | Terminy raportów i dostępne wyniki | `sensor.inwestor_5_0_inwestor_raporty` |
| `inwestor_system_dashboard_card.yaml` | Status backendu, aktualizacje i GPW | `sensor.inwestor_5_0_inwestor_stan_systemu` |

Identyfikatory encji powyżej pochodzą z dostarczonych szablonów. **Sprawdź rzeczywiste identyfikatory encji w Home Assistant** (Narzędzia deweloperskie → Stany). Jeśli różnią się od tych w YAML, dostosuj je w swojej kopii karty.

Szablony kart sygnałów, raportów i systemu używają standardowych kart Markdown/układu Home Assistant. Karta dywidend korzysta z `custom:button-card` i wymaga jej wcześniejszego zainstalowania oraz udostępnienia w zasobach Lovelace zgodnie z instrukcją tego komponentu.

## 5. Powiadomienia i dane użytkowników

Integracja udostępnia dane wykorzystywane m.in. przez karty sygnałów kupna i raportów. **Samo skopiowanie kart YAML nie tworzy automatyzacji powiadomień mobilnych.** Powiadomienia należy skonfigurować osobno w Home Assistant, zgodnie z własnymi encjami i urządzeniami mobilnymi. Przed włączeniem powiadomień sprawdź zachowanie przy ponownym odświeżeniu, aby uniknąć duplikatów.

Widoczne dane mogą zależeć od konta przypisanego do tokenu i udzielonych mu uprawnień. Nie udostępniaj tokenów innym użytkownikom.

## 6. Sprawdzenie i diagnostyka

1. Sprawdź, czy backend Inwestora jest osiągalny **z Home Assistant**, a nie tylko z komputera użytkownika.
2. Sprawdź, czy integracja pojawia się w **Ustawienia → Urządzenia i usługi**.
3. W **Narzędzia deweloperskie → Stany** sprawdź encje wskazane w tabeli.
4. Jeśli encje są `unavailable` lub `unknown`, sprawdź logi Home Assistant, stan backendu i uprawnienia tokenu.
5. Jeśli karta dywidend zgłasza brak typu `custom:button-card`, zainstaluj ten komponent frontendowy.
6. Jeśli karta jest pusta, porównaj identyfikatory encji w YAML z faktycznymi encjami integracji i sprawdź, czy backend zwraca dane dla danego konta.

## 7. Bezpieczeństwo

- Korzystaj z tokenu przeznaczonego dla integracji; w razie ujawnienia unieważnij go i utwórz nowy.
- Nie publikuj plików `.storage`, haseł, tokenów, kopii konfiguracji ani danych użytkowników.
- Jeśli Home Assistant łączy się z Inwestorem przez sieć niezaufaną, zadbaj o odpowiednio zabezpieczony transport i kontrolę dostępu.
- Integracja i karty prezentują informacje analityczne, nie wykonują zleceń maklerskich.
