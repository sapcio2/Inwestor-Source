#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"
source .venv/bin/activate

echo "===== BUILD EMBEDDED PYTHON RUNTIME ====="

if [[ ! -d dist/Inwestor_5.AppDir ]]; then
    echo "Brak AppDir."
    echo "Uruchamiam ./build_appdir.sh"
    ./build_appdir.sh
fi

exec python -m deployment.embedded_python_cli "$@"
