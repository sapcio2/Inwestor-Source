from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
import json
import os
import platform
import shutil
from typing import Any


@dataclass(frozen=True, slots=True)
class AppImageBuildPlan:
    version: str
    architecture: str
    appdir_path: Path
    output_dir: Path
    artifact_path: Path
    checksum_path: Path
    manifest_path: Path
    appimagetool_path: Path | None
    ready: bool
    errors: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)

        for key in (
            "appdir_path",
            "output_dir",
            "artifact_path",
            "checksum_path",
            "manifest_path",
            "appimagetool_path",
        ):
            value = data[key]
            data[key] = (
                str(value)
                if value is not None
                else None
            )

        return data


class AppImageBuilder:
    REQUIRED_APPDIR_ITEMS = (
        "AppRun",
        "inwestor.desktop",
        "inwestor.svg",
        "usr/bin/inwestor",
        "usr/bin/python3",
        "usr/lib/inwestor/application/main.py",
        "usr/lib/inwestor/appdir_info.json",
        "usr/lib/inwestor/embedded_python_info.json",
    )

    def __init__(
        self,
        appdir_path: Path,
        *,
        output_dir: Path,
        appimagetool_path: Path | None = None,
    ) -> None:
        self.appdir_path = Path(
            appdir_path
        ).resolve()
        self.output_dir = Path(
            output_dir
        ).resolve()
        self.appimagetool_path = (
            Path(appimagetool_path).resolve()
            if appimagetool_path is not None
            else self._discover_appimagetool()
        )

    def prepare(self) -> AppImageBuildPlan:
        errors = list(
            self._validate_appdir()
        )

        version = self._read_version()
        architecture = self._architecture()

        if self.appimagetool_path is None:
            errors.append(
                "appimagetool_not_found"
            )
        elif not self.appimagetool_path.is_file():
            errors.append(
                "appimagetool_invalid"
            )
        elif not os.access(
            self.appimagetool_path,
            os.X_OK,
        ):
            errors.append(
                "appimagetool_not_executable"
            )

        safe_version = (
            version.replace(" ", "_")
            .replace("/", "_")
        )
        artifact_name = (
            f"Inwestor_4_{safe_version}_"
            f"{architecture}.AppImage"
        )

        self.output_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

        artifact_path = (
            self.output_dir / artifact_name
        )
        checksum_path = Path(
            str(artifact_path) + ".sha256"
        )
        manifest_path = (
            self.output_dir
            / "appimage_build_plan.json"
        )

        plan = AppImageBuildPlan(
            version=version,
            architecture=architecture,
            appdir_path=self.appdir_path,
            output_dir=self.output_dir,
            artifact_path=artifact_path,
            checksum_path=checksum_path,
            manifest_path=manifest_path,
            appimagetool_path=self.appimagetool_path,
            ready=not errors,
            errors=tuple(errors),
        )

        manifest_path.write_text(
            json.dumps(
                plan.to_dict(),
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )

        return plan

    def _validate_appdir(
        self,
    ) -> tuple[str, ...]:
        if not self.appdir_path.is_dir():
            return ("appdir_missing",)

        errors: list[str] = []

        for relative in self.REQUIRED_APPDIR_ITEMS:
            path = self.appdir_path / relative

            if not path.is_file():
                errors.append(
                    f"missing:{relative}"
                )

        for relative in (
            "AppRun",
            "usr/bin/inwestor",
            "usr/bin/python3",
        ):
            path = self.appdir_path / relative

            if (
                path.is_file()
                and not os.access(path, os.X_OK)
            ):
                errors.append(
                    f"not_executable:{relative}"
                )

        desktop_path = (
            self.appdir_path
            / "inwestor.desktop"
        )

        if desktop_path.is_file():
            content = desktop_path.read_text(
                encoding="utf-8"
            )

            required = (
                "Type=Application",
                "Exec=inwestor",
                "Icon=inwestor",
            )

            missing = [
                value
                for value in required
                if value not in content
            ]

            if missing:
                errors.append(
                    "desktop_invalid"
                )

        forbidden = [
            path
            for path in self.appdir_path.rglob("*")
            if (
                path.name == "__pycache__"
                or path.suffix in {".pyc", ".pyo"}
            )
        ]

        if forbidden:
            errors.append(
                "python_cache_present"
            )

        return tuple(errors)

    def _read_version(self) -> str:
        candidates = (
            self.appdir_path
            / "usr/lib/inwestor/"
            "application/release_info.json",
            self.appdir_path
            / "usr/lib/inwestor/appdir_info.json",
        )

        for path in candidates:
            if not path.is_file():
                continue

            try:
                data = json.loads(
                    path.read_text(
                        encoding="utf-8"
                    )
                )
            except Exception:
                continue

            version = str(
                data.get("version", "")
            ).strip()

            if version:
                return version

        return "unknown"

    @staticmethod
    def _discover_appimagetool() -> Path | None:
        command = shutil.which(
            "appimagetool"
        )

        if command:
            return Path(command).resolve()

        common = (
            Path.home()
            / ".local/bin/appimagetool",
            Path.home()
            / "bin/appimagetool",
            Path("/usr/local/bin/appimagetool"),
        )

        for candidate in common:
            if candidate.is_file():
                return candidate.resolve()

        return None

    @staticmethod
    def _architecture() -> str:
        machine = platform.machine().lower()

        return {
            "amd64": "x86_64",
            "x86_64": "x86_64",
            "arm64": "aarch64",
            "aarch64": "aarch64",
        }.get(machine, machine or "unknown")
