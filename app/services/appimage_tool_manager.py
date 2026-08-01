from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import hashlib
import os
import platform
import shutil
import tempfile
import urllib.request


@dataclass(frozen=True, slots=True)
class AppImageToolInfo:
    path: Path
    architecture: str
    source_url: str | None
    sha256: str


class AppImageToolManager:
    BASE_URL = (
        "https://github.com/AppImage/appimagetool/"
        "releases/latest/download"
    )

    ASSET_NAMES = {
        "x86_64": "appimagetool-x86_64.AppImage",
        "aarch64": "appimagetool-aarch64.AppImage",
    }

    def __init__(
        self,
        *,
        cache_dir: Path | None = None,
        architecture: str | None = None,
        source_url: str | None = None,
        timeout_seconds: float = 120.0,
    ) -> None:
        self.architecture = (
            architecture or self.detect_architecture()
        )
        self.cache_dir = Path(
            cache_dir
            or (
                Path.home()
                / ".cache/inwestor/appimage-tools"
            )
        ).expanduser().resolve()
        self.source_url = (
            source_url
            or self.default_url(
                self.architecture
            )
        )
        self.timeout_seconds = timeout_seconds

    @classmethod
    def detect_architecture(cls) -> str:
        machine = platform.machine().lower()

        architecture = {
            "amd64": "x86_64",
            "x86_64": "x86_64",
            "arm64": "aarch64",
            "aarch64": "aarch64",
        }.get(machine)

        if architecture is None:
            raise ValueError(
                "Nieobsługiwana architektura "
                f"appimagetool: {machine}"
            )

        return architecture

    @classmethod
    def default_url(
        cls,
        architecture: str,
    ) -> str:
        try:
            asset = cls.ASSET_NAMES[
                architecture
            ]
        except KeyError as exc:
            raise ValueError(
                "Brak oficjalnego appimagetool "
                f"dla architektury: {architecture}"
            ) from exc

        return f"{cls.BASE_URL}/{asset}"

    @property
    def cached_path(self) -> Path:
        asset = self.ASSET_NAMES[
            self.architecture
        ]
        return self.cache_dir / asset

    def discover(self) -> Path | None:
        command = shutil.which(
            "appimagetool"
        )

        if command:
            path = Path(command).resolve()

            if self._usable(path):
                return path

        candidates = (
            self.cached_path,
            Path.home()
            / ".local/bin/appimagetool",
            Path.home()
            / "bin/appimagetool",
            Path(
                "/usr/local/bin/appimagetool"
            ),
        )

        for path in candidates:
            resolved = path.expanduser()

            if self._usable(resolved):
                return resolved.resolve()

        return None

    def ensure(
        self,
        *,
        force_download: bool = False,
    ) -> AppImageToolInfo:
        if not force_download:
            existing = self.discover()

            if existing is not None:
                return AppImageToolInfo(
                    path=existing,
                    architecture=self.architecture,
                    source_url=None,
                    sha256=self.sha256(existing),
                )

        path = self.download()
        return AppImageToolInfo(
            path=path,
            architecture=self.architecture,
            source_url=self.source_url,
            sha256=self.sha256(path),
        )

    def download(self) -> Path:
        self.cache_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

        destination = self.cached_path

        with tempfile.NamedTemporaryFile(
            dir=self.cache_dir,
            prefix=".appimagetool-",
            delete=False,
        ) as handle:
            temporary = Path(handle.name)

        request = urllib.request.Request(
            self.source_url,
            headers={
                "User-Agent": (
                    "Inwestor-4-AppImage-Builder"
                )
            },
        )

        try:
            with urllib.request.urlopen(
                request,
                timeout=self.timeout_seconds,
            ) as response:
                status = getattr(
                    response,
                    "status",
                    200,
                )

                if status < 200 or status >= 300:
                    raise RuntimeError(
                        "Pobieranie appimagetool "
                        f"zwróciło HTTP {status}."
                    )

                with temporary.open("wb") as output:
                    shutil.copyfileobj(
                        response,
                        output,
                    )

            if temporary.stat().st_size < 100_000:
                raise RuntimeError(
                    "Pobrany appimagetool jest "
                    "podejrzanie mały."
                )

            temporary.chmod(0o755)
            os.replace(
                temporary,
                destination,
            )
            destination.chmod(0o755)
            return destination.resolve()
        except Exception:
            temporary.unlink(
                missing_ok=True
            )
            raise

    @staticmethod
    def sha256(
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

    @staticmethod
    def _usable(
        path: Path,
    ) -> bool:
        return (
            path.is_file()
            and os.access(path, os.X_OK)
        )
