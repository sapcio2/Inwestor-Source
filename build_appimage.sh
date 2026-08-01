#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"
source .venv/bin/activate

echo "===== BUILD APPIMAGE ====="

if [[ ! -d dist/Inwestor_4.AppDir ]]; then
    echo "Brak AppDir."
    echo "Uruchamiam ./build_appdir.sh"
    ./build_appdir.sh
fi

echo
echo "===== FINAL APPDIR CLEANUP ====="
./build_appdir_cleanup.sh

exec python -m deployment.appimage_cli \
    --download-tool \
    "$@"
