#!/usr/bin/env bash
set -euo pipefail

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$APP_DIR/.venv"

if [[ ! -x "$VENV_DIR/bin/python" ]]; then
    echo "Brak środowiska uruchomieniowego."
    echo "Uruchom najpierw: ./install_release.sh"
    exit 1
fi

mkdir -p     "${HOME}/.local/share/inwestor"     "${HOME}/.config/inwestor"     "${HOME}/.local/state/inwestor/logs"

cd "$APP_DIR"
exec "$VENV_DIR/bin/python" -m app.startup_launcher
