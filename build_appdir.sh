#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"
source .venv/bin/activate

echo "===== BUILD APPDIR ====="

if [[ ! -d dist/Inwestor_4_Release ]]; then
    echo "Brak aktualnego wydania."
    echo "Uruchamiam ./build_release.sh"
    ./build_release.sh
fi

python -m deployment.appdir_cli "$@"

echo
echo "===== EMBEDDED PYTHON ====="
./build_embedded_python.sh

echo
echo "===== APPDIR CLEANUP ====="
./build_appdir_cleanup.sh
