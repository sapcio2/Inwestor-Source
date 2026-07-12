#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

sudo apt update
sudo apt install -y \
  python3 python3-venv python3-tk sqlite3 \
  xdg-utils desktop-file-utils

[ -d .venv ] || python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt

chmod +x \
  start.sh install.sh install_desktop.sh \
  smoke_test.py migrate_from_2.0.sh run_tests.py

mkdir -p \
  "${HOME}/.local/share/inwestor" \
  "${HOME}/.config/inwestor" \
  "${HOME}/.local/state/inwestor/logs"

.venv/bin/python smoke_test.py
.venv/bin/python run_tests.py

echo
echo "Instalacja Inwestora 2.5 zakończona."
echo "Dane użytkownika: ~/.local/share/inwestor"
echo "Konfiguracja: ~/.config/inwestor"
echo "Logi: ~/.local/state/inwestor/logs"
echo
echo "Przy pierwszym uruchomieniu pojawi się kreator migracji."
echo "Migracja terminalowa: ./migrate_from_2.0.sh"
echo "Uruchomienie: ./start.sh"
echo "Skrót w menu: ./install_desktop.sh"
