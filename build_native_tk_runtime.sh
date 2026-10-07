#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"
source .venv/bin/activate

echo "===== NATIVE TCL/TK RUNTIME ====="

if [[ ! -d dist/Inwestor_5.AppDir ]]; then
    echo "BŁĄD: brak dist/Inwestor_5.AppDir"
    exit 1
fi

exec python -m \
    deployment.native_tk_runtime_cli \
    "$@"
