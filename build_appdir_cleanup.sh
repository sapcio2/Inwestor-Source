#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"
source .venv/bin/activate

echo "===== APPDIR CLEANUP ====="

if [[ ! -d dist/Inwestor_4.AppDir ]]; then
    echo "BŁĄD: brak dist/Inwestor_4.AppDir"
    exit 1
fi

exec python -m deployment.appdir_cleanup_cli "$@"
