#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"
source .venv/bin/activate

echo "===== APPIMAGE BUILDER FOUNDATION ====="

if [[ ! -d dist/Inwestor_4.AppDir ]]; then
    echo "Brak AppDir."
    echo "Uruchamiam ./build_appdir.sh"
    ./build_appdir.sh
fi

python -m deployment.appimage_cli "$@"
