#!/usr/bin/env bash
set -euo pipefail

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$APP_DIR/.venv"

echo "===== INSTALACJA WYDANIA INWESTOR 4.0 ====="

if ! command -v python3 >/dev/null 2>&1; then
    echo "BŁĄD: brak python3."
    exit 1
fi

if ! python3 -c 'import tkinter' >/dev/null 2>&1; then
    echo "BŁĄD: brak Tkintera dla Python 3."
    echo "Na Debianie/Ubuntu zainstaluj: sudo apt install python3-tk"
    exit 1
fi

if ! command -v sqlite3 >/dev/null 2>&1; then
    echo "UWAGA: brak polecenia sqlite3."
    echo "Aplikacja używa modułu sqlite3 Pythona, ale narzędzie CLI jest zalecane."
fi

if [[ ! -d "$VENV_DIR" ]]; then
    python3 -m venv "$VENV_DIR"
fi

"$VENV_DIR/bin/python" -m pip install --upgrade pip
"$VENV_DIR/bin/python" -m pip install -r "$APP_DIR/requirements.txt"

mkdir -p     "${HOME}/.local/share/inwestor"     "${HOME}/.config/inwestor"     "${HOME}/.local/state/inwestor/logs"     "${HOME}/.local/share/applications"

chmod +x     "$APP_DIR/start_release.sh"     "$APP_DIR/install_release.sh"

DESKTOP_TEMPLATE="$APP_DIR/desktop/inwestor.desktop.in"
DESKTOP_TARGET="${HOME}/.local/share/applications/inwestor.desktop"

if [[ -f "$DESKTOP_TEMPLATE" ]]; then
    sed         -e "s|@APP_DIR@|$APP_DIR|g"         -e "s|@EXEC@|$APP_DIR/start_release.sh|g"         -e "s|@ICON@|$APP_DIR/desktop/inwestor.svg|g"         "$DESKTOP_TEMPLATE"         > "$DESKTOP_TARGET"
    chmod 644 "$DESKTOP_TARGET"

    if command -v update-desktop-database >/dev/null 2>&1; then
        update-desktop-database "${HOME}/.local/share/applications" || true
    fi
fi

"$VENV_DIR/bin/python" - <<'PY'
from app.config import ensure_user_directories
ensure_user_directories()
print("Katalogi użytkownika zostały przygotowane.")
PY

echo
echo "Instalacja wydania zakończona."
echo "Uruchomienie: $APP_DIR/start_release.sh"
echo "Dane użytkownika nie są przechowywane w katalogu programu."
