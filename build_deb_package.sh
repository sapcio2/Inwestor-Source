#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"
source .venv/bin/activate

echo "===== BUILD DEBIAN APPDIR PACKAGE ====="

APPDIR="dist/Inwestor_5.AppDir"

if [[ ! -d "$APPDIR" ]]; then
    echo "Brak AppDir: $APPDIR"
    echo "Uruchamiam ./build_appdir.sh"
    ./build_appdir.sh
fi

echo
echo "===== APPDIR RUNTIME SELF-TEST ====="
./build_appdir_selftest.sh \
    --strict-warnings

echo
echo "===== FINAL APPDIR CLEANUP ====="
./build_appdir_cleanup.sh

exec python -m \
    deployment.debian_package_cli \
    --appdir "$APPDIR" \
    "$@"
