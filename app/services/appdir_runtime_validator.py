from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
import json
import os
import shutil
import subprocess
import tempfile
from typing import Any, Iterable


@dataclass(frozen=True, slots=True)
class RuntimeCheck:
    name: str
    ok: bool
    detail: str
    severity: str = "error"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class AppDirRuntimeReport:
    appdir_path: Path
    checks: tuple[RuntimeCheck, ...]
    python_version: str
    import_output: str

    @property
    def errors(self) -> tuple[RuntimeCheck, ...]:
        return tuple(
            check
            for check in self.checks
            if not check.ok
            and check.severity == "error"
        )

    @property
    def warnings(self) -> tuple[RuntimeCheck, ...]:
        return tuple(
            check
            for check in self.checks
            if not check.ok
            and check.severity == "warning"
        )

    @property
    def ok(self) -> bool:
        return not self.errors

    def to_dict(self) -> dict[str, Any]:
        return {
            "appdir_path": str(self.appdir_path),
            "ok": self.ok,
            "python_version": self.python_version,
            "import_output": self.import_output,
            "checks": [
                check.to_dict()
                for check in self.checks
            ],
            "error_count": len(self.errors),
            "warning_count": len(self.warnings),
        }


class AppDirRuntimeValidator:
    DEFAULT_IMPORTS = (
        "sqlite3",
        "tkinter",
        "numpy",
        "pandas",
        "matplotlib",
        "PIL",
        "yfinance",
        "app",
        "app.database.db",
        "app.market.quotes",
        "app.intelligence.priority_engine",
    )

    def __init__(
        self,
        appdir_path: Path,
        *,
        imports: Iterable[str] | None = None,
        timeout_seconds: float = 45.0,
    ) -> None:
        self.appdir_path = Path(
            appdir_path
        ).resolve()
        self.imports = tuple(
            imports or self.DEFAULT_IMPORTS
        )
        self.timeout_seconds = timeout_seconds

    def validate(self) -> AppDirRuntimeReport:
        checks: list[RuntimeCheck] = []
        python_version = ""
        import_output = ""

        checks.extend(
            self._check_required_paths()
        )
        checks.extend(
            self._check_launchers()
        )

        python_path = (
            self.appdir_path
            / "usr/bin/python3"
        )

        if python_path.is_file():
            version_check, python_version = (
                self._check_python_version(
                    python_path
                )
            )
            checks.append(version_check)

            import_check, import_output = (
                self._check_imports(
                    python_path
                )
            )
            checks.append(import_check)

            checks.extend(
                self._check_native_dependencies(
                    python_path
                )
            )

        checks.extend(
            self._check_runtime_metadata()
        )
        checks.extend(
            self._check_user_data_paths()
        )
        checks.extend(
            self._check_external_stdlib()
        )

        return AppDirRuntimeReport(
            appdir_path=self.appdir_path,
            checks=tuple(checks),
            python_version=python_version,
            import_output=import_output,
        )

    def _check_required_paths(
        self,
    ) -> list[RuntimeCheck]:
        required = {
            "AppRun": (
                self.appdir_path / "AppRun"
            ),
            "launcher": (
                self.appdir_path
                / "usr/bin/inwestor"
            ),
            "python": (
                self.appdir_path
                / "usr/bin/python3"
            ),
            "main": (
                self.appdir_path
                / "usr/lib/inwestor/"
                "application/main.py"
            ),
            "metadata": (
                self.appdir_path
                / "usr/lib/inwestor/"
                "appdir_info.json"
            ),
        }

        return [
            RuntimeCheck(
                name=f"required:{name}",
                ok=path.is_file(),
                detail=str(path),
            )
            for name, path in required.items()
        ]

    def _check_launchers(
        self,
    ) -> list[RuntimeCheck]:
        checks: list[RuntimeCheck] = []

        for name, path in (
            (
                "AppRun",
                self.appdir_path / "AppRun",
            ),
            (
                "launcher",
                self.appdir_path
                / "usr/bin/inwestor",
            ),
        ):
            if not path.is_file():
                continue

            executable = os.access(
                path,
                os.X_OK,
            )
            content = path.read_text(
                encoding="utf-8"
            )

            checks.append(
                RuntimeCheck(
                    name=f"executable:{name}",
                    ok=executable,
                    detail=str(path),
                )
            )

            checks.append(
                RuntimeCheck(
                    name=f"shell_syntax:{name}",
                    ok=self._shell_syntax_ok(
                        path
                    ),
                    detail=str(path),
                )
            )

            if name == "launcher":
                expected = (
                    "PYTHONPATH",
                    "MPLCONFIGDIR",
                    "-m app.startup_launcher",
                    "usr/bin/python3",
                )
                missing = [
                    item
                    for item in expected
                    if item not in content
                ]
                checks.append(
                    RuntimeCheck(
                        name="launcher_environment",
                        ok=not missing,
                        detail=(
                            "OK"
                            if not missing
                            else "Brak: "
                            + ", ".join(missing)
                        ),
                    )
                )

        return checks

    def _check_python_version(
        self,
        python_path: Path,
    ) -> tuple[RuntimeCheck, str]:
        try:
            completed = subprocess.run(
                [
                    str(python_path),
                    "-c",
                    (
                        "import platform; "
                        "print(platform.python_version())"
                    ),
                ],
                check=False,
                capture_output=True,
                text=True,
                timeout=self.timeout_seconds,
                env=self._runtime_env(),
            )
        except Exception as exc:
            return (
                RuntimeCheck(
                    name="python_version",
                    ok=False,
                    detail=str(exc),
                ),
                "",
            )

        version = completed.stdout.strip()

        return (
            RuntimeCheck(
                name="python_version",
                ok=(
                    completed.returncode == 0
                    and bool(version)
                ),
                detail=(
                    version
                    if completed.returncode == 0
                    else completed.stderr.strip()
                ),
            ),
            version,
        )

    def _check_imports(
        self,
        python_path: Path,
    ) -> tuple[RuntimeCheck, str]:
        script = (
            "import importlib, json\n"
            f"modules = {list(self.imports)!r}\n"
            "loaded = []\n"
            "for name in modules:\n"
            "    importlib.import_module(name)\n"
            "    loaded.append(name)\n"
            "print(json.dumps(loaded))\n"
        )

        try:
            completed = subprocess.run(
                [
                    str(python_path),
                    "-c",
                    script,
                ],
                check=False,
                capture_output=True,
                text=True,
                timeout=self.timeout_seconds,
                env=self._runtime_env(),
                cwd=self._application_dir(),
            )
        except Exception as exc:
            return (
                RuntimeCheck(
                    name="runtime_imports",
                    ok=False,
                    detail=str(exc),
                ),
                "",
            )

        output = (
            completed.stdout.strip()
            or completed.stderr.strip()
        )

        return (
            RuntimeCheck(
                name="runtime_imports",
                ok=completed.returncode == 0,
                detail=output,
            ),
            output,
        )

    def _check_native_dependencies(
        self,
        python_path: Path,
    ) -> list[RuntimeCheck]:
        ldd = shutil.which("ldd")

        if ldd is None:
            return [
                RuntimeCheck(
                    name="native_dependencies",
                    ok=False,
                    detail="Brak ldd.",
                    severity="warning",
                )
            ]

        binaries = [python_path]

        site_packages = self._site_packages_dir()

        if site_packages.is_dir():
            binaries.extend(
                sorted(
                    site_packages.rglob("*.so")
                )[:40]
            )

        missing: list[str] = []
        checked = 0

        for binary in binaries:
            completed = subprocess.run(
                [ldd, str(binary)],
                check=False,
                capture_output=True,
                text=True,
            )
            checked += 1
            output = (
                completed.stdout
                + completed.stderr
            )

            for line in output.splitlines():
                if "not found" in line:
                    missing.append(
                        f"{binary.name}: "
                        f"{line.strip()}"
                    )

        return [
            RuntimeCheck(
                name="native_dependencies",
                ok=not missing,
                detail=(
                    f"Sprawdzono {checked} plików."
                    if not missing
                    else "; ".join(missing)
                ),
            )
        ]

    def _check_runtime_metadata(
        self,
    ) -> list[RuntimeCheck]:
        path = (
            self.appdir_path
            / "usr/lib/inwestor/appdir_info.json"
        )

        if not path.is_file():
            return []

        try:
            data = json.loads(
                path.read_text(
                    encoding="utf-8"
                )
            )
        except Exception as exc:
            return [
                RuntimeCheck(
                    name="runtime_metadata",
                    ok=False,
                    detail=str(exc),
                )
            ]

        required = (
            "format",
            "version",
            "architecture",
            "python_version",
        )
        missing = [
            field
            for field in required
            if not data.get(field)
        ]

        return [
            RuntimeCheck(
                name="runtime_metadata",
                ok=not missing,
                detail=(
                    "OK"
                    if not missing
                    else "Brak: "
                    + ", ".join(missing)
                ),
            )
        ]

    def _check_user_data_paths(
        self,
    ) -> list[RuntimeCheck]:
        launcher = (
            self.appdir_path
            / "usr/bin/inwestor"
        )

        if not launcher.is_file():
            return []

        content = launcher.read_text(
            encoding="utf-8"
        )
        expected = (
            ".local/share/inwestor",
            ".config/inwestor",
            ".local/state/inwestor",
        )
        missing = [
            path
            for path in expected
            if path not in content
        ]

        return [
            RuntimeCheck(
                name="user_data_paths",
                ok=not missing,
                detail=(
                    "Dane poza AppDir."
                    if not missing
                    else "Brak: "
                    + ", ".join(missing)
                ),
            )
        ]

    def _check_external_stdlib(
        self,
    ) -> list[RuntimeCheck]:
        stdlib = (
            self.appdir_path
            / "usr/lib"
            / (
                f"python"
                f"{os.sys.version_info.major}."
                f"{os.sys.version_info.minor}"
            )
        )

        metadata = (
            self.appdir_path
            / "usr/lib/inwestor/"
            "embedded_python_info.json"
        )

        embedded = (
            stdlib.is_dir()
            and metadata.is_file()
            and (stdlib / "encodings").is_dir()
            and (stdlib / "lib-dynload").is_dir()
        )

        return [
            RuntimeCheck(
                name="embedded_stdlib",
                ok=embedded,
                detail=(
                    str(stdlib)
                    if embedded
                    else "Standard library nie jest w pełni osadzona."
                ),
                severity="error",
            )
        ]

    def _runtime_env(self) -> dict[str, str]:
        env = os.environ.copy()
        app_root = self._application_dir()
        site_packages = self._site_packages_dir()

        env["APPDIR"] = str(
            self.appdir_path
        )
        env["PYTHONPATH"] = os.pathsep.join(
            (
                str(site_packages),
                str(app_root),
            )
        )
        env["MPLBACKEND"] = "Agg"
        env["PYTHONDONTWRITEBYTECODE"] = "1"

        temp_root = tempfile.gettempdir()
        env["MPLCONFIGDIR"] = str(
            Path(temp_root)
            / "inwestor-appdir-selftest"
            / "matplotlib"
        )

        return env

    def _application_dir(self) -> Path:
        return (
            self.appdir_path
            / "usr/lib/inwestor/application"
        )

    def _site_packages_dir(self) -> Path:
        runtime_root = (
            self.appdir_path
            / "usr/lib/inwestor"
        )
        matches = sorted(
            runtime_root.glob(
                "python*/site-packages"
            )
        )
        return (
            matches[0]
            if matches
            else runtime_root
            / "python0.0/site-packages"
        )

    @staticmethod
    def _shell_syntax_ok(
        path: Path,
    ) -> bool:
        bash = shutil.which("bash")

        if bash is None:
            return False

        completed = subprocess.run(
            [bash, "-n", str(path)],
            check=False,
            capture_output=True,
            text=True,
        )
        return completed.returncode == 0
