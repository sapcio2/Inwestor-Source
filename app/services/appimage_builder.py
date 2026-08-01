from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import os
import platform
import shutil
import subprocess
import time
from typing import Any

from app.services.appimage_tool_manager import (
    AppImageToolManager,
)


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


@dataclass(frozen=True, slots=True)
class AppImageBuildResult:
    version: str
    architecture: str
    appdir_path: Path
    artifact_path: Path
    checksum_path: Path
    report_path: Path
    appimagetool_path: Path
    appimagetool_sha256: str
    artifact_sha256: str
    artifact_size_bytes: int
    build_seconds: float
    validation_output: str

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)

        for key in (
            "appdir_path",
            "artifact_path",
            "checksum_path",
            "report_path",
            "appimagetool_path",
        ):
            data[key] = str(data[key])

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

    def build(self) -> AppImageBuildResult:
        plan = self.prepare()

        if not plan.ready:
            raise RuntimeError(
                "AppImage nie jest gotowy "
                "do budowy: "
                + ", ".join(plan.errors)
            )

        tool = plan.appimagetool_path

        if tool is None:
            raise RuntimeError(
                "Brak appimagetool."
            )

        plan.artifact_path.unlink(
            missing_ok=True
        )
        plan.checksum_path.unlink(
            missing_ok=True
        )

        started = time.monotonic()
        environment = os.environ.copy()
        environment["ARCH"] = (
            plan.architecture
        )
        environment[
            "APPIMAGE_EXTRACT_AND_RUN"
        ] = "1"
        environment[
            "APPIMAGETOOL_APP_NAME"
        ] = "Inwestor 4"

        completed = subprocess.run(
            [
                str(tool),
                str(plan.appdir_path),
                str(plan.artifact_path),
            ],
            check=False,
            capture_output=True,
            text=True,
            env=environment,
            timeout=600,
        )
        build_seconds = (
            time.monotonic() - started
        )

        if completed.returncode != 0:
            output = (
                completed.stdout
                + "\n"
                + completed.stderr
            ).strip()
            raise RuntimeError(
                "appimagetool zakończył się "
                f"kodem {completed.returncode}: "
                f"{output}"
            )

        if not plan.artifact_path.is_file():
            raise RuntimeError(
                "appimagetool nie utworzył "
                "pliku AppImage."
            )

        if plan.artifact_path.stat().st_size <= 0:
            raise RuntimeError(
                "Utworzony AppImage jest pusty."
            )

        plan.artifact_path.chmod(0o755)

        artifact_sha256 = self._sha256(
            plan.artifact_path
        )
        plan.checksum_path.write_text(
            f"{artifact_sha256}  "
            f"{plan.artifact_path.name}\n",
            encoding="utf-8",
        )

        validation_output = (
            self._validate_artifact(
                plan.artifact_path
            )
        )
        report_path = (
            self.output_dir
            / "appimage_build_report.json"
        )

        result = AppImageBuildResult(
            version=plan.version,
            architecture=plan.architecture,
            appdir_path=plan.appdir_path,
            artifact_path=plan.artifact_path,
            checksum_path=plan.checksum_path,
            report_path=report_path,
            appimagetool_path=tool,
            appimagetool_sha256=(
                self._sha256(tool)
            ),
            artifact_sha256=artifact_sha256,
            artifact_size_bytes=(
                plan.artifact_path.stat().st_size
            ),
            build_seconds=build_seconds,
            validation_output=(
                validation_output
            ),
        )

        payload = result.to_dict()
        payload["format"] = (
            "inwestor-appimage-build"
        )
        payload["format_version"] = 1
        payload["built_at"] = (
            datetime.now(
                timezone.utc
            ).isoformat()
        )

        report_path.write_text(
            json.dumps(
                payload,
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )

        return result

    def _validate_artifact(
        self,
        artifact_path: Path,
    ) -> str:
        environment = os.environ.copy()
        environment[
            "APPIMAGE_EXTRACT_AND_RUN"
        ] = "1"

        completed = subprocess.run(
            [
                str(artifact_path),
                "--appimage-version",
            ],
            check=False,
            capture_output=True,
            text=True,
            env=environment,
            timeout=120,
        )

        output = (
            completed.stdout
            + "\n"
            + completed.stderr
        ).strip()

        if completed.returncode != 0:
            raise RuntimeError(
                "Walidacja AppImage nie "
                "powiodła się: "
                f"{output}"
            )

        return output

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

            if any(
                item not in content
                for item in required
            ):
                errors.append(
                    "desktop_invalid"
                )

        forbidden = [
            path
            for path in self.appdir_path.rglob("*")
            if (
                path.name == "__pycache__"
                or path.suffix in {
                    ".pyc",
                    ".pyo",
                }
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
            / "usr/lib/inwestor/"
            "appdir_info.json",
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
        try:
            return (
                AppImageToolManager()
                .discover()
            )
        except ValueError:
            return None

    @staticmethod
    def _architecture() -> str:
        machine = platform.machine().lower()

        return {
            "amd64": "x86_64",
            "x86_64": "x86_64",
            "arm64": "aarch64",
            "aarch64": "aarch64",
        }.get(
            machine,
            machine or "unknown",
        )

    @staticmethod
    def _sha256(
        path: Path,
    ) -> str:
        digest = hashlib.sha256()

        with Path(path).open("rb") as handle:
            for chunk in iter(
                lambda: handle.read(
                    1024 * 1024
                ),
                b"",
            ):
                digest.update(chunk)

        return digest.hexdigest()
