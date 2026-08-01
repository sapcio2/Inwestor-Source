from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
import shutil
from typing import Any


@dataclass(frozen=True, slots=True)
class CleanupCandidate:
    path: Path
    kind: str
    size_bytes: int

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["path"] = str(self.path)
        return data


@dataclass(frozen=True, slots=True)
class AppDirCleanupReport:
    appdir_path: Path
    scanned_count: int
    removed_count: int
    removed_size_bytes: int
    candidates: tuple[CleanupCandidate, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "appdir_path": str(self.appdir_path),
            "scanned_count": self.scanned_count,
            "removed_count": self.removed_count,
            "removed_size_bytes": self.removed_size_bytes,
            "candidates": [
                candidate.to_dict()
                for candidate in self.candidates
            ],
        }


class AppDirCleanup:
    DIRECTORY_NAMES = {
        "__pycache__",
        ".pytest_cache",
        ".mypy_cache",
        ".ruff_cache",
        ".cache",
    }

    FILE_SUFFIXES = {
        ".pyc",
        ".pyo",
    }

    def __init__(
        self,
        appdir_path: Path,
    ) -> None:
        self.appdir_path = Path(
            appdir_path
        ).resolve()

    def scan(self) -> tuple[CleanupCandidate, ...]:
        if not self.appdir_path.is_dir():
            raise FileNotFoundError(
                f"Brak AppDir: {self.appdir_path}"
            )

        candidates: list[CleanupCandidate] = []

        for path in self.appdir_path.rglob("*"):
            if self._inside_selected_directory(
                path,
                candidates,
            ):
                continue

            if (
                path.is_dir()
                and path.name in self.DIRECTORY_NAMES
            ):
                candidates.append(
                    CleanupCandidate(
                        path=path,
                        kind="directory",
                        size_bytes=self._directory_size(
                            path
                        ),
                    )
                )
                continue

            if (
                path.is_file()
                and path.suffix in self.FILE_SUFFIXES
            ):
                candidates.append(
                    CleanupCandidate(
                        path=path,
                        kind="file",
                        size_bytes=path.stat().st_size,
                    )
                )

        return tuple(
            sorted(
                candidates,
                key=lambda candidate: (
                    len(candidate.path.parts),
                    str(candidate.path),
                ),
            )
        )

    def cleanup(
        self,
    ) -> AppDirCleanupReport:
        candidates = self.scan()
        removed_count = 0
        removed_size = 0

        for candidate in sorted(
            candidates,
            key=lambda item: len(
                item.path.parts
            ),
            reverse=True,
        ):
            path = candidate.path

            if not path.exists():
                continue

            if candidate.kind == "directory":
                shutil.rmtree(path)
            else:
                path.unlink()

            removed_count += 1
            removed_size += candidate.size_bytes

        remaining = self.scan()

        if remaining:
            raise RuntimeError(
                "Nie udało się całkowicie "
                "wyczyścić AppDir."
            )

        return AppDirCleanupReport(
            appdir_path=self.appdir_path,
            scanned_count=len(candidates),
            removed_count=removed_count,
            removed_size_bytes=removed_size,
            candidates=candidates,
        )

    def validate_clean(self) -> None:
        remaining = self.scan()

        if remaining:
            raise ValueError(
                "AppDir nadal zawiera "
                "artefakty cache."
            )

    @classmethod
    def _inside_selected_directory(
        cls,
        path: Path,
        selected: list[CleanupCandidate],
    ) -> bool:
        for candidate in selected:
            if candidate.kind != "directory":
                continue

            try:
                path.relative_to(candidate.path)
            except ValueError:
                continue

            return True

        return False

    @staticmethod
    def _directory_size(
        path: Path,
    ) -> int:
        return sum(
            item.stat().st_size
            for item in path.rglob("*")
            if item.is_file()
        )
