from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import Enum
from pathlib import Path
import importlib.util
import os
import platform
import shutil
import subprocess
import sys
from typing import Any


class InstallMode(str, Enum):
    USER = "user"
    SYSTEM = "system"


@dataclass(frozen=True, slots=True)
class InstallPaths:
    application_dir: Path
    launcher_path: Path
    desktop_path: Path
    icon_path: Path
    user_data_dir: Path
    user_config_dir: Path
    user_state_dir: Path


@dataclass(frozen=True, slots=True)
class EnvironmentCheck:
    name: str
    ok: bool
    required: bool
    details: str


@dataclass(frozen=True, slots=True)
class InstallerReport:
    mode: str
    distribution: str
    python_version: str
    paths: InstallPaths
    checks: tuple[EnvironmentCheck, ...]
    ready: bool

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["paths"] = {
            key: str(value)
            for key, value in asdict(self.paths).items()
        }
        return data


def detect_distribution() -> str:
    os_release = Path("/etc/os-release")

    if not os_release.exists():
        return platform.system()

    values: dict[str, str] = {}

    for line in os_release.read_text(
        encoding="utf-8",
        errors="replace",
    ).splitlines():
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key] = value.strip().strip('"')

    return (
        values.get("PRETTY_NAME")
        or values.get("NAME")
        or values.get("ID")
        or platform.system()
    )


def install_paths(
    mode: InstallMode | str,
    *,
    home: Path | None = None,
) -> InstallPaths:
    normalized = InstallMode(mode)
    user_home = (
        Path(home).expanduser().resolve()
        if home is not None
        else Path.home().resolve()
    )

    if normalized is InstallMode.SYSTEM:
        return InstallPaths(
            application_dir=Path("/opt/inwestor"),
            launcher_path=Path(
                "/usr/local/bin/inwestor"
            ),
            desktop_path=Path(
                "/usr/share/applications/"
                "inwestor.desktop"
            ),
            icon_path=Path(
                "/usr/share/icons/hicolor/"
                "scalable/apps/inwestor.svg"
            ),
            user_data_dir=(
                user_home
                / ".local/share/inwestor"
            ),
            user_config_dir=(
                user_home
                / ".config/inwestor"
            ),
            user_state_dir=(
                user_home
                / ".local/state/inwestor"
            ),
        )

    return InstallPaths(
        application_dir=(
            user_home / ".local/opt/inwestor"
        ),
        launcher_path=(
            user_home / ".local/bin/inwestor"
        ),
        desktop_path=(
            user_home
            / ".local/share/applications/"
            "inwestor.desktop"
        ),
        icon_path=(
            user_home
            / ".local/share/icons/hicolor/"
            "scalable/apps/inwestor.svg"
        ),
        user_data_dir=(
            user_home / ".local/share/inwestor"
        ),
        user_config_dir=(
            user_home / ".config/inwestor"
        ),
        user_state_dir=(
            user_home / ".local/state/inwestor"
        ),
    )


def _command_check(
    name: str,
    *,
    required: bool,
) -> EnvironmentCheck:
    path = shutil.which(name)
    return EnvironmentCheck(
        name=name,
        ok=path is not None,
        required=required,
        details=(
            path
            if path is not None
            else "Nie znaleziono polecenia."
        ),
    )


def _module_check(
    name: str,
    *,
    required: bool,
) -> EnvironmentCheck:
    found = importlib.util.find_spec(name)
    return EnvironmentCheck(
        name=name,
        ok=found is not None,
        required=required,
        details=(
            "Moduł dostępny."
            if found is not None
            else "Moduł niedostępny."
        ),
    )


def environment_checks() -> tuple[
    EnvironmentCheck,
    ...,
]:
    checks = [
        EnvironmentCheck(
            name="python_version",
            ok=sys.version_info >= (3, 11),
            required=True,
            details=platform.python_version(),
        ),
        _module_check(
            "venv",
            required=True,
        ),
        _module_check(
            "tkinter",
            required=True,
        ),
        _module_check(
            "sqlite3",
            required=True,
        ),
        _module_check(
            "ensurepip",
            required=True,
        ),
        _command_check(
            "xdg-open",
            required=False,
        ),
        _command_check(
            "update-desktop-database",
            required=False,
        ),
        _command_check(
            "desktop-file-validate",
            required=False,
        ),
        _command_check(
            "gtk-update-icon-cache",
            required=False,
        ),
    ]
    return tuple(checks)


def installer_report(
    mode: InstallMode | str,
    *,
    home: Path | None = None,
) -> InstallerReport:
    paths = install_paths(
        mode,
        home=home,
    )
    checks = environment_checks()
    ready = all(
        check.ok
        for check in checks
        if check.required
    )

    return InstallerReport(
        mode=InstallMode(mode).value,
        distribution=detect_distribution(),
        python_version=platform.python_version(),
        paths=paths,
        checks=checks,
        ready=ready,
    )


def require_system_privileges(
    mode: InstallMode | str,
) -> None:
    normalized = InstallMode(mode)

    if (
        normalized is InstallMode.SYSTEM
        and hasattr(os, "geteuid")
        and os.geteuid() != 0
    ):
        raise PermissionError(
            "Instalacja systemowa wymaga sudo."
        )


def render_desktop_entry(
    template: str,
    *,
    name: str,
    exec_path: Path,
    icon_path: Path,
) -> str:
    rendered = (
        template.replace(
            "@NAME@",
            name,
        )
        .replace(
            "@EXEC@",
            str(Path(exec_path)),
        )
        .replace(
            "@ICON@",
            str(Path(icon_path)),
        )
    )

    if "@" in rendered:
        raise ValueError(
            "Szablon desktop zawiera "
            "niepodstawione znaczniki."
        )

    return rendered


def validate_desktop_entry(
    path: Path,
) -> tuple[bool, str]:
    validator = shutil.which(
        "desktop-file-validate"
    )

    if validator is None:
        return (
            True,
            "Brak desktop-file-validate; "
            "pominięto walidację.",
        )

    process = subprocess.run(
        [validator, str(path)],
        capture_output=True,
        text=True,
    )

    output = (
        process.stdout.strip()
        or process.stderr.strip()
        or "OK"
    )
    return process.returncode == 0, output
