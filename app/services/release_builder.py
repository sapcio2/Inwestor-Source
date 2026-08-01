from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
import ast
import hashlib
import json
import platform
import shutil
import subprocess
import tarfile
import time
from typing import Any, Iterable

RELEASE_FORMAT = "inwestor-release"
RELEASE_FORMAT_VERSION = 1


@dataclass(frozen=True, slots=True)
class ReleaseBuildResult:
    version: str
    source_commit: str
    built_at: str
    python_version: str
    stage_directory: Path
    archive_path: Path
    sha256_path: Path
    sha256: str
    file_count: int
    archive_size_bytes: int
    duration_seconds: float

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        for key in ("stage_directory", "archive_path", "sha256_path"):
            data[key] = str(data[key])
        return data


class ReleaseBuilder:
    def __init__(self, project_root: Path, *, manifest_path: Path | None = None, dist_directory: Path | None = None) -> None:
        self.project_root = Path(project_root).resolve()
        self.manifest_path = Path(manifest_path).resolve() if manifest_path else self.project_root / "deployment" / "release_manifest.json"
        self.dist_directory = Path(dist_directory).resolve() if dist_directory else self.project_root / "dist"

    def build(self, *, require_clean_repository: bool = True) -> ReleaseBuildResult:
        started = time.monotonic()
        if require_clean_repository:
            self._ensure_clean_repository()
        manifest = self._load_manifest()
        version = self._read_version()
        source_commit = self._source_commit()
        built_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        python_version = platform.python_version()

        stage = self.dist_directory / "Inwestor_4_Release"
        if stage.exists():
            shutil.rmtree(stage)
        self.dist_directory.mkdir(parents=True, exist_ok=True)
        stage.mkdir(parents=True)
        self._copy_release_content(manifest["include"], stage)

        info = {
            "format": RELEASE_FORMAT,
            "format_version": RELEASE_FORMAT_VERSION,
            "version": version,
            "source_commit": source_commit,
            "built_at": built_at,
            "python_version": python_version,
        }
        (stage / "release_info.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
        self._make_scripts_executable(stage)

        safe_version = version.strip().replace(" ", "_").replace("/", "-")
        archive_path = self.dist_directory / f"Inwestor_4_{safe_version}_linux.tar.gz"
        if archive_path.exists():
            archive_path.unlink()
        with tarfile.open(archive_path, "w:gz") as archive:
            archive.add(stage, arcname=stage.name)

        digest = self._sha256(archive_path)
        sha_path = archive_path.with_suffix(archive_path.suffix + ".sha256")
        sha_path.write_text(f"{digest}  {archive_path.name}\n", encoding="utf-8")

        return ReleaseBuildResult(
            version=version,
            source_commit=source_commit,
            built_at=built_at,
            python_version=python_version,
            stage_directory=stage,
            archive_path=archive_path,
            sha256_path=sha_path,
            sha256=digest,
            file_count=sum(1 for path in stage.rglob("*") if path.is_file()),
            archive_size_bytes=archive_path.stat().st_size,
            duration_seconds=round(time.monotonic() - started, 3),
        )

    def _load_manifest(self) -> dict[str, Any]:
        if not self.manifest_path.is_file():
            raise FileNotFoundError(f"Brak manifestu wydania: {self.manifest_path}")
        data = json.loads(self.manifest_path.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or data.get("format") != RELEASE_FORMAT:
            raise ValueError("Nieprawidłowy format manifestu wydania.")
        if data.get("format_version") != RELEASE_FORMAT_VERSION:
            raise ValueError("Nieobsługiwana wersja manifestu wydania.")
        if not isinstance(data.get("include"), list) or not data["include"]:
            raise ValueError("Manifest nie zawiera elementów wydania.")
        return data

    def _read_version(self) -> str:
        tree = ast.parse((self.project_root / "app" / "config.py").read_text(encoding="utf-8"))
        for node in tree.body:
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name) and target.id == "VERSION" and isinstance(node.value, ast.Constant):
                        return str(node.value.value)
        raise ValueError("Nie znaleziono VERSION w app/config.py.")

    def _source_commit(self) -> str:
        try:
            return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.project_root, text=True, stderr=subprocess.DEVNULL).strip()
        except Exception:
            return "unknown"

    def _ensure_clean_repository(self) -> None:
        try:
            output = subprocess.check_output(["git", "status", "--porcelain"], cwd=self.project_root, text=True, stderr=subprocess.DEVNULL)
        except Exception as exc:
            raise RuntimeError("Nie można sprawdzić stanu repozytorium.") from exc
        if output.strip():
            raise RuntimeError("Repozytorium nie jest czyste.")

    def _copy_release_content(self, include: Iterable[str], stage: Path) -> None:
        ignore = shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo", "*.bak", "*.bak_*", "*.tmp")
        for item in include:
            relative = Path(str(item))
            source = (self.project_root / relative).resolve()
            try:
                source.relative_to(self.project_root)
            except ValueError as exc:
                raise ValueError("Manifest wskazuje plik poza katalogiem projektu.") from exc
            if not source.exists():
                raise FileNotFoundError(f"Brak wymaganego elementu wydania: {relative}")
            destination = stage / relative
            if source.is_dir():
                shutil.copytree(source, destination, ignore=ignore)
            else:
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, destination)

    @staticmethod
    def _make_scripts_executable(stage: Path) -> None:
        for name in ("start_release.sh", "install_release.sh", "migrate_from_2.0.sh"):
            path = stage / name
            if path.exists():
                path.chmod(0o755)

    @staticmethod
    def _sha256(path: Path) -> str:
        digest = hashlib.sha256()
        with Path(path).open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()
