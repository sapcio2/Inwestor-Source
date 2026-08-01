from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
import hashlib
import json
import platform
import shutil
import subprocess
import sys
from typing import Any


@dataclass(frozen=True, slots=True)
class OfflineBundleResult:
    wheelhouse_dir: Path
    manifest_path: Path
    python_version: str
    python_tag: str
    architecture: str
    wheel_count: int
    total_size_bytes: int

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["wheelhouse_dir"] = str(self.wheelhouse_dir)
        data["manifest_path"] = str(self.manifest_path)
        return data


class OfflineDependencyBundle:
    """Buduje lokalny wheelhouse do instalacji bez Internetu."""

    def __init__(self, requirements_path: Path, *, wheelhouse_dir: Path,
                 python_executable: str | Path | None = None) -> None:
        self.requirements_path = Path(requirements_path).resolve()
        self.wheelhouse_dir = Path(wheelhouse_dir).resolve()
        self.python_executable = str(python_executable or sys.executable)

    def build(self) -> OfflineBundleResult:
        if not self.requirements_path.is_file():
            raise FileNotFoundError(f"Brak requirements.txt: {self.requirements_path}")

        if self.wheelhouse_dir.exists():
            shutil.rmtree(self.wheelhouse_dir)
        self.wheelhouse_dir.mkdir(parents=True, exist_ok=True)

        subprocess.run([
            self.python_executable, "-m", "pip", "download",
            "--only-binary=:all:", "--dest", str(self.wheelhouse_dir),
            "--requirement", str(self.requirements_path),
        ], check=True)

        wheels = sorted(self.wheelhouse_dir.glob("*.whl"))
        if not wheels:
            raise RuntimeError("Nie pobrano żadnych pakietów wheel.")

        manifest = {
            "format": "inwestor-offline-wheelhouse",
            "format_version": 1,
            "python_version": platform.python_version(),
            "python_tag": f"cp{sys.version_info.major}{sys.version_info.minor}",
            "architecture": platform.machine(),
            "requirements": self.requirements_path.read_text(encoding="utf-8"),
            "wheels": [
                {"name": wheel.name, "size_bytes": wheel.stat().st_size,
                 "sha256": self._sha256(wheel)}
                for wheel in wheels
            ],
        }
        manifest_path = self.wheelhouse_dir / "wheelhouse_manifest.json"
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        return OfflineBundleResult(
            wheelhouse_dir=self.wheelhouse_dir,
            manifest_path=manifest_path,
            python_version=manifest["python_version"],
            python_tag=manifest["python_tag"],
            architecture=manifest["architecture"],
            wheel_count=len(wheels),
            total_size_bytes=sum(w.stat().st_size for w in wheels),
        )

    @staticmethod
    def validate(wheelhouse_dir: Path) -> tuple[bool, tuple[str, ...]]:
        root = Path(wheelhouse_dir)
        manifest_path = root / "wheelhouse_manifest.json"
        if not manifest_path.is_file():
            return False, ("wheelhouse_manifest_missing",)
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except Exception:
            return False, ("wheelhouse_manifest_invalid",)

        errors: list[str] = []
        if manifest.get("format") != "inwestor-offline-wheelhouse":
            errors.append("wheelhouse_format_invalid")
        wheels = manifest.get("wheels")
        if not isinstance(wheels, list) or not wheels:
            errors.append("wheelhouse_empty")
        else:
            for entry in wheels:
                path = root / str(entry.get("name", ""))
                if not path.is_file():
                    errors.append(f"wheel_missing:{path.name}")
                elif OfflineDependencyBundle._sha256(path) != entry.get("sha256"):
                    errors.append(f"wheel_checksum:{path.name}")
        return not errors, tuple(errors)

    @staticmethod
    def _sha256(path: Path) -> str:
        digest = hashlib.sha256()
        with Path(path).open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()
