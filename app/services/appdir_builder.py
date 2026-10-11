from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
import json
import os
import shutil
import sys
import sysconfig
from typing import Any


@dataclass(frozen=True, slots=True)
class AppDirBuildResult:
    version: str
    architecture: str
    appdir_path: Path
    python_path: Path
    site_packages_path: Path
    file_count: int
    total_size_bytes: int

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        for key in (
            "appdir_path",
            "python_path",
            "site_packages_path",
        ):
            data[key] = str(data[key])
        return data


class AppDirBuilder:
    """Buduje katalog AppDir będący wejściem dla appimagetool."""

    REQUIRED_RELEASE_ITEMS = (
        "app",
        "main.py",
        "requirements.txt",
        "release_info.json",
        "desktop/inwestor.desktop.in",
        "desktop/inwestor.svg",
    )

    def __init__(
        self,
        release_dir: Path,
        *,
        output_dir: Path,
        python_executable: Path | None = None,
        source_site_packages: Path | None = None,
    ) -> None:
        self.release_dir = Path(release_dir).resolve()
        self.output_dir = Path(output_dir).resolve()
        self.python_executable = Path(
            python_executable or sys.executable
        ).resolve()
        self.source_site_packages = (
            Path(source_site_packages).resolve()
            if source_site_packages is not None
            else self._default_site_packages()
        )

    def build(self) -> AppDirBuildResult:
        info = self._load_release_info()
        version = str(info["version"])
        architecture = self._architecture()

        appdir = self.output_dir / "Inwestor_5.AppDir"

        if appdir.exists():
            shutil.rmtree(appdir)

        runtime_dir = appdir / "usr/lib/inwestor"
        app_dir = runtime_dir / "application"
        python_dir = appdir / "usr/bin"
        site_packages_dir = (
            runtime_dir
            / f"python{sys.version_info.major}."
            f"{sys.version_info.minor}"
            / "site-packages"
        )
        share_applications = (
            appdir / "usr/share/applications"
        )
        share_icons = (
            appdir
            / "usr/share/icons/hicolor/scalable/apps"
        )

        for directory in (
            app_dir,
            python_dir,
            site_packages_dir,
            share_applications,
            share_icons,
        ):
            directory.mkdir(parents=True, exist_ok=True)

        self._copy_release(app_dir)
        python_path = self._copy_python(python_dir)
        self._copy_site_packages(site_packages_dir)
        self._copy_embedded_stdlib(appdir, runtime_dir)
        # LIN1_0t_FIX1_BUNDLED_OPENSSL: _ssl built on Debian 13 requires
        # matching OpenSSL 3 libraries on older hosts such as Ubuntu 24.04.
        # Keep them in usr/lib, already first in the launcher LD_LIBRARY_PATH.
        for library_name in ("libcrypto.so.3", "libssl.so.3"):
            source = Path("/lib/x86_64-linux-gnu") / library_name
            if not source.is_file():
                raise FileNotFoundError(f"Required bundled OpenSSL library missing: {source}")
            target = appdir / "usr" / "lib" / library_name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
        self._write_app_run(appdir)
        self._write_internal_launcher(
            python_dir,
            app_dir=app_dir,
            site_packages_dir=site_packages_dir,
        )
        self._write_desktop_entry(
            appdir,
            share_applications,
            version=version,
        )
        self._copy_icon(appdir, share_icons)
        self._write_runtime_metadata(
            runtime_dir,
            version=version,
            architecture=architecture,
            python_path=python_path,
            site_packages_path=site_packages_dir,
        )

        self.validate(appdir)

        files = [
            path
            for path in appdir.rglob("*")
            if path.is_file()
        ]

        return AppDirBuildResult(
            version=version,
            architecture=architecture,
            appdir_path=appdir,
            python_path=python_path,
            site_packages_path=site_packages_dir,
            file_count=len(files),
            total_size_bytes=sum(
                path.stat().st_size
                for path in files
            ),
        )

    def validate(
        self,
        appdir: Path,
    ) -> None:
        root = Path(appdir)

        required = (
            root / "AppRun",
            root / "inwestor.desktop",
            root / "inwestor.svg",
            root / "usr/bin/inwestor",
            root / "usr/bin/python3",
            root
            / "usr/lib/inwestor/application/main.py",
            root
            / "usr/lib/inwestor/application/"
            "release_info.json",
            root
            / "usr/share/applications/"
            "inwestor.desktop",
            root
            / "usr/share/icons/hicolor/"
            "scalable/apps/inwestor.svg",
        )

        missing = [
            str(path)
            for path in required
            if not path.is_file()
        ]

        if missing:
            raise ValueError(
                "Niekompletny AppDir. Brak: "
                + ", ".join(missing)
            )

        for executable in (
            root / "AppRun",
            root / "usr/bin/inwestor",
            root / "usr/bin/python3",
        ):
            if not os.access(executable, os.X_OK):
                raise ValueError(
                    "Plik nie jest wykonywalny: "
                    f"{executable}"
                )

        desktop = (
            root / "inwestor.desktop"
        ).read_text(encoding="utf-8")

        if (
            "Exec=inwestor" not in desktop
            or "Icon=inwestor" not in desktop
            or "Type=Application" not in desktop
        ):
            raise ValueError(
                "Nieprawidłowy plik desktop AppDir."
            )

        forbidden = [
            path
            for path in root.rglob("*")
            if (
                path.name == "__pycache__"
                or path.suffix in {".pyc", ".pyo"}
            )
        ]

        if forbidden:
            raise ValueError(
                "AppDir zawiera pliki zabronione."
            )

    def _load_release_info(
        self,
    ) -> dict[str, Any]:
        if not self.release_dir.is_dir():
            raise FileNotFoundError(
                "Brak katalogu wydania: "
                f"{self.release_dir}"
            )

        for item in self.REQUIRED_RELEASE_ITEMS:
            if not (self.release_dir / item).exists():
                raise FileNotFoundError(
                    "Niekompletne wydanie. Brak: "
                    f"{item}"
                )

        try:
            info = json.loads(
                (
                    self.release_dir
                    / "release_info.json"
                ).read_text(encoding="utf-8")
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

        return info

    def _copy_release(
        self,
        destination: Path,
    ) -> None:
        ignore = shutil.ignore_patterns(
            "__pycache__",
            "*.pyc",
            "*.pyo",
            ".venv",
            "*.bak",
            "*.tmp",
        )

        for item in self.release_dir.iterdir():
            target = destination / item.name

            if item.is_dir():
                shutil.copytree(
                    item,
                    target,
                    ignore=ignore,
                )
            else:
                shutil.copy2(item, target)

    def _copy_python(
        self,
        python_dir: Path,
    ) -> Path:
        if not self.python_executable.is_file():
            raise FileNotFoundError(
                "Brak interpretera Python: "
                f"{self.python_executable}"
            )

        destination = python_dir / "python3"
        shutil.copy2(
            self.python_executable,
            destination,
            follow_symlinks=True,
        )
        destination.chmod(0o755)
        return destination

    def _copy_site_packages(
        self,
        destination: Path,
    ) -> None:
        if not self.source_site_packages.is_dir():
            raise FileNotFoundError(
                "Brak site-packages: "
                f"{self.source_site_packages}"
            )

        ignore = shutil.ignore_patterns(
            "__pycache__",
            "*.pyc",
            "*.pyo",
            "pip",
            "pip-*",
            "setuptools",
            "setuptools-*",
            "wheel",
            "wheel-*",
        )

        shutil.copytree(
            self.source_site_packages,
            destination,
            dirs_exist_ok=True,
            ignore=ignore,
        )

    @staticmethod
    def _copy_embedded_stdlib(appdir: Path, runtime_dir: Path) -> None:
        """Osadza bibliotekę standardową zgodną z interpreterem build hosta."""
        source = Path(sysconfig.get_path("stdlib")).resolve()
        if not source.is_dir():
            raise FileNotFoundError(f"Brak standardowej biblioteki Python: {source}")
        version = f"python{sys.version_info.major}.{sys.version_info.minor}"
        target = appdir / "usr/lib" / version
        shutil.copytree(
            source, target,
            ignore=shutil.ignore_patterns(
                "__pycache__", "*.pyc", "*.pyo", "test", "tests"
            ),
        )
        for required in ("encodings", "lib-dynload"):
            if not (target / required).is_dir():
                raise RuntimeError(f"Niekompletna stdlib: {target / required}")
        metadata = {
            "python_version": (
                f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
            ),
            "stdlib_path": str(target),
            "source_stdlib": str(source),
        }
        (runtime_dir / "embedded_python_info.json").write_text(
            json.dumps(metadata, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    @staticmethod
    def _write_app_run(
        appdir: Path,
    ) -> None:
        path = appdir / "AppRun"
        path.write_text(
            "#!/usr/bin/env bash\n"
            "set -euo pipefail\n"
            'HERE="$(cd "$(dirname "$0")" && pwd)"\n'
            # LIN1_0s_PORTABLE_GUARD: when an AppImage sits next to portable.mode,
            # require a verified isolated data environment before any Python starts.
            'if [[ -n "${APPIMAGE:-}" ]]; then\n'
            '  PORTABLE_BASE="$(cd -- "$(dirname -- "$APPIMAGE")" && pwd -P)"\n'
            '  if [[ -f "$PORTABLE_BASE/portable.mode" ]]; then\n'
            '    DATA="$PORTABLE_BASE/Data"\n'
            '    if [[ -L "$DATA" || ! -d "$DATA" ]]; then\n'
            '      echo "STOP PORTABLE: nieprawidlowy katalog Data." >&2; exit 90\n'
            '    fi\n'
            '    DATA_REAL="$(cd -- "$DATA" && pwd -P)"\n'
            '    if [[ "$DATA_REAL" != "$DATA" ]]; then\n'
            '      echo "STOP PORTABLE: Data poza katalogiem Portable." >&2; exit 90\n'
            '    fi\n'
            '    for KEY in HOME XDG_DATA_HOME XDG_CONFIG_HOME XDG_STATE_HOME XDG_CACHE_HOME TMPDIR; do\n'
            '      case "$KEY" in\n'
            '        HOME) EXPECTED="$DATA/home" ;;\n'
            '        XDG_DATA_HOME) EXPECTED="$DATA/share" ;;\n'
            '        XDG_CONFIG_HOME) EXPECTED="$DATA/config" ;;\n'
            '        XDG_STATE_HOME) EXPECTED="$DATA/state" ;;\n'
            '        XDG_CACHE_HOME) EXPECTED="$DATA/cache" ;;\n'
            '        TMPDIR) EXPECTED="$DATA/tmp" ;;\n'
            '      esac\n'
            '      if [[ "${!KEY:-}" != "$EXPECTED" || -L "$EXPECTED" || ! -d "$EXPECTED" ]]; then\n'
            '        echo "STOP PORTABLE: brak izolacji $KEY. Uzyj Uruchom_Inwestor.sh." >&2; exit 90\n'
            '      fi\n'
            '      ACTUAL="$(cd -- "$EXPECTED" && pwd -P)"\n'
            '      if [[ "$ACTUAL" != "$EXPECTED" ]]; then\n'
            '        echo "STOP PORTABLE: niebezpieczna sciezka $KEY." >&2; exit 90\n'
            '      fi\n'
            '    done\n'
            '    if [[ ! -f "$DATA/share/inwestor/inwestor.db" ]]; then\n'
            '      echo "STOP PORTABLE: brak bazy USB." >&2; exit 90\n'
            '    fi\n'
            '  fi\n'
            'fi\n'
            'exec "$HERE/usr/bin/inwestor" "$@"\n',
            encoding="utf-8",
        )
        path.chmod(0o755)

    @staticmethod
    def _write_internal_launcher(
        python_dir: Path,
        *,
        app_dir: Path,
        site_packages_dir: Path,
    ) -> None:
        relative_app = app_dir.relative_to(
            python_dir.parents[1]
        )
        relative_site = site_packages_dir.relative_to(
            python_dir.parents[1]
        )

        path = python_dir / "inwestor"
        path.write_text(
            "#!/usr/bin/env bash\n"
            "set -euo pipefail\n"
            'APPDIR="${APPDIR:-'
            '$(cd "$(dirname "$0")/../.." && pwd)}"\n'
            f'APP_ROOT="$APPDIR/{relative_app.as_posix()}"\n'
            f'SITE_PACKAGES="$APPDIR/{relative_site.as_posix()}"\n'
            'export PYTHONHOME="$APPDIR/usr"\n'
            'export PYTHONNOUSERSITE="1"\n'
            'export PYTHONDONTWRITEBYTECODE="1"\n'
            'export LD_LIBRARY_PATH="$APPDIR/usr/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"\n'
            'export PYTHONPATH="$SITE_PACKAGES:$APP_ROOT"\n'
            'export MPLCONFIGDIR="${XDG_CACHE_HOME:-'
            '$HOME/.cache}/inwestor/matplotlib"\n'
            'mkdir -p '
            '"${HOME}/.local/share/inwestor" '
            '"${HOME}/.config/inwestor" '
            '"${HOME}/.local/state/inwestor/logs" '
            '"$MPLCONFIGDIR"\n'
            'cd "$APP_ROOT"\n'
            'exec "$APPDIR/usr/bin/python3" '
            '-m app.startup_launcher "$@"\n',
            encoding="utf-8",
        )
        path.chmod(0o755)

    def _write_desktop_entry(
        self,
        appdir: Path,
        share_applications: Path,
        *,
        version: str,
    ) -> None:
        template = (
            self.release_dir
            / "desktop/inwestor.desktop.in"
        ).read_text(encoding="utf-8")

        desktop = (
            template.replace(
                "@NAME@",
                f"Inwestor {version}",
            )
            .replace("@EXEC@", "inwestor")
            .replace("@ICON@", "inwestor")
        )

        if "@" in desktop:
            raise ValueError(
                "Niepodstawione znaczniki desktop."
            )

        for path in (
            appdir / "inwestor.desktop",
            share_applications
            / "inwestor.desktop",
        ):
            path.write_text(
                desktop,
                encoding="utf-8",
            )
            path.chmod(0o644)

    def _copy_icon(
        self,
        appdir: Path,
        share_icons: Path,
    ) -> None:
        source = (
            self.release_dir
            / "desktop/inwestor.svg"
        )

        for destination in (
            appdir / "inwestor.svg",
            share_icons / "inwestor.svg",
        ):
            shutil.copy2(source, destination)
            destination.chmod(0o644)

    @staticmethod
    def _write_runtime_metadata(
        runtime_dir: Path,
        *,
        version: str,
        architecture: str,
        python_path: Path,
        site_packages_path: Path,
    ) -> None:
        metadata = {
            "format": "inwestor-appdir",
            "format_version": 1,
            "version": version,
            "architecture": architecture,
            "python_version": (
                f"{sys.version_info.major}."
                f"{sys.version_info.minor}."
                f"{sys.version_info.micro}"
            ),
            "python_path": str(python_path),
            "site_packages_path": str(
                site_packages_path
            ),
        }

        (runtime_dir / "appdir_info.json").write_text(
            json.dumps(
                metadata,
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )

    @staticmethod
    def _architecture() -> str:
        machine = os.uname().machine.lower()

        return {
            "x86_64": "x86_64",
            "amd64": "x86_64",
            "aarch64": "aarch64",
            "arm64": "aarch64",
        }.get(machine, machine)

    @staticmethod
    def _default_site_packages() -> Path:
        purelib = sysconfig.get_paths().get(
            "purelib"
        )

        if not purelib:
            raise RuntimeError(
                "Nie można ustalić site-packages."
            )

        return Path(purelib).resolve()
