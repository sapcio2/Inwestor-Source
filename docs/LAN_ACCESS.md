# Dostęp do Inwestora 5.0 w sieci lokalnej

## Uruchomienie lokalne

Standardowy skrypt pozostaje ograniczony do tego samego komputera:

```bash
bash run_backend.sh
```

Adres:

```text
http://127.0.0.1:8000
```

## Uruchomienie w LAN

Aby udostępnić aplikację urządzeniom w tej samej sieci lokalnej:

```bash
bash run_backend_lan.sh
```

Backend nasłuchuje wtedy na wszystkich interfejsach (`0.0.0.0`).
W przeglądarce na innym komputerze lub tablecie należy podać rzeczywisty
adres IP komputera z Inwestorem, na przykład:

```text
http://<IP_KOMPUTERA_Z_INWESTOREM>:8000
```

Dokumentacja API:

```text
http://<IP_KOMPUTERA_Z_INWESTOREM>:8000/docs
```

WebSocket nie wymaga osobnego ustawiania adresu. Frontend automatycznie
korzysta z hosta otwartego w przeglądarce.

## Inny port

```bash
bash run_backend_lan.sh --port 8123
```

## Sprawdzenie konfiguracji

```bash
bash run_backend_lan.sh --check
```

## Zapora systemowa

Jeżeli zapora jest aktywna, port należy dopuścić wyłącznie dla sieci
lokalnej. Przykład dla `ufw` i podsieci `192.168.0.0/24`:

```bash
sudo ufw allow from 192.168.0.0/24 to any port 8000 proto tcp
```

## Bezpieczeństwo

Tryb LAN jest przeznaczony do zaufanej sieci lokalnej. Nie należy
przekierowywać portu 8000 w routerze ani wystawiać go bezpośrednio do
Internetu.

Dostęp przez Internet wymaga osobnego etapu produkcyjnego obejmującego
HTTPS, reverse proxy, bezpieczne ciasteczka, ograniczenie hostów i
dodatkowe zabezpieczenia.
