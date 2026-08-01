#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

echo "===== BUILD DEBIAN PACKAGE STRUCTURE ====="

if [[ ! -d dist/Inwestor_4_Release ]]; then
    echo "Brak dist/Inwestor_4_Release."
    echo "Uruchom najpierw: ./build_release.sh"
    exit 1
fi

exec python3 -m deployment.debian_package_cli "$@"
