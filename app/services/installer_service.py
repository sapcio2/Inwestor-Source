from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import Enum
from pathlib import Path
import importlib.util
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from typing import Any


class InstallMode(str, Enum):
    USER = "user"
    SYSTEM = "system"


class InstallAction(str, Enum):
    INSTALL = "install"
    UPGRADE = "upgrade"
    REPAIR = "repair"
    VALIDATE = "validate"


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


@dataclass(frozen=True, slots=True)
class InstallationValidation:
    ok: bool
    application_exists: bool
    main_exists: bool
    requirements_exists: bool
    release_info_exists: bool
    venv_python_exists: bool
    details: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class DesktopIntegrationResult:
    launcher_path: Path
    desktop_path: Path
    icon_path: Path
    desktop_valid: bool
    desktop_validation_message: str
    desktop_database_updated: bool
    icon_cache_updated: bool

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        for key in (
            "launcher_path",
            "desktop_path",
            "icon_path",
        ):
            data[key] = str(data[key])
        return data


@dataclass(frozen=True, slots=True)
class InstallationResult:
    action: str
    mode: str
    source_dir: Path
    application_dir: Path
    backup_dir: Path | None
    validation: InstallationValidation
    changed: bool

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        for key in (
            "source_dir",
            "application_dir",
            "backup_dir",
        ):
            value = data[key]
            data[key] = (
                str(value)
                if value is not None
                else None
            )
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
    return (
        EnvironmentCheck(
            name="python_version",
            ok=sys.version_info >= (3, 11),
            required=True,
            details=platform.python_version(),
        ),
        _module_check("venv", required=True),
        _module_check("tkinter", required=True),
        _module_check("sqlite3", required=True),
        _module_check("ensurepip", required=True),
        _command_check("xdg-open", required=False),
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
    )


def installer_report(
    mode: InstallMode | str,
    *,
    home: Path | None = None,
) -> InstallerReport:
    paths = install_paths(mode, home=home)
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
        template.replace("@NAME@", name)
        .replace("@EXEC@", str(Path(exec_path)))
        .replace("@ICON@", str(Path(icon_path)))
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


