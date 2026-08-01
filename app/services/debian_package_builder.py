from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
import hashlib
import json
import os
import shutil
import stat
from typing import Any


@dataclass(frozen=True, slots=True)
class DebianPackageResult:
    package_name: str
    version: str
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


class DebianPackageBuilder:
    PACKAGE_NAME = "inwestor"
    MAINTAINER = "Inwestor Project"
    SECTION = "office"
    PRIORITY = "optional"
    DEPENDS = (
        "python3 (>= 3.11), "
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
    ) -> None:
        self.release_dir = Path(
            release_dir
        ).resolve()
        self.output_dir = Path(
            output_dir
        ).resolve()
        self.architecture = architecture

    def build_structure(
        self,
    ) -> DebianPackageResult:
        info = self._load_release_info()
        version = self._debian_version(
            str(info["version"])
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
        self._write_launcher(bin_dir)
        self._write_desktop_entry(
            applications_dir,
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
            architecture=self.architecture,
            package_root=package_root,
            installed_size_kib=installed_size,
            file_count=file_count,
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
                "Inwestor 4.0 RC1",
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
                "if command -v "
                "update-desktop-database "
                ">/dev/null 2>&1; then\n"
                "  update-desktop-database "
                "/usr/share/applications "
                "|| true\n"
                "fi\n"
                "if command -v "
                "gtk-update-icon-cache "
                ">/dev/null 2>&1; then\n"
                "  gtk-update-icon-cache "
                "-f -t /usr/share/icons/hicolor "
                "|| true\n"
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
                "if command -v "
                "update-desktop-database "
                ">/dev/null 2>&1; then\n"
                "  update-desktop-database "
                "/usr/share/applications "
                "|| true\n"
                "fi\n"
                "if command -v "
                "gtk-update-icon-cache "
                ">/dev/null 2>&1; then\n"
                "  gtk-update-icon-cache "
                "-f -t /usr/share/icons/hicolor "
                "|| true\n"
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
