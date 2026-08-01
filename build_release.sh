#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
echo "===== BUILD RELEASE — INWESTOR 4.0 ====="
exec python3 -m deployment.build_release_cli "$@"
