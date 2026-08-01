#!/usr/bin/env bash
set -euo pipefail

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MODE="user"
ACTION="install"
DESKTOP_INTEGRATION="yes"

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
  --user        instalacja dla użytkownika
  --system      instalacja systemowa
  --install     pierwsza instalacja
  --upgrade     aktualizacja istniejącej instalacji
  --repair      naprawa instalacji
  --validate    kontrola instalacji
  --no-desktop  bez launchera, ikony i wpisu menu
EOF
}

while [[ $# -gt 0 ]]; do
    case "$1" in
        --user) MODE="user" ;;
        --system) MODE="system" ;;
        --install) ACTION="install" ;;
        --upgrade) ACTION="upgrade" ;;
        --repair) ACTION="repair" ;;
        --validate) ACTION="validate" ;;
        --no-desktop) DESKTOP_INTEGRATION="no" ;;
        -h|--help) usage; exit 0 ;;
        *)
            echo "BŁĄD: nieznany argument: $1"
            usage
            exit 1
            ;;
    esac
    shift
done

cd "$APP_DIR"

args=(
    --mode "$MODE"
    --action "$ACTION"
    --source "$APP_DIR"
)

if [[ "$DESKTOP_INTEGRATION" == "yes" && "$ACTION" != "validate" ]]; then
    args+=(--desktop-integration)
fi

echo "===== INSTALACJA INWESTORA 4.0 ====="
echo "Tryb:    $MODE"
echo "Akcja:   $ACTION"
echo "Desktop: $DESKTOP_INTEGRATION"
echo

python3 -m deployment.installer_cli "${args[@]}"
