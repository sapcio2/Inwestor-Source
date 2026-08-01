#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"
source .venv/bin/activate

echo "===== BUILD APPDIR ====="

if [[ ! -d dist/Inwestor_4_Release ]]; then
    echo "Brak aktualnego wydania."
    echo "Uruchamiam ./build_release.sh"
    ./build_release.sh
fi

python -m deployment.appdir_cli "$@"

echo
echo "===== NORMALIZACJA LAUNCHERA APPDIR ====="
python - <<'PY_LAUNCHER'
from pathlib import Path

launcher = Path(
    "dist/Inwestor_4.AppDir/usr/bin/inwestor"
)

if not launcher.is_file():
    raise SystemExit(
        f"BŁĄD: brak launchera: {launcher}"
    )

text = launcher.read_text(encoding="utf-8")

replacements = {
    "${{XDG_CACHE_HOME:-$HOME/.cache}}": (
        "${XDG_CACHE_HOME:-$HOME/.cache}"
    ),
    "${{XDG_CONFIG_HOME:-$HOME/.config}}": (
        "${XDG_CONFIG_HOME:-$HOME/.config}"
    ),
    "${{XDG_DATA_HOME:-$HOME/.local/share}}": (
        "${XDG_DATA_HOME:-$HOME/.local/share}"
    ),
    "${{XDG_STATE_HOME:-$HOME/.local/state}}": (
        "${XDG_STATE_HOME:-$HOME/.local/state}"
    ),
}

changed = False

for bad, good in replacements.items():
    if bad in text:
        text = text.replace(bad, good)
        changed = True

if "${{" in text:
    raise SystemExit(
        "BŁĄD: launcher nadal zawiera '${{'."
    )

launcher.write_text(
    text,
    encoding="utf-8",
)
launcher.chmod(0o755)

print(
    "Launcher poprawiony."
    if changed
    else "Launcher nie wymagał poprawki."
)
PY_LAUNCHER

bash -n dist/Inwestor_4.AppDir/usr/bin/inwestor

echo
echo "===== EMBEDDED PYTHON ====="
./build_embedded_python.sh

echo
echo "===== NATIVE TCL/TK RUNTIME ====="
./build_native_tk_runtime.sh

echo
echo "===== APPDIR CLEANUP ====="
./build_appdir_cleanup.sh
