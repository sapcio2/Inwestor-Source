#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
echo "===== BUILD OFFLINE DEPENDENCIES ====="
exec python3 -m deployment.offline_bundle_cli "$@"