class InstallerService:
    """Transakcyjny silnik instalacji i aktualizacji."""

    REQUIRED_RELEASE_PATHS = (
        "app",
        "main.py",
        "requirements.txt",
        "release_info.json",
        "start_release.sh",
    )

    def __init__(
        self,
        source_dir: Path,
        *,
        mode: InstallMode | str = InstallMode.USER,
        home: Path | None = None,
        application_dir: Path | None = None,
        python_executable: str | Path | None = None,
    ) -> None:
        self.source_dir = Path(
            source_dir
        ).expanduser().resolve()
        self.mode = InstallMode(mode)
        self.paths = install_paths(
            self.mode,
            home=home,
        )

        if application_dir is not None:
            self.paths = InstallPaths(
                application_dir=Path(
                    application_dir
                ).expanduser().resolve(),
                launcher_path=self.paths.launcher_path,
                desktop_path=self.paths.desktop_path,
                icon_path=self.paths.icon_path,
                user_data_dir=self.paths.user_data_dir,
                user_config_dir=self.paths.user_config_dir,
                user_state_dir=self.paths.user_state_dir,
            )

        self.python_executable = str(
            python_executable or sys.executable
        )

    def install(
        self,
        action: InstallAction | str = InstallAction.INSTALL,
        *,
        install_dependencies: bool = True,
    ) -> InstallationResult:
        normalized_action = InstallAction(action)
        require_system_privileges(self.mode)

        if normalized_action is InstallAction.VALIDATE:
            validation = self.validate_installation()
            return InstallationResult(
                action=normalized_action.value,
                mode=self.mode.value,
                source_dir=self.source_dir,
                application_dir=(
                    self.paths.application_dir
                ),
                backup_dir=None,
                validation=validation,
                changed=False,
            )

        self._validate_source_release()

        destination = self.paths.application_dir
        destination.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        if (
            normalized_action
            is InstallAction.INSTALL
            and destination.exists()
        ):
            raise FileExistsError(
                "Aplikacja jest już zainstalowana. "
                "Użyj akcji upgrade albo repair."
            )

        backup_dir: Path | None = None

        with tempfile.TemporaryDirectory(
            prefix="inwestor_install_",
            dir=str(destination.parent),
        ) as temporary_root:
            temporary_root_path = Path(
                temporary_root
            )
            staged = (
                temporary_root_path
                / "staged"
            )
            shutil.copytree(
                self.source_dir,
                staged,
                ignore=shutil.ignore_patterns(
                    "__pycache__",
                    "*.pyc",
                    "*.pyo",
                    ".venv",
                ),
            )

            self._validate_staged_release(
                staged
            )

            if install_dependencies:
                self._prepare_runtime(staged)

            staged_validation = (
                self.validate_installation(
                    staged
                )
            )

            if not staged_validation.ok:
                raise RuntimeError(
                    "Walidacja przygotowanej "
                    "instalacji nie powiodła się: "
                    + "; ".join(
                        staged_validation.details
                    )
                )

            backup_dir = self._swap_installation(
                staged,
                destination,
            )

        validation = self.validate_installation()

        if not validation.ok:
            self._rollback_after_failed_validation(
                destination,
                backup_dir,
            )
            raise RuntimeError(
                "Końcowa walidacja instalacji "
                "nie powiodła się."
            )

        if backup_dir is not None:
            shutil.rmtree(
                backup_dir,
                ignore_errors=True,
            )

        self._ensure_user_directories()

        return InstallationResult(
            action=normalized_action.value,
            mode=self.mode.value,
            source_dir=self.source_dir,
            application_dir=destination,
            backup_dir=backup_dir,
            validation=validation,
            changed=True,
        )

    def validate_installation(
        self,
        root: Path | None = None,
    ) -> InstallationValidation:
        application = (
            Path(root)
            if root is not None
            else self.paths.application_dir
        )

        checks = {
            "application_exists": (
                application.is_dir()
            ),
            "main_exists": (
                application / "main.py"
            ).is_file(),
            "requirements_exists": (
                application / "requirements.txt"
            ).is_file(),
            "release_info_exists": (
                application / "release_info.json"
            ).is_file(),
            "venv_python_exists": (
                application / ".venv/bin/python"
            ).is_file(),
        }

        details = tuple(
            name
            for name, ok in checks.items()
            if not ok
        )

        return InstallationValidation(
            ok=all(checks.values()),
            details=details,
            **checks,
        )

    def _validate_source_release(self) -> None:
        if not self.source_dir.is_dir():
            raise FileNotFoundError(
                "Katalog wydania nie istnieje: "
                f"{self.source_dir}"
            )

        missing = [
            relative
            for relative
            in self.REQUIRED_RELEASE_PATHS
            if not (
                self.source_dir / relative
            ).exists()
        ]

        if missing:
            raise FileNotFoundError(
                "Niekompletne wydanie. Brak: "
                + ", ".join(missing)
            )

        info_path = (
            self.source_dir
            / "release_info.json"
        )

        try:
            info = json.loads(
                info_path.read_text(
                    encoding="utf-8"
                )
            )
        except Exception as exc:
            raise ValueError(
                "Nieprawidłowy release_info.json."
            ) from exc

        if (
            info.get("format")
            != "inwestor-release"
        ):
            raise ValueError(
                "Nieprawidłowy format wydania."
            )

    def _validate_staged_release(
        self,
        staged: Path,
    ) -> None:
        if (
            staged.resolve()
            == self.paths.application_dir.resolve()
        ):
            raise RuntimeError(
                "Staging nie może wskazywać "
                "katalogu docelowego."
            )

        if (
            staged / ".git"
        ).exists() or (
            staged / "tests"
        ).exists():
            raise RuntimeError(
                "Wydanie zawiera elementy "
                "deweloperskie."
            )

    def _prepare_runtime(
        self,
        staged: Path,
    ) -> None:
        venv_dir = staged / ".venv"

        subprocess.run(
            [
                self.python_executable,
                "-m",
                "venv",
                str(venv_dir),
            ],
            check=True,
        )

        python_path = (
            venv_dir / "bin/python"
        )

        subprocess.run(
            [
                str(python_path),
                "-m",
                "pip",
                "install",
                "--upgrade",
                "pip",
            ],
            check=True,
        )

        subprocess.run(
            [
                str(python_path),
                "-m",
                "pip",
                "install",
                "-r",
                str(
                    staged
                    / "requirements.txt"
                ),
            ],
            check=True,
        )

    @staticmethod
    def _swap_installation(
        staged: Path,
        destination: Path,
    ) -> Path | None:
        backup = destination.with_name(
            destination.name
            + ".install-old"
        )

        if backup.exists():
            shutil.rmtree(
                backup,
                ignore_errors=True,
            )

        had_destination = destination.exists()

        try:
            if had_destination:
                destination.replace(backup)

            staged.replace(destination)
        except Exception:
            if destination.exists():
                shutil.rmtree(
                    destination,
                    ignore_errors=True,
                )

            if backup.exists():
                backup.replace(destination)

            raise

        return backup if had_destination else None

    @staticmethod
    def _rollback_after_failed_validation(
        destination: Path,
        backup: Path | None,
    ) -> None:
        if destination.exists():
            shutil.rmtree(
                destination,
                ignore_errors=True,
            )

        if backup is not None and backup.exists():
            backup.replace(destination)

    def install_desktop_integration(
        self,
        *,
        application_name: str = "Inwestor 4.0 RC1",
    ) -> DesktopIntegrationResult:
        application_dir = self.paths.application_dir

        if not application_dir.is_dir():
            raise FileNotFoundError(
                "Najpierw zainstaluj aplikację."
            )

        launcher_source = application_dir / "start_release.sh"
        icon_source = (
            application_dir
            / "desktop"
            / "inwestor.svg"
        )
        template_path = (
            application_dir
            / "desktop"
            / "inwestor.desktop.in"
        )

        for required in (
            launcher_source,
            icon_source,
            template_path,
        ):
            if not required.is_file():
                raise FileNotFoundError(
                    f"Brak pliku integracji: {required}"
                )

        self.paths.launcher_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )
        self.paths.desktop_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )
        self.paths.icon_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        launcher_text = (
            "#!/usr/bin/env bash\n"
            "set -euo pipefail\n"
            f'exec "{launcher_source}" "$@"\n'
        )
        self.paths.launcher_path.write_text(
            launcher_text,
            encoding="utf-8",
        )
        self.paths.launcher_path.chmod(0o755)

        shutil.copy2(
            icon_source,
            self.paths.icon_path,
        )
        self.paths.icon_path.chmod(0o644)

        template = template_path.read_text(
            encoding="utf-8"
        )
        desktop_text = render_desktop_entry(
            template,
            name=application_name,
            exec_path=self.paths.launcher_path,
            icon_path=self.paths.icon_path,
        )
        self.paths.desktop_path.write_text(
            desktop_text,
            encoding="utf-8",
        )
        self.paths.desktop_path.chmod(0o644)

        desktop_valid, validation_message = (
            validate_desktop_entry(
                self.paths.desktop_path
            )
        )

        if not desktop_valid:
            raise RuntimeError(
                "Nieprawidłowy plik .desktop: "
                f"{validation_message}"
            )

        desktop_database_updated = (
            self._run_optional_command(
                "update-desktop-database",
                str(self.paths.desktop_path.parent),
            )
        )

        icon_cache_updated = (
            self._run_optional_command(
                "gtk-update-icon-cache",
                "-f",
                "-t",
                str(self.paths.icon_path.parents[3]),
            )
        )

        return DesktopIntegrationResult(
            launcher_path=self.paths.launcher_path,
            desktop_path=self.paths.desktop_path,
            icon_path=self.paths.icon_path,
            desktop_valid=desktop_valid,
            desktop_validation_message=(
                validation_message
            ),
            desktop_database_updated=(
                desktop_database_updated
            ),
            icon_cache_updated=icon_cache_updated,
        )

    def validate_desktop_integration(
        self,
    ) -> tuple[bool, tuple[str, ...]]:
        errors: list[str] = []

        if not self.paths.launcher_path.is_file():
            errors.append("launcher_missing")
        elif not os.access(
            self.paths.launcher_path,
            os.X_OK,
        ):
            errors.append("launcher_not_executable")

        if not self.paths.icon_path.is_file():
            errors.append("icon_missing")

        if not self.paths.desktop_path.is_file():
            errors.append("desktop_missing")
        else:
            ok, message = validate_desktop_entry(
                self.paths.desktop_path
            )
            if not ok:
                errors.append(
                    "desktop_invalid: " + message
                )

        return not errors, tuple(errors)

    @staticmethod
    def _run_optional_command(
        command: str,
        *arguments: str,
    ) -> bool:
        executable = shutil.which(command)

        if executable is None:
            return False

        process = subprocess.run(
            [executable, *arguments],
            capture_output=True,
            text=True,
        )
        return process.returncode == 0

    def _ensure_user_directories(
        self,
    ) -> None:
        for directory in (
            self.paths.user_data_dir,
            self.paths.user_config_dir,
            self.paths.user_state_dir,
            (
                self.paths.user_data_dir
                / "reports"
            ),
            (
                self.paths.user_data_dir
                / "backup"
            ),
            (
                self.paths.user_data_dir
                / "xtb"
            ),
            (
                self.paths.user_data_dir
                / "exports"
            ),
            (
                self.paths.user_state_dir
                / "logs"
            ),
        ):
            directory.mkdir(
                parents=True,
                exist_ok=True,
            )
