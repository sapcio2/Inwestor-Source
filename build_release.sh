#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

echo "===== BUILD RELEASE — INWESTOR 4.0 ====="

if [[ -n "$(git status --porcelain)" ]]; then
    echo "BŁĄD: repozytorium nie jest czyste."
    git status --short
    exit 1
fi

python - <<'PY'
from pathlib import Path
import ast
import json
import shutil
import tarfile

ROOT = Path.cwd()
DIST = ROOT / "dist"
STAGE = DIST / "Inwestor_4_Release"
MANIFEST_PATH = ROOT / "deployment" / "release_manifest.json"

manifest = json.loads(
    MANIFEST_PATH.read_text(encoding="utf-8")
)

config_tree = ast.parse(
    (ROOT / "app" / "config.py").read_text(
        encoding="utf-8"
    )
)

version = "unknown"
for node in config_tree.body:
    if isinstance(node, ast.Assign):
        for target in node.targets:
            if (
                isinstance(target, ast.Name)
                and target.id == "VERSION"
                and isinstance(node.value, ast.Constant)
            ):
                version = str(node.value.value)

safe_version = (
    version.replace(" ", "_")
    .replace("/", "-")
)

if STAGE.exists():
    shutil.rmtree(STAGE)

DIST.mkdir(exist_ok=True)
STAGE.mkdir(parents=True)

include = manifest["include"]

for item in include:
    source = ROOT / item
    destination = STAGE / item

    if not source.exists():
        raise SystemExit(
            f"Brak wymaganego elementu wydania: {item}"
        )

    if source.is_dir():
        shutil.copytree(
            source,
            destination,
            ignore=shutil.ignore_patterns(
                "__pycache__",
                "*.pyc",
                "*.pyo",
                "*.bak",
                "*.bak_*",
                "*.tmp",
            ),
        )
    else:
        destination.parent.mkdir(
            parents=True,
            exist_ok=True,
        )
        shutil.copy2(source, destination)

release_info = {
    "format": "inwestor-release",
    "format_version": 1,
    "version": version,
    "source_commit": (
        __import__("subprocess")
        .check_output(
            ["git", "rev-parse", "HEAD"],
            text=True,
        )
        .strip()
    ),
}

(STAGE / "release_info.json").write_text(
    json.dumps(
        release_info,
        ensure_ascii=False,
        indent=2,
    ),
    encoding="utf-8",
)

for script in (
    STAGE / "start_release.sh",
    STAGE / "install_release.sh",
    STAGE / "migrate_from_2.0.sh",
):
    script.chmod(0o755)

archive = DIST / (
    f"Inwestor_4_{safe_version}_linux.tar.gz"
)

with tarfile.open(archive, "w:gz") as tar:
    tar.add(
        STAGE,
        arcname=STAGE.name,
    )

print(f"Wersja: {version}")
print(f"Commit: {release_info['source_commit']}")
print(f"Paczka: {archive}")
print(f"Rozmiar: {archive.stat().st_size} B")
PY

echo
echo "===== WALIDACJA PACZKI ====="

python deployment/validate_release.py     dist/Inwestor_4_Release

echo
echo "Gotowe. Paczka znajduje się w katalogu dist/."
