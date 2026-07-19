#!/usr/bin/env python3
"""
Inwestor 4.0 RC1
RC1.9 — Krok 4

Porządkuje skrypty aktualizacyjne i kopie bezpieczeństwa.
"""

from pathlib import Path
import py_compile
import shutil
import sys


PROJECT_ROOT = Path(__file__).resolve().parents[2]
TOOLS_DIR = PROJECT_ROOT / "tools"
UPDATES_DIR = TOOLS_DIR / "updates"
BACKUPS_DIR = TOOLS_DIR / "backups"
GITIGNORE = PROJECT_ROOT / ".gitignore"


def ok(message: str) -> None:
    print(f"[OK] {message}")


def fail(message: str) -> None:
    print(f"[BŁĄD] {message}")
    sys.exit(1)


print("=" * 56)
print("Inwestor 4.0 RC1 — RC1.9 krok 4")
print("Porządkowanie systemu aktualizacji")
print("=" * 56)

UPDATES_DIR.mkdir(parents=True, exist_ok=True)
BACKUPS_DIR.mkdir(parents=True, exist_ok=True)
ok("utworzono katalogi tools/updates i tools/backups")

old_script = TOOLS_DIR / "rc19_step3.py"
new_script = UPDATES_DIR / "rc19_step3.py"

if old_script.exists():
    if new_script.exists():
        fail(
            "Istnieją jednocześnie tools/rc19_step3.py oraz "
            "tools/updates/rc19_step3.py."
        )

    shutil.move(str(old_script), str(new_script))
    ok("przeniesiono rc19_step3.py do tools/updates")
elif new_script.exists():
    ok("rc19_step3.py jest już w tools/updates")
else:
    print("[INFO] Nie znaleziono rc19_step3.py")

if new_script.exists():
    text = new_script.read_text(encoding="utf-8")

    old_root = (
        "PROJECT_ROOT = Path(__file__).resolve().parent.parent"
    )
    new_root = (
        "PROJECT_ROOT = Path(__file__).resolve().parents[2]"
    )

    if old_root in text:
        text = text.replace(old_root, new_root, 1)
        new_script.write_text(text, encoding="utf-8")
        ok("poprawiono ścieżkę PROJECT_ROOT w rc19_step3.py")
    elif new_root in text:
        ok("ścieżka PROJECT_ROOT jest już poprawna")
    else:
        fail("Nie rozpoznano definicji PROJECT_ROOT w rc19_step3.py")

backup_files = [
    PROJECT_ROOT
    / "app/core/services/portfolio_service.py.bak_rc19",
    PROJECT_ROOT
    / "app/intelligence/portfolio_intelligence.py.bak_rc19_step3",
]

for source in backup_files:
    if not source.exists():
        print(f"[INFO] Brak kopii do przeniesienia: {source.name}")
        continue

    destination = BACKUPS_DIR / source.name

    if destination.exists():
        destination.unlink()

    shutil.move(str(source), str(destination))
    ok(f"przeniesiono kopię: {source.name}")

ignore_entries = [
    "",
    "# Kopie bezpieczeństwa skryptów aktualizacyjnych",
    "tools/backups/",
    "*.bak",
    "*.bak_*",
]

existing = (
    GITIGNORE.read_text(encoding="utf-8")
    if GITIGNORE.exists()
    else ""
)

missing = [
    entry
    for entry in ignore_entries
    if entry and entry not in existing.splitlines()
]

if missing:
    with GITIGNORE.open("a", encoding="utf-8") as handle:
        if existing and not existing.endswith("\n"):
            handle.write("\n")

        handle.write("\n")
        handle.write(
            "# Kopie bezpieczeństwa skryptów aktualizacyjnych\n"
        )
        handle.write("tools/backups/\n")
        handle.write("*.bak\n")
        handle.write("*.bak_*\n")

    ok("uzupełniono .gitignore")
else:
    ok(".gitignore zawiera już wymagane reguły")

for script in UPDATES_DIR.glob("*.py"):
    try:
        py_compile.compile(str(script), doraise=True)
        ok(f"sprawdzono składnię: {script.name}")
    except Exception as error:
        fail(f"Błąd składni w {script.name}:\n{error}")

print()
print("=" * 56)
print("RC1.9 krok 4 zakończony poprawnie.")
print("=" * 56)
