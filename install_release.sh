#!/usr/bin/env bash
set -euo pipefail

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MODE="user"
ACTION="install"

usage() {
    cat <<'EOF'
Użycie:
  ./install_release.sh
  ./install_release.sh --upgrade
  ./install_release.sh --repair
  ./install_release.sh --validate
  sudo ./install_release.sh --system
  sudo ./install_release.sh --system --upgrade

Opcje:
  --user       instalacja dla użytkownika
  --system     instalacja systemowa
  --install    pierwsza instalacja
  --upgrade    aktualizacja istniejącej instalacji
  --repair     ponowne zainstalowanie kodu
  --validate   tylko kontrola instalacji
EOF
}

while [[ $# -gt 0 ]]; do
    case "$1" in
        --user)
            MODE="user"
            ;;
        --system)
            MODE="system"
            ;;
        --install)
            ACTION="install"
            ;;
        --upgrade)
            ACTION="upgrade"
            ;;
        --repair)
            ACTION="repair"
            ;;
        --validate)
            ACTION="validate"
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
    shift
done

cd "$APP_DIR"

echo "===== INSTALACJA INWESTORA 4.0 ====="
echo "Tryb:  $MODE"
echo "Akcja: $ACTION"
echo

python3 -m deployment.installer_cli \
    --mode "$MODE" \
    --action "$ACTION" \
    --source "$APP_DIR"
