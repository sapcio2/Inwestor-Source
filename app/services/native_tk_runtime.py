from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
import json
import os
import re
import shutil
import subprocess
import sys
from typing import Any


@dataclass(frozen=True, slots=True)
class NativeLibraryRecord:
    name: str
    source: Path
    destination: Path

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["source"] = str(self.source)
        data["destination"] = str(
            self.destination
        )
        return data


@dataclass(frozen=True, slots=True)
class NativeTkRuntimeResult:
    appdir_path: Path
    tkinter_extension: Path
    libraries: tuple[NativeLibraryRecord, ...]
    tcl_library: Path
    tk_library: Path
    metadata_path: Path

    def to_dict(self) -> dict[str, Any]:
        return {
            "appdir_path": str(self.appdir_path),
            "tkinter_extension": str(
                self.tkinter_extension
            ),
            "libraries": [
                item.to_dict()
                for item in self.libraries
            ],
            "tcl_library": str(
                self.tcl_library
            ),
            "tk_library": str(
                self.tk_library
            ),
            "metadata_path": str(
                self.metadata_path
            ),
        }


class NativeTkRuntimeBundler:
    """Dołącza natywne biblioteki Tcl/Tk do AppDir."""

    CORE_SYSTEM_LIBRARIES = {
        "ld-linux-x86-64.so.2",
        "ld-linux-aarch64.so.1",
        "libc.so.6",
        "libdl.so.2",
        "libm.so.6",
        "libpthread.so.0",
        "librt.so.1",
        "libresolv.so.2",
        "libutil.so.1",
        "libgcc_s.so.1",
        "libstdc++.so.6",
    }

    LDD_PATTERN = re.compile(
        r"^\s*(?P<name>\S+)\s+=>\s+"
        r"(?P<path>/\S+)\s+\("
    )

    DIRECT_PATTERN = re.compile(
        r"^\s*(?P<path>/\S+)\s+\("
    )

    def __init__(
        self,
        appdir_path: Path,
    ) -> None:
        self.appdir_path = Path(
            appdir_path
        ).resolve()
        self.destination_lib = (
            self.appdir_path / "usr/lib"
        )
        self.runtime_root = (
            self.appdir_path
            / "usr/lib/inwestor"
        )

    def bundle(
        self,
    ) -> NativeTkRuntimeResult:
        self._validate_appdir()
        extension = self._find_tkinter_extension()
        dependencies = self._collect_dependencies(
            extension
        )

        records: list[NativeLibraryRecord] = []

        for name, source in sorted(
            dependencies.items()
        ):
            if name in self.CORE_SYSTEM_LIBRARIES:
                continue

            destination = (
                self.destination_lib / name
            )
            self._copy_library(
                source,
                destination,
            )
            records.append(
                NativeLibraryRecord(
                    name=name,
                    source=source,
                    destination=destination,
                )
            )

        required_names = {
            item.name
            for item in records
        }

        if not any(
            name.startswith("libtk")
            for name in required_names
        ):
            raise RuntimeError(
                "Nie znaleziono biblioteki libtk."
            )

        if not any(
            name.startswith("libtcl")
            for name in required_names
        ):
            raise RuntimeError(
                "Nie znaleziono biblioteki libtcl."
            )

        tcl_source, tk_source = (
            self._discover_script_libraries()
        )
        tcl_destination = (
            self.runtime_root
            / "tcltk"
            / tcl_source.name
        )
        tk_destination = (
            self.runtime_root
            / "tcltk"
            / tk_source.name
        )

        self._copy_tree(
            tcl_source,
            tcl_destination,
        )
        self._copy_tree(
            tk_source,
            tk_destination,
        )
        self._patch_launcher(
            tcl_destination,
            tk_destination,
        )

        metadata_path = (
            self.runtime_root
            / "native_tk_runtime.json"
        )
        result = NativeTkRuntimeResult(
            appdir_path=self.appdir_path,
            tkinter_extension=extension,
            libraries=tuple(records),
            tcl_library=tcl_destination,
            tk_library=tk_destination,
            metadata_path=metadata_path,
        )
        metadata_path.write_text(
            json.dumps(
                {
                    "format": (
                        "inwestor-native-tk-runtime"
                    ),
                    "format_version": 1,
                    **result.to_dict(),
                },
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )

        self.validate()
        return result

    def validate(self) -> None:
        metadata = (
            self.runtime_root
            / "native_tk_runtime.json"
        )

        if not metadata.is_file():
            raise FileNotFoundError(
                "Brak metadanych native Tcl/Tk."
            )

        data = json.loads(
            metadata.read_text(
                encoding="utf-8"
            )
        )
        libraries = data.get(
            "libraries",
            [],
        )

        for item in libraries:
            destination = Path(
                item["destination"]
            )

            if not destination.is_file():
                raise FileNotFoundError(
                    f"Brak biblioteki: {destination}"
                )

        launcher = (
            self.appdir_path
            / "usr/bin/inwestor"
        ).read_text(encoding="utf-8")

        for token in (
            "TCL_LIBRARY",
            "TK_LIBRARY",
            "LD_LIBRARY_PATH",
        ):
            if token not in launcher:
                raise ValueError(
                    f"Launcher nie ustawia {token}."
                )

        self._validate_isolated_import()

    def _validate_isolated_import(
        self,
    ) -> None:
        python = (
            self.appdir_path
            / "usr/bin/python3"
        )
        site_packages = next(
            self.runtime_root.glob(
                "python*/site-packages"
            )
        )
        application = (
            self.runtime_root / "application"
        )
        metadata = json.loads(
            (
                self.runtime_root
                / "native_tk_runtime.json"
            ).read_text(encoding="utf-8")
        )

        env = os.environ.copy()
        env["PYTHONHOME"] = str(
            self.appdir_path / "usr"
        )
        env["PYTHONNOUSERSITE"] = "1"
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env["PYTHONPATH"] = os.pathsep.join(
            (
                str(site_packages),
                str(application),
            )
        )
        env["LD_LIBRARY_PATH"] = (
            str(self.destination_lib)
        )
        env["TCL_LIBRARY"] = metadata[
            "tcl_library"
        ]
        env["TK_LIBRARY"] = metadata[
            "tk_library"
        ]

        script = (
            "import _tkinter, tkinter\n"
            "interp = tkinter.Tcl()\n"
            "print(_tkinter.TK_VERSION)\n"
            "print(interp.eval('info patchlevel'))\n"
            "print(interp.eval('info library'))\n"
        )

        completed = subprocess.run(
            [str(python), "-c", script],
            check=False,
            capture_output=True,
            text=True,
            timeout=60,
            env=env,
            cwd=application,
        )

        if completed.returncode != 0:
            raise RuntimeError(
                "Odizolowany import Tcl/Tk "
                "nie powiódł się: "
                + completed.stderr.strip()
            )

        if str(self.appdir_path) not in (
            completed.stdout
        ):
            raise RuntimeError(
                "Tcl korzysta z biblioteki "
                "spoza AppDir."
            )

    def _collect_dependencies(
        self,
        root_binary: Path,
    ) -> dict[str, Path]:
        pending = [root_binary]
        visited: set[Path] = set()
        found: dict[str, Path] = {}

        while pending:
            binary = pending.pop()

            if binary in visited:
                continue

            visited.add(binary)

            for name, path in self._ldd(
                binary
            ).items():
                if name in self.CORE_SYSTEM_LIBRARIES:
                    continue

                existing = found.get(name)

                if existing is None:
                    found[name] = path
                    pending.append(path)

        return found

    def _ldd(
        self,
        binary: Path,
    ) -> dict[str, Path]:
        completed = subprocess.run(
            ["ldd", str(binary)],
            check=False,
            capture_output=True,
            text=True,
            timeout=30,
        )

        output = (
            completed.stdout
            + completed.stderr
        )

        if completed.returncode != 0:
            raise RuntimeError(
                f"ldd nie powiodło się dla "
                f"{binary}: {output.strip()}"
            )

        if "not found" in output:
            raise RuntimeError(
                f"Brak zależności dla {binary}: "
                f"{output.strip()}"
            )

        result: dict[str, Path] = {}

        for line in output.splitlines():
            match = self.LDD_PATTERN.match(
                line
            )

            if match:
                name = match.group("name")
                path = Path(
                    match.group("path")
                ).resolve()
                result[name] = path
                continue

            direct = self.DIRECT_PATTERN.match(
                line
            )

            if direct:
                path = Path(
                    direct.group("path")
                ).resolve()
                result[path.name] = path

        return result

    def _find_tkinter_extension(
        self,
    ) -> Path:
        candidates = sorted(
            (
                self.appdir_path
                / "usr/lib"
            ).glob(
                "python*/lib-dynload/"
                "_tkinter*.so"
            )
        )

        if not candidates:
            raise FileNotFoundError(
                "Brak modułu _tkinter w AppDir."
            )

        return candidates[0]

    def _discover_script_libraries(
        self,
    ) -> tuple[Path, Path]:
        completed = subprocess.run(
            [
                sys.executable,
                "-c",
                (
                    "import tkinter\n"
                    "interp = tkinter.Tcl()\n"
                    "print(interp.eval("
                    "'info library'))\n"
                    "print(tkinter.TkVersion)\n"
                ),
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=30,
        )

        if completed.returncode != 0:
            raise RuntimeError(
                "Nie można ustalić katalogu Tcl: "
                + completed.stderr.strip()
            )

        lines = [
            line.strip()
            for line in completed.stdout.splitlines()
            if line.strip()
        ]

        if len(lines) < 2:
            raise RuntimeError(
                "Nieprawidłowy raport Tcl/Tk."
            )

        tcl_source = Path(
            lines[0]
        ).resolve()
        version = lines[1]
        candidates = (
            Path("/usr/share/tcltk")
            / f"tk{version}",
            tcl_source.parent
            / f"tk{version}",
            Path("/usr/lib")
            / f"tk{version}",
        )
        tk_source = next(
            (
                path.resolve()
                for path in candidates
                if path.is_dir()
            ),
            None,
        )

        if not tcl_source.is_dir():
            raise FileNotFoundError(
                f"Brak katalogu Tcl: {tcl_source}"
            )

        if tk_source is None:
            raise FileNotFoundError(
                "Nie znaleziono katalogu skryptów Tk."
            )

        return tcl_source, tk_source

    def _patch_launcher(
        self,
        tcl_library: Path,
        tk_library: Path,
    ) -> None:
        path = (
            self.appdir_path
            / "usr/bin/inwestor"
        )
        text = path.read_text(
            encoding="utf-8"
        )

        tcl_relative = tcl_library.relative_to(
            self.appdir_path
        )
        tk_relative = tk_library.relative_to(
            self.appdir_path
        )

        exports = (
            'export TCL_LIBRARY="$APPDIR/'
            f'{tcl_relative}"\n'
            'export TK_LIBRARY="$APPDIR/'
            f'{tk_relative}"\n'
        )

        if "export TCL_LIBRARY=" not in text:
            marker = (
                'export PYTHONNOUSERSITE="1"\n'
            )

            if marker not in text:
                raise ValueError(
                    "Nie znaleziono miejsca "
                    "na zmienne Tcl/Tk."
                )

            text = text.replace(
                marker,
                marker + exports,
                1,
            )

        path.write_text(
            text,
            encoding="utf-8",
        )
        path.chmod(0o755)

    @staticmethod
    def _copy_library(
        source: Path,
        destination: Path,
    ) -> None:
        destination.parent.mkdir(
            parents=True,
            exist_ok=True,
        )
        shutil.copy2(
            source,
            destination,
            follow_symlinks=True,
        )

    @staticmethod
    def _copy_tree(
        source: Path,
        destination: Path,
    ) -> None:
        if destination.exists():
            shutil.rmtree(destination)

        shutil.copytree(
            source,
            destination,
            symlinks=False,
            ignore=shutil.ignore_patterns(
                "__pycache__",
                "*.pyc",
                "*.pyo",
            ),
        )

    def _validate_appdir(self) -> None:
        required = (
            self.appdir_path / "AppRun",
            self.appdir_path
            / "usr/bin/python3",
            self.appdir_path
            / "usr/bin/inwestor",
        )
        missing = [
            str(path)
            for path in required
            if not path.is_file()
        ]

        if missing:
            raise FileNotFoundError(
                "Niekompletny AppDir: "
                + ", ".join(missing)
            )
