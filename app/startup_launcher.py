from __future__ import annotations

import atexit
import json
from pathlib import Path
import subprocess
import sys
import time
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

from app.config import ensure_user_directories
from app.ui.first_admin_bootstrap import ensure_first_admin
from app.plugins.registry import register_builtin_plugins
from app.ui.main_window import run_app


BACKEND_HOST = "127.0.0.1"
BACKEND_PORT = 8000
BACKEND_HEALTH_URL = f"http://{BACKEND_HOST}:{BACKEND_PORT}/api/v1/health"
BACKEND_START_TIMEOUT_SECONDS = 12.0


def _read_backend_health(timeout: float = 0.6) -> dict[str, Any] | None:
    try:
        with urlopen(BACKEND_HEALTH_URL, timeout=timeout) as response:
            if getattr(response, "status", 200) != 200:
                return None
            payload = json.loads(response.read().decode("utf-8"))
    except (URLError, HTTPError, TimeoutError, OSError, ValueError, json.JSONDecodeError):
        return None

    if not isinstance(payload, dict):
        return None
    if payload.get("status") != "ok":
        return None
    if payload.get("service") != "inwestor-backend":
        return None
    return payload


def _backend_is_healthy() -> bool:
    return _read_backend_health() is not None


def _backend_log_path() -> Path:
    path = Path.home() / ".local/state/inwestor/logs/backend.log"
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def _start_backend() -> tuple[subprocess.Popen[Any] | None, Any | None]:
    if _backend_is_healthy():
        print(f"Backend webowy już działa: http://{BACKEND_HOST}:{BACKEND_PORT}")
        return None, None

    log_path = _backend_log_path()
    log_handle = log_path.open("a", encoding="utf-8")
    command = [
        sys.executable,
        "-m",
        "deployment.backend_cli",
        "--lan",
        "--port",
        str(BACKEND_PORT),
    ]
    process = subprocess.Popen(
        command,
        stdout=log_handle,
        stderr=subprocess.STDOUT,
        start_new_session=True,
    )

    deadline = time.monotonic() + BACKEND_START_TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        if _backend_is_healthy():
            print(f"Backend webowy LAN działa na porcie {BACKEND_PORT}.")
            return process, log_handle

        return_code = process.poll()
        if return_code is not None:
            log_handle.close()
            raise RuntimeError(
                "Backend webowy nie uruchomił się. "
                f"Kod zakończenia: {return_code}. Log: {log_path}"
            )
        time.sleep(0.15)

    process.terminate()
    try:
        process.wait(timeout=3)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait(timeout=3)
    log_handle.close()
    raise RuntimeError(
        "Backend webowy nie zgłosił gotowości w wymaganym czasie. "
        f"Log: {log_path}"
    )


def _stop_backend(process: subprocess.Popen[Any] | None, log_handle: Any | None) -> None:
    if process is not None and process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=3)

    if log_handle is not None and not log_handle.closed:
        log_handle.close()


def main() -> int:
    ensure_user_directories()

    if not ensure_first_admin():
        print("Pierwsza konfiguracja administratora została anulowana.")
        return 0

    backend_process: subprocess.Popen[Any] | None = None
    backend_log = None
    try:
        backend_process, backend_log = _start_backend()
    except Exception as exc:
        print(f"BŁĄD STARTU BACKENDU: {exc}", file=sys.stderr)
        return 1

    atexit.register(_stop_backend, backend_process, backend_log)

    try:
        register_builtin_plugins()
        run_app()
    finally:
        _stop_backend(backend_process, backend_log)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
