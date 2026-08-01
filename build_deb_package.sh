#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
echo "===== BUILD PRODUCTION DEBIAN PACKAGE ====="
if [[ ! -d dist/Inwestor_4_Release ]]; then
    echo "Brak aktualnego wydania. Uruchamiam build_release.sh"
    ./build_release.sh
fi
if [[ ! -f dist/offline_wheels/wheelhouse_manifest.json ]]; then
    echo "Brak zależności offline. Uruchamiam build_offline_dependencies.sh"
    ./build_offline_dependencies.sh
fi
exec python3 -m deployment.debian_package_cli --wheelhouse dist/offline_wheels "$@"
