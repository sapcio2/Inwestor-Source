#!/usr/bin/env bash
set -euo pipefail

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MODE="user"

usage() {
    cat <<'EOF'
Użycie:
  ./install_release.sh
  ./install_release.sh --user
  sudo ./install_release.sh --system

Tryby:
  --user    instalacja dla bieżącego użytkownika
  --system  instalacja systemowa w /opt/inwestor
EOF
}

case "${1:-}" in
    "")
        MODE="user"
        ;;
    --user)
        MODE="user"
        ;;
    --system)
        MODE="system"
        ;;
    -h|--help)
        usage
        exit 0
        ;;
    *)
        echo "BŁĄD: nieznany argument: $1"
        usage
        exit 1
        ;;
esac

cd "$APP_DIR"

echo "===== INSTALACJA INWESTORA 4.0 ====="
echo "Tryb: $MODE"
echo

python3 -m deployment.installer_cli \
    --mode "$MODE"

echo
echo "Diagnostyka zakończona."
echo "Właściwe kopiowanie plików zostanie dodane"
echo "w kolejnym podetapie instalatora."
