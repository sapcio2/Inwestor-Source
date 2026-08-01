from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
import hashlib
import json
import shutil
import subprocess
from typing import Any


@dataclass(frozen=True, slots=True)
class DebianPackageResult:
    package_name: str
    version: str
    display_version: str
    architecture: str
    package_root: Path
    installed_size_kib: int
    file_count: int

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["package_root"] = str(
            self.package_root
        )
        return data


@dataclass(frozen=True, slots=True)
class DebianBuildResult:
    package: DebianPackageResult
    deb_path: Path
    sha256_path: Path
    sha256: str
    archive_size_bytes: int
    info_output: str
    contents_output: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "package": self.package.to_dict(),
            "deb_path": str(self.deb_path),
            "sha256_path": str(self.sha256_path),
            "sha256": self.sha256,
            "archive_size_bytes": (
                self.archive_size_bytes
            ),
            "info_output": self.info_output,
            "contents_output": self.contents_output,
        }


class DebianPackageBuilder:
    PACKAGE_NAME = "inwestor"
    MAINTAINER = "Inwestor Project"
    SECTION = "office"
    PRIORITY = "optional"
    DEPENDS = (
        "python3 (>= 3.13), "
        "python3 (<< 3.14), "
        "python3-venv, "
        "python3-tk, "
        "python3-pip, "
        "desktop-file-utils, "
        "hicolor-icon-theme"
    )

    def __init__(
        self,
        release_dir: Path,
        *,
        output_dir: Path,
        architecture: str = "amd64",
        wheelhouse_dir: Path | None = None,
    ) -> None:
        self.release_dir = Path(
            release_dir
        ).resolve()
        self.output_dir = Path(
            output_dir
        ).resolve()
        self.architecture = architecture
        self.wheelhouse_dir = (
            Path(wheelhouse_dir).resolve()
            if wheelhouse_dir is not None
            else None
        )

    def build_structure(
        self,
        *,
        require_offline: bool = False,
    ) -> DebianPackageResult:
        info = self._load_release_info()
        display_version = str(info["version"])
        version = self._debian_version(
            display_version
        )

        package_root = (
            self.output_dir
            / (
                f"{self.PACKAGE_NAME}_"
                f"{version}_{self.architecture}"
            )
        )

        if package_root.exists():
            shutil.rmtree(package_root)

        debian_dir = package_root / "DEBIAN"
        app_dir = package_root / "opt/inwestor"
        bin_dir = package_root / "usr/bin"
        applications_dir = (
            package_root
            / "usr/share/applications"
        )
        icons_dir = (
            package_root
            / "usr/share/icons/hicolor/"
            "scalable/apps"
        )
        doc_dir = (
            package_root
            / "usr/share/doc/inwestor"
        )

        for directory in (
            debian_dir,
            app_dir,
            bin_dir,
            applications_dir,
            icons_dir,
            doc_dir,
        ):
            directory.mkdir(
                parents=True,
                exist_ok=True,
            )

        self._copy_release(app_dir)
        if self.wheelhouse_dir is not None:
            self._copy_offline_wheelhouse(
                app_dir
            )
        elif require_offline:
            raise FileNotFoundError(
                "Nie wskazano wheelhouse. "
                "Uruchom build_offline_dependencies.sh."
            )
        self._write_launcher(bin_dir)
        self._write_desktop_entry(
            applications_dir,
            display_version=display_version,
        )
        self._copy_icon(icons_dir)
        self._copy_documentation(doc_dir)
        self._write_maintainer_scripts(
            debian_dir
        )
        self._write_md5sums(
            package_root,
            debian_dir,
        )

        installed_size = self._installed_size_kib(
            package_root
        )
        self._write_control(
            debian_dir,
            version=version,
            installed_size_kib=(
                installed_size
            ),
        )

        file_count = sum(
            1
            for path in package_root.rglob("*")
            if path.is_file()
        )

        return DebianPackageResult(
            package_name=self.PACKAGE_NAME,
            version=version,
            display_version=display_version,
            architecture=self.architecture,
            package_root=package_root,
            installed_size_kib=installed_size,
            file_count=file_count,
        )

    def build_deb(
        self,
    ) -> DebianBuildResult:
        package = self.build_structure(
            require_offline=True
        )
        dpkg_deb = shutil.which("dpkg-deb")

        if dpkg_deb is None:
            raise RuntimeError(
                "Brak narzędzia dpkg-deb."
            )

        safe_display_version = (
            package.display_version.strip()
            .replace(" ", "_")
            .replace("/", "-")
        )
        deb_path = (
            self.output_dir.parent
            / (
                "Inwestor_4_"
                f"{safe_display_version}_"
                f"{package.architecture}.deb"
            )
        )

        if deb_path.exists():
            deb_path.unlink()

        subprocess.run(
            [
                dpkg_deb,
                "--build",
                "--root-owner-group",
                str(package.package_root),
                str(deb_path),
            ],
            check=True,
            capture_output=True,
            text=True,
        )

        if not deb_path.is_file():
            raise RuntimeError(
                "dpkg-deb nie utworzył pakietu."
            )

        info_output = subprocess.check_output(
            [
                dpkg_deb,
                "--info",
                str(deb_path),
            ],
            text=True,
        )
        contents_output = subprocess.check_output(
            [
                dpkg_deb,
                "--contents",
                str(deb_path),
            ],
            text=True,
        )

        self._validate_built_package(
            package,
            info_output=info_output,
            contents_output=contents_output,
        )

        digest = self._sha256(deb_path)
        sha256_path = deb_path.with_suffix(
            deb_path.suffix + ".sha256"
        )
        sha256_path.write_text(
            f"{digest}  {deb_path.name}\n",
            encoding="utf-8",
        )

        return DebianBuildResult(
            package=package,
            deb_path=deb_path,
            sha256_path=sha256_path,
            sha256=digest,
            archive_size_bytes=(
                deb_path.stat().st_size
            ),
            info_output=info_output,
            contents_output=contents_output,
        )

    def _load_release_info(
        self,
    ) -> dict[str, Any]:
        if not self.release_dir.is_dir():
            raise FileNotFoundError(
                "Brak katalogu wydania: "
                f"{self.release_dir}"
            )

        info_path = (
            self.release_dir
            / "release_info.json"
        )

        try:
            info = json.loads(
                info_path.read_text(
                    encoding="utf-8"
                )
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

        for required in (
            "app",
            "main.py",
            "requirements.txt",
            "start_release.sh",
            "desktop/inwestor.desktop.in",
            "desktop/inwestor.svg",
        ):
            if not (
                self.release_dir / required
            ).exists():
                raise FileNotFoundError(
                    "Niekompletne wydanie. Brak: "
                    f"{required}"
                )

        return info

    def _copy_release(
        self,
        destination: Path,
    ) -> None:
        for item in self.release_dir.iterdir():
            target = destination / item.name

            if item.is_dir():
                shutil.copytree(
                    item,
                    target,
                    ignore=shutil.ignore_patterns(
                        "__pycache__",
                        "*.pyc",
                        "*.pyo",
                        ".venv",
                    ),
                )
            else:
                shutil.copy2(
                    item,
                    target,
                )

        for script_name in (
            "start_release.sh",
            "install_release.sh",
            "migrate_from_2.0.sh",
        ):
            script = destination / script_name
            if script.exists():
                script.chmod(0o755)

    def _copy_offline_wheelhouse(self, app_dir: Path) -> None:
        if self.wheelhouse_dir is None:
            raise FileNotFoundError(
                "Nie wskazano wheelhouse. Uruchom build_offline_dependencies.sh."
            )
        from app.services.offline_dependency_bundle import OfflineDependencyBundle
        ok, errors = OfflineDependencyBundle.validate(self.wheelhouse_dir)
        if not ok:
            raise ValueError("Nieprawidłowy wheelhouse: " + ", ".join(errors))
        shutil.copytree(self.wheelhouse_dir, app_dir / "vendor/wheels")

    @staticmethod
    def _write_launcher(
        bin_dir: Path,
    ) -> None:
        launcher = bin_dir / "inwestor"
        launcher.write_text(
            "#!/usr/bin/env bash\n"
            "set -euo pipefail\n"
            'exec "/opt/inwestor/'
            'start_release.sh" "$@"\n',
            encoding="utf-8",
        )
        launcher.chmod(0o755)

    def _write_desktop_entry(
        self,
        applications_dir: Path,
        *,
        display_version: str,
    ) -> None:
        template = (
            self.release_dir
            / "desktop"
            / "inwestor.desktop.in"
        ).read_text(
            encoding="utf-8"
        )

        desktop = (
            template.replace(
                "@NAME@",
                f"Inwestor {display_version}",
            )
            .replace(
                "@EXEC@",
                "/usr/bin/inwestor",
            )
            .replace(
                "@ICON@",
                "inwestor",
            )
        )

        if "@" in desktop:
            raise ValueError(
                "Niepodstawione znaczniki "
                "w pliku desktop."
            )

        path = (
            applications_dir
            / "inwestor.desktop"
        )
        path.write_text(
            desktop,
            encoding="utf-8",
        )
        path.chmod(0o644)

    def _copy_icon(
        self,
        icons_dir: Path,
    ) -> None:
        destination = (
            icons_dir / "inwestor.svg"
        )
        shutil.copy2(
            self.release_dir
            / "desktop"
            / "inwestor.svg",
            destination,
        )
        destination.chmod(0o644)

    def _copy_documentation(
        self,
        doc_dir: Path,
    ) -> None:
        readme = self.release_dir / "README.md"

        if readme.exists():
            shutil.copy2(
                readme,
                doc_dir / "README.md",
            )

    def _write_control(
        self,
        debian_dir: Path,
        *,
        version: str,
        installed_size_kib: int,
    ) -> None:
        control = (
            f"Package: {self.PACKAGE_NAME}\n"
            f"Version: {version}\n"
            f"Section: {self.SECTION}\n"
            f"Priority: {self.PRIORITY}\n"
            f"Architecture: {self.architecture}\n"
            f"Depends: {self.DEPENDS}\n"
            f"Installed-Size: "
            f"{installed_size_kib}\n"
            f"Maintainer: {self.MAINTAINER}\n"
            "Description: Inwestor 4.0\n"
            " Aplikacja do zarządzania "
            "portfelem inwestycyjnym.\n"
        )

        path = debian_dir / "control"
        path.write_text(
            control,
            encoding="utf-8",
        )
        path.chmod(0o644)

    @staticmethod
    def _write_maintainer_scripts(
        debian_dir: Path,
    ) -> None:
        scripts = {
            "postinst": (
                "#!/bin/sh\n"
                "set -e\n"
                "if [ ! -x /opt/inwestor/.venv/bin/python ]; then\n"
                "  python3 -m venv /opt/inwestor/.venv\n"
                "fi\n"
                "/opt/inwestor/.venv/bin/python "
                "-m pip install --no-index "
                "--find-links /opt/inwestor/vendor/wheels "
                "-r /opt/inwestor/requirements.txt\n"
                "if command -v update-desktop-database "
                ">/dev/null 2>&1; then\n"
                "  update-desktop-database "
                "/usr/share/applications || true\n"
                "fi\n"
                "if command -v gtk-update-icon-cache "
                ">/dev/null 2>&1; then\n"
                "  gtk-update-icon-cache -f -t "
                "/usr/share/icons/hicolor || true\n"
                "fi\n"
                "exit 0\n"
            ),
            "prerm": (
                "#!/bin/sh\n"
                "set -e\n"
                "exit 0\n"
            ),
            "postrm": (
                "#!/bin/sh\n"
                "set -e\n"
                "if command -v update-desktop-database "
                ">/dev/null 2>&1; then\n"
                "  update-desktop-database "
                "/usr/share/applications || true\n"
                "fi\n"
                "if command -v gtk-update-icon-cache "
                ">/dev/null 2>&1; then\n"
                "  gtk-update-icon-cache -f -t "
                "/usr/share/icons/hicolor || true\n"
                "fi\n"
                "exit 0\n"
            ),
        }

        for name, content in scripts.items():
            path = debian_dir / name
            path.write_text(
                content,
                encoding="utf-8",
            )
            path.chmod(0o755)

    @staticmethod
    def _write_md5sums(
        package_root: Path,
        debian_dir: Path,
    ) -> None:
        lines: list[str] = []

        for path in sorted(
            package_root.rglob("*")
        ):
            if (
                not path.is_file()
                or debian_dir in path.parents
            ):
                continue

            digest = hashlib.md5(
                path.read_bytes()
            ).hexdigest()
            relative = path.relative_to(
                package_root
            )
            lines.append(
                f"{digest}  {relative.as_posix()}"
            )

        (debian_dir / "md5sums").write_text(
            "\n".join(lines) + "\n",
            encoding="utf-8",
        )

    def _validate_built_package(
        self,
        package: DebianPackageResult,
        *,
        info_output: str,
        contents_output: str,
    ) -> None:
        expected_info = (
            f" Package: {self.PACKAGE_NAME}"
        )
        if expected_info not in info_output:
            raise RuntimeError(
                "Pakiet ma nieprawidłową nazwę."
            )

        if (
            f" Version: {package.version}"
            not in info_output
        ):
            raise RuntimeError(
                "Pakiet ma nieprawidłową wersję."
            )

        required_contents = (
            "./opt/inwestor/main.py",
            "./usr/bin/inwestor",
            "./usr/share/applications/"
            "inwestor.desktop",
            "./usr/share/icons/hicolor/"
            "scalable/apps/inwestor.svg",
        )

        for required in required_contents:
            if required not in contents_output:
                raise RuntimeError(
                    "Brak pliku w pakiecie: "
                    f"{required}"
                )

    @staticmethod
    def _installed_size_kib(
        package_root: Path,
    ) -> int:
        total = sum(
            path.stat().st_size
            for path in package_root.rglob("*")
            if path.is_file()
        )
        return max(
            1,
            (total + 1023) // 1024,
        )

    @staticmethod
    def _debian_version(
        version: str,
    ) -> str:
        normalized = (
            version.strip()
            .lower()
            .replace(" ", ".")
            .replace("_", ".")
        )
        return "".join(
            character
            for character in normalized
            if (
                character.isalnum()
                or character in ".+~"
            )
        )

    @staticmethod
    def _sha256(path: Path) -> str:
        digest = hashlib.sha256()

        with path.open("rb") as stream:
            for chunk in iter(
                lambda: stream.read(
                    1024 * 1024
                ),
                b"",
            ):
                digest.update(chunk)

        return digest.hexdigest()
