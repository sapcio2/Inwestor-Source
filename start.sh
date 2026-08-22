#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

if [ ! -d ".venv" ]; then
  echo "Uruchom najpierw: ./install.sh"
  exit 1
fi

mkdir -p \
  "${HOME}/.local/share/inwestor" \
  "${HOME}/.config/inwestor" \
  "${HOME}/.local/state/inwestor/logs"

exec .venv/bin/python -m app.startup_launcher
