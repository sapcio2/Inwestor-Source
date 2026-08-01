from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys
import sysconfig
from typing import Any


@dataclass(frozen=True, slots=True)
class EmbeddedPythonResult:
    appdir_path: Path
    stdlib_source: Path
    stdlib_destination: Path
    libpython_source: Path | None
    libpython_destination: Path | None
    python_version: str
    file_count: int
    total_size_bytes: int

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        for key in (
            "appdir_path",
            "stdlib_source",
            "stdlib_destination",
            "libpython_source",
            "libpython_destination",
        ):
            value = data[key]
            data[key] = str(value) if value is not None else None
        return data


class EmbeddedPythonBuilder:
    def __init__(
        self,
        appdir_path: Path,
        *,
        stdlib_source: Path | None = None,
        libpython_source: Path | None = None,
    ) -> None:
        self.appdir_path = Path(appdir_path).resolve()
        self.stdlib_source = (
            Path(stdlib_source).resolve()
            if stdlib_source is not None
            else self._default_stdlib()
        )
        self.libpython_source = (
            Path(libpython_source).resolve()
            if libpython_source is not None
            else self._default_libpython()
        )

    @property
    def python_short(self) -> str:
        return f"{sys.version_info.major}.{sys.version_info.minor}"

    def build(self) -> EmbeddedPythonResult:
        self._validate_appdir()

        if not self.stdlib_source.is_dir():
            raise FileNotFoundError(
                f"Brak biblioteki standardowej: {self.stdlib_source}"
            )

        destination = (
            self.appdir_path
            / "usr/lib"
            / f"python{self.python_short}"
        )

        if destination.exists():
            shutil.rmtree(destination)

        shutil.copytree(
            self.stdlib_source,
            destination,
            ignore=self._ignore_stdlib,
            symlinks=False,
        )

        libpython_destination = self._copy_libpython()
        self._patch_launcher()
        self._write_metadata(
            destination,
            libpython_destination,
        )
        self.validate()

        collected = [
            path
            for path in destination.rglob("*")
            if path.is_file()
        ]

        if libpython_destination is not None:
            collected.append(libpython_destination)

        return EmbeddedPythonResult(
            appdir_path=self.appdir_path,
            stdlib_source=self.stdlib_source,
            stdlib_destination=destination,
            libpython_source=self.libpython_source,
            libpython_destination=libpython_destination,
            python_version=(
                f"{sys.version_info.major}."
                f"{sys.version_info.minor}."
                f"{sys.version_info.micro}"
            ),
            file_count=len(collected),
            total_size_bytes=sum(
                path.stat().st_size for path in collected
            ),
        )

    def validate(self) -> None:
        stdlib = (
            self.appdir_path
            / "usr/lib"
            / f"python{self.python_short}"
        )

        required = (
            stdlib / "encodings/__init__.py",
            stdlib / "json/__init__.py",
            stdlib / "asyncio/__init__.py",
            stdlib / "email/__init__.py",
            stdlib / "logging/__init__.py",
            (
                stdlib / "pathlib/__init__.py"
                if (
                    stdlib
                    / "pathlib/__init__.py"
                ).is_file()
                else stdlib / "pathlib.py"
            ),
            stdlib / "sqlite3/__init__.py",
            stdlib / "tkinter/__init__.py",
            stdlib / "multiprocessing/__init__.py",
            stdlib / "zoneinfo/__init__.py",
            stdlib / "lib-dynload",
        )

        missing = [str(path) for path in required if not path.exists()]
        if missing:
            raise ValueError(
                "Niekompletny embedded runtime. Brak: "
                + ", ".join(missing)
            )

        launcher = (
            self.appdir_path / "usr/bin/inwestor"
        ).read_text(encoding="utf-8")

        for token in (
            "PYTHONHOME",
            "PYTHONNOUSERSITE",
            "LD_LIBRARY_PATH",
        ):
            if token not in launcher:
                raise ValueError(
                    f"Launcher nie ustawia: {token}"
                )

        self._validate_runtime_process()

    def _validate_runtime_process(self) -> None:
        python = self.appdir_path / "usr/bin/python3"
        site = self._site_packages()
        app_root = (
            self.appdir_path
            / "usr/lib/inwestor/application"
        )

        env = os.environ.copy()
        env["PYTHONHOME"] = str(
            self.appdir_path / "usr"
        )
        env["PYTHONNOUSERSITE"] = "1"
        env["PYTHONPATH"] = os.pathsep.join(
            (str(site), str(app_root))
        )
        env["LD_LIBRARY_PATH"] = (
            str(self.appdir_path / "usr/lib")
            + os.pathsep
            + env.get("LD_LIBRARY_PATH", "")
        )

        script = (
            "import json, sys, asyncio, email, encodings, logging, "
            "multiprocessing, sqlite3, tkinter, zoneinfo\n"
            "print(json.dumps({'paths': sys.path, "
            "'json_file': json.__file__, "
            "'prefix': sys.prefix}))\n"
        )

        completed = subprocess.run(
            [str(python), "-c", script],
            check=False,
            capture_output=True,
            text=True,
            timeout=45,
            env=env,
            cwd=app_root,
        )

        if completed.returncode != 0:
            raise RuntimeError(
                "Osadzony Python nie uruchamia się: "
                + completed.stderr.strip()
            )

        data = json.loads(completed.stdout.strip())
        appdir_text = str(self.appdir_path)

        if not str(data.get("json_file", "")).startswith(appdir_text):
            raise RuntimeError(
                "Moduł json nie pochodzi z AppDir."
            )

        forbidden = (
            f"/usr/lib/python{self.python_short}",
            f"/usr/local/lib/python{self.python_short}",
        )

        external = [
            path
            for path in data.get("paths", [])
            if any(str(path).startswith(prefix) for prefix in forbidden)
        ]

        if external:
            raise RuntimeError(
                "Runtime korzysta z systemowej stdlib: "
                + ", ".join(map(str, external))
            )

    def _validate_appdir(self) -> None:
        required = (
            self.appdir_path / "AppRun",
            self.appdir_path / "usr/bin/python3",
            self.appdir_path / "usr/bin/inwestor",
            self.appdir_path
            / "usr/lib/inwestor/application/main.py",
        )
        missing = [str(path) for path in required if not path.is_file()]
        if missing:
            raise FileNotFoundError(
                "Niekompletny AppDir. Brak: "
                + ", ".join(missing)
            )

    def _copy_libpython(self) -> Path | None:
        source = self.libpython_source
        if source is None:
            return None
        if not source.is_file():
            raise FileNotFoundError(f"Brak libpython: {source}")

        target_dir = self.appdir_path / "usr/lib"
        target_dir.mkdir(parents=True, exist_ok=True)
        destination = target_dir / source.name
        shutil.copy2(source, destination, follow_symlinks=True)

        soname = sysconfig.get_config_var("INSTSONAME")
        if soname and soname != destination.name:
            link = target_dir / soname
            if link.exists() or link.is_symlink():
                link.unlink()
            link.symlink_to(destination.name)

        return destination

    def _patch_launcher(self) -> None:
        path = self.appdir_path / "usr/bin/inwestor"
        text = path.read_text(encoding="utf-8")

        if "export PYTHONHOME=" in text:
            return

        lines = text.splitlines(keepends=True)
        insert_at = None

        for index, line in enumerate(lines):
            if line.startswith('APP_ROOT="$APPDIR/'):
                insert_at = index + 1
                break

        if insert_at is None:
            raise ValueError(
                "Nie znaleziono APP_ROOT w launcherze."
            )

        additions = [
            'export PYTHONHOME="$APPDIR/usr"\n',
            "export PYTHONNOUSERSITE=1\n",
            'export LD_LIBRARY_PATH="$APPDIR/usr/lib:${LD_LIBRARY_PATH:-}"\n',
        ]
        lines[insert_at:insert_at] = additions
        path.write_text("".join(lines), encoding="utf-8")
        path.chmod(0o755)

    def _write_metadata(
        self,
        stdlib_destination: Path,
        libpython_destination: Path | None,
    ) -> None:
        path = (
            self.appdir_path
            / "usr/lib/inwestor/embedded_python_info.json"
        )
        path.write_text(
            json.dumps(
                {
                    "format": "inwestor-embedded-python",
                    "format_version": 1,
                    "python_version": (
                        f"{sys.version_info.major}."
                        f"{sys.version_info.minor}."
                        f"{sys.version_info.micro}"
                    ),
                    "stdlib": str(stdlib_destination),
                    "libpython": (
                        str(libpython_destination)
                        if libpython_destination
                        else None
                    ),
                },
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )

    def _site_packages(self) -> Path:
        matches = sorted(
            (
                self.appdir_path / "usr/lib/inwestor"
            ).glob("python*/site-packages")
        )
        if not matches:
            raise FileNotFoundError(
                "Brak site-packages w AppDir."
            )
        return matches[0]

    @staticmethod
    def _ignore_stdlib(
        directory: str,
        names: list[str],
    ) -> set[str]:
        ignored = {
            name
            for name in names
            if (
                name in {
                    "__pycache__",
                    "site-packages",
                    "dist-packages",
                    "ensurepip",
                    "idlelib",
                    "turtledemo",
                }
                or name.endswith(".pyc")
                or name.endswith(".pyo")
            )
        }

        if Path(directory).name in {
            "tkinter",
            "sqlite3",
            "unittest",
            "ctypes",
            "lib2to3",
        }:
            ignored.update(
                name for name in names
                if name in {"test", "tests"}
            )

        return ignored

    @staticmethod
    def _default_stdlib() -> Path:
        value = sysconfig.get_paths().get("stdlib")
        if not value:
            raise RuntimeError(
                "Nie można ustalić stdlib."
            )
        return Path(value).resolve()

    @staticmethod
    def _default_libpython() -> Path | None:
        libdir = sysconfig.get_config_var("LIBDIR")
        library = (
            sysconfig.get_config_var("LDLIBRARY")
            or sysconfig.get_config_var("INSTSONAME")
        )
        if not libdir or not library:
            return None

        candidate = Path(libdir) / library
        return candidate.resolve() if candidate.exists() else None
