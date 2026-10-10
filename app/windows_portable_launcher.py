"""Local-only web launcher for the planned Windows portable build.

The backend runs in a thread in the same process (no child process to own).
The existing Debian startup launcher is intentionally unchanged.
"""
from __future__ import annotations

import json
import logging
import socket
import sys
import threading
import time
import webbrowser
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

HOST = "127.0.0.1"
PORT = 8000
START_TIMEOUT = 30.0
STOP_TIMEOUT = 10.0


def port_available(host: str = HOST, port: int = PORT) -> bool:
    """Preflight only; the server's successful bind is authoritative."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        try:
            sock.bind((host, port))
        except OSError:
            return False
    return True


def backend_ready(url: str, timeout: float = 0.5) -> bool:
    try:
        with urlopen(url, timeout=timeout) as response:
            if response.status != 200:
                return False
            payload = json.load(response)
            return isinstance(payload, dict) and payload.get("status") == "ok" and payload.get("service") == "inwestor-backend"
    except (HTTPError, URLError, TimeoutError, OSError, ValueError, UnicodeError):
        return False


def wait_until_ready(server, thread, health_url: str, *, timeout: float = START_TIMEOUT) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if not thread.is_alive():
            raise RuntimeError("Backend zakończył pracę podczas uruchamiania (sprawdź logi)")
        if server.started and backend_ready(health_url):
            return
        time.sleep(0.15)
    raise RuntimeError("Przekroczono czas oczekiwania na backend")


def stop_server(server, thread, *, timeout: float = STOP_TIMEOUT) -> bool:
    server.should_exit = True
    if thread.ident is not None:
        thread.join(timeout=timeout)
    stopped = not thread.is_alive()
    if not stopped:
        logging.error("Backend nie zakończył się w ciągu %.1f sekund", timeout)
    return stopped


def run() -> int:
    from app.config import LOG_DIR, ensure_user_directories

    ensure_user_directories()
    # Configure persistent Yahoo/yfinance cache before importing backend modules.
    from app.config import _windows_portable_root
    portable_root = _windows_portable_root()
    if portable_root is not None:
        import yfinance as yf
        cache_dir = portable_root / "cache" / "yfinance"
        cache_dir.mkdir(parents=True, exist_ok=True)
        # Do not silently fall back to per-user AppData if cache setup fails.
        from yfinance import cache as yf_cache
        cache_setter = getattr(yf_cache, "set_cache_location", None)
        if not callable(cache_setter):
            raise RuntimeError("yfinance does not support portable cache location")
        cache_setter(str(cache_dir))
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        filename=str(LOG_DIR / "windows_portable.log"),
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )
    if not port_available():
        message = f"Port {PORT} jest zajęty. Zamknij inny serwer i spróbuj ponownie."
        logging.error(message)
        print(message, file=sys.stderr)
        return 2

    import uvicorn
    from app.backend.application import app

    # Uvicorn owns the bind. A race after port_available() is handled below.
    server = uvicorn.Server(uvicorn.Config(app, host=HOST, port=PORT, reload=False, log_level="info"))
    # A stuck third-party shutdown must not keep the portable executable alive.
    thread = threading.Thread(target=server.run, name="inwestor-web-backend", daemon=True)
    url = f"http://{HOST}:{PORT}/"
    health = f"http://{HOST}:{PORT}/api/v1/health"
    try:
        thread.start()
        wait_until_ready(server, thread, health)
        if not thread.is_alive():
            raise RuntimeError("Backend zakończył pracę przed otwarciem przeglądarki")
        if not webbrowser.open(url):
            logging.warning("Nie udało się automatycznie otworzyć przeglądarki: %s", url)
        print(f"Inwestor działa: {url}. Aby zakończyć, naciśnij Ctrl+C w tym oknie.")
        while thread.is_alive():
            thread.join(timeout=0.5)
        logging.error("Backend zakończył pracę nieoczekiwanie")
        return 1
    except KeyboardInterrupt:
        return 0
    except Exception:
        logging.exception("Nie udało się uruchomić Inwestora")
        raise
    finally:
        stop_server(server, thread)


def main() -> int:
    try:
        return run()
    except Exception as exc:
        print(f"BŁĄD WINDOWS PORTABLE: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
