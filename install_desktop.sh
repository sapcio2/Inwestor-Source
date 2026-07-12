#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"
INSTALL_DIR="$(pwd)"
DESKTOP_DIR="${HOME}/.local/share/applications"
mkdir -p "${DESKTOP_DIR}"

sed "s|{INSTALL_DIR}|${INSTALL_DIR}|g" \
  desktop/inwestor.desktop.in \
  > "${DESKTOP_DIR}/inwestor-2.desktop"

chmod +x "${DESKTOP_DIR}/inwestor-2.desktop"
chmod +x start.sh

if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database "${DESKTOP_DIR}" || true
fi

echo "Dodano Inwestor 2.0 do menu aplikacji."
