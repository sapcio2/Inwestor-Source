from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
from typing import Any

from app.services.systemd_backend_service import (
    SystemdBackendServiceConfig,
    render_systemd_backend_service,
)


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
    """Buduje pakiet .deb z gotowego, zwalidowanego AppDir."""

    PACKAGE_NAME = "inwestor"
    MAINTAINER = "Inwestor Project"
    SECTION = "office"
    PRIORITY = "optional"
    DEPENDS = (
        "desktop-file-utils, "
        "hicolor-icon-theme, "
        "passwd"
    )

    REQUIRED_APPDIR_ITEMS = (
        "AppRun",
        "inwestor.desktop",
        "inwestor.svg",
        "usr/bin/inwestor",
        "usr/bin/python3",
        "usr/lib/inwestor/application/main.py",
        "usr/lib/inwestor/application/release_info.json",
        "usr/lib/inwestor/embedded_python_info.json",
        "usr/lib/inwestor/native_tk_runtime.json",
        "usr/lib/libtk8.6.so",
        "usr/lib/libtcl8.6.so",
    )

    def __init__(
        self,
        appdir_path: Path,
        *,
        output_dir: Path,
        architecture: str = "amd64",
        wheelhouse_dir: Path | None = None,
    ) -> None:
        self.appdir_path = Path(
            appdir_path
        ).resolve()
        self.output_dir = Path(
            output_dir
        ).resolve()
        self.architecture = architecture

        # Zachowane wyłącznie dla zgodności starszych wywołań.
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
        del require_offline

        info = self._load_appdir_info()
        display_version = str(
            info["version"]
        )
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
        install_root = (
            package_root
            / "opt/inwestor/AppDir"
        )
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
        systemd_dir = package_root / "lib/systemd/system"

        for directory in (
            debian_dir,
            install_root.parent,
            bin_dir,
            applications_dir,
            icons_dir,
            doc_dir,
            systemd_dir,
        ):
            directory.mkdir(
                parents=True,
                exist_ok=True,
            )

        self._copy_appdir(
            install_root
        )
        self._write_launcher(
            bin_dir
        )
        self._copy_desktop_entry(
            install_root,
            applications_dir,
        )
        self._copy_icon(
            install_root,
            icons_dir,
        )
        self._write_documentation(
            doc_dir,
            display_version=display_version,
        )
        self._write_systemd_service(systemd_dir)
        self._write_maintainer_scripts(
            debian_dir
        )
        self._write_md5sums(
            package_root,
            debian_dir,
        )

        installed_size = (
            self._installed_size_kib(
                package_root
            )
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

        result = DebianPackageResult(
            package_name=self.PACKAGE_NAME,
            version=version,
            display_version=display_version,
            architecture=self.architecture,
            package_root=package_root,
            installed_size_kib=installed_size,
            file_count=file_count,
        )

        self._validate_structure(result)
        return result

    def build_deb(
        self,
    ) -> DebianBuildResult:
        package = self.build_structure()
        dpkg_deb = shutil.which(
            "dpkg-deb"
        )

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
                "Inwestor_5_"
                f"{safe_display_version}_"
                f"{package.architecture}.deb"
            )
        )

        deb_path.unlink(
            missing_ok=True
        )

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
            info_output=info_output,
            contents_output=contents_output,
        )

        digest = self._sha256(
            deb_path
        )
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

    def _load_appdir_info(
        self,
    ) -> dict[str, Any]:
        if not self.appdir_path.is_dir():
            raise FileNotFoundError(
                "Brak AppDir: "
                f"{self.appdir_path}"
            )

        missing = [
            relative
            for relative
            in self.REQUIRED_APPDIR_ITEMS
            if not (
                self.appdir_path / relative
            ).is_file()
        ]

        if missing:
            raise FileNotFoundError(
                "Niekompletny AppDir. Brak: "
                + ", ".join(missing)
            )

        for relative in (
            "AppRun",
            "usr/bin/inwestor",
            "usr/bin/python3",
        ):
            path = (
                self.appdir_path / relative
            )

            if not os.access(
                path,
                os.X_OK,
            ):
                raise ValueError(
                    "Plik AppDir nie jest "
                    f"wykonywalny: {relative}"
                )

        info_path = (
            self.appdir_path
            / "usr/lib/inwestor/application/"
            "release_info.json"
        )

        try:
            info = json.loads(
                info_path.read_text(
                    encoding="utf-8"
                )
            )
        except Exception as exc:
            raise ValueError(
                "Nieprawidłowy release_info.json "
                "w AppDir."
            ) from exc

        if (
            info.get("format")
            != "inwestor-release"
        ):
            raise ValueError(
                "Nieprawidłowy format wydania "
                "w AppDir."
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
            raise ValueError(
                "AppDir zawiera artefakty cache."
            )

        return info

    def _copy_appdir(
        self,
        destination: Path,
    ) -> None:
        shutil.copytree(
            self.appdir_path,
            destination,
            symlinks=True,
        )

        for relative in (
            "AppRun",
            "usr/bin/inwestor",
            "usr/bin/python3",
        ):
            (
                destination / relative
            ).chmod(0o755)

    @staticmethod
    def _write_launcher(
        bin_dir: Path,
    ) -> None:
        launcher = (
            bin_dir / "inwestor"
        )
        launcher.write_text(
            "#!/bin/sh\n"
            "set -eu\n"
            "exec /opt/inwestor/"
            "AppDir/AppRun \"$@\"\n",
            encoding="utf-8",
        )
        launcher.chmod(0o755)

    @staticmethod
    def _copy_desktop_entry(
        install_root: Path,
        applications_dir: Path,
    ) -> None:
        source = (
            install_root
            / "inwestor.desktop"
        )
        destination = (
            applications_dir
            / "inwestor.desktop"
        )
        text = source.read_text(
            encoding="utf-8"
        )

        text = text.replace(
            "Exec=inwestor",
            "Exec=/usr/bin/inwestor",
        )

        destination.write_text(
            text,
            encoding="utf-8",
        )
        destination.chmod(0o644)

    @staticmethod
    def _copy_icon(
        install_root: Path,
        icons_dir: Path,
    ) -> None:
        destination = (
            icons_dir / "inwestor.svg"
        )
        shutil.copy2(
            install_root
            / "inwestor.svg",
            destination,
        )
        destination.chmod(0o644)

    @staticmethod
    def _write_documentation(
        doc_dir: Path,
        *,
        display_version: str,
    ) -> None:
        readme = doc_dir / "README.Debian"
        readme.write_text(
            "Inwestor 5.0\n"
            "============\n\n"
            "Pakiet zawiera kompletny AppDir "
            "z osadzonym Pythonem i Tcl/Tk.\n"
            "Nie tworzy środowiska venv i nie "
            "uruchamia pip podczas instalacji.\n\n"
            f"Wersja: {display_version}\n",
            encoding="utf-8",
        )

    @staticmethod
    def _write_systemd_service(systemd_dir: Path) -> None:
        path = systemd_dir / "inwestor-backend.service"
        path.write_text(
            render_systemd_backend_service(SystemdBackendServiceConfig()),
            encoding="utf-8",
        )
        path.chmod(0o644)

    @classmethod
    def _write_maintainer_scripts(
        cls,
        debian_dir: Path,
    ) -> None:
        scripts = {
            "postinst": (
                "#!/bin/sh\n"
                "set -e\n"
                "chmod 0755 "
                "/opt/inwestor/AppDir/AppRun "
                "/opt/inwestor/AppDir/usr/bin/inwestor "
                "/opt/inwestor/AppDir/usr/bin/python3 "
                "/usr/bin/inwestor\n"
                "if command -v "
                "update-desktop-database "
                ">/dev/null 2>&1; then\n"
                "  update-desktop-database "
                "/usr/share/applications || true\n"
                "fi\n"
                "if command -v "
                "gtk-update-icon-cache "
                ">/dev/null 2>&1; then\n"
                "  gtk-update-icon-cache -f -t "
                "/usr/share/icons/hicolor || true\n"
                "fi\n"
                "if ! getent group inwestor >/dev/null 2>&1; then\n"
                "  groupadd --system inwestor\n"
                "fi\n"
                "if ! getent passwd inwestor >/dev/null 2>&1; then\n"
                "  useradd --system --gid inwestor "
                "--home-dir /var/lib/inwestor --create-home "
                "--shell /usr/sbin/nologin inwestor\n"
                "fi\n"
                "install -d -o inwestor -g inwestor -m 0750 "
                "/var/lib/inwestor "
                "/var/lib/inwestor/.local "
                "/var/lib/inwestor/.local/share "
                "/var/lib/inwestor/.local/share/inwestor "
                "/var/lib/inwestor/.config "
                "/var/lib/inwestor/.config/inwestor "
                "/var/lib/inwestor/.local/state "
                "/var/lib/inwestor/.local/state/inwestor "
                "/var/lib/inwestor/.local/state/inwestor/logs "
                "/var/lib/inwestor/.cache "
                "/var/lib/inwestor/.cache/inwestor "
                "/var/lib/inwestor/.cache/inwestor/matplotlib\n"
                "if command -v systemctl >/dev/null 2>&1; then\n"
                "  systemctl daemon-reload || true\n"
                "  systemctl enable inwestor-backend.service || true\n"
                "  systemctl restart inwestor-backend.service || true\n"
                "fi\n"
                "exit 0\n"
            ),
            "prerm": (
                "#!/bin/sh\n"
                "set -e\n"
                "if command -v systemctl >/dev/null 2>&1; then\n"
                "  systemctl stop inwestor-backend.service || true\n"
                "  systemctl disable inwestor-backend.service || true\n"
                "fi\n"
                "exit 0\n"
            ),
            "postrm": (
                "#!/bin/sh\n"
                "set -e\n"
                "if command -v "
                "update-desktop-database "
                ">/dev/null 2>&1; then\n"
                "  update-desktop-database "
                "/usr/share/applications || true\n"
                "fi\n"
                "if command -v "
                "gtk-update-icon-cache "
                ">/dev/null 2>&1; then\n"
                "  gtk-update-icon-cache -f -t "
                "/usr/share/icons/hicolor || true\n"
                "fi\n"
                "if command -v systemctl >/dev/null 2>&1; then\n"
                "  systemctl daemon-reload || true\n"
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

    @classmethod
    def _write_control(
        cls,
        debian_dir: Path,
        *,
        version: str,
        installed_size_kib: int,
    ) -> None:
        (debian_dir / "control").write_text(
            f"Package: {cls.PACKAGE_NAME}\n"
            f"Version: {version}\n"
            f"Section: {cls.SECTION}\n"
            f"Priority: {cls.PRIORITY}\n"
            "Architecture: ${Architecture}\n"
            f"Depends: {cls.DEPENDS}\n"
            f"Installed-Size: {installed_size_kib}\n"
            f"Maintainer: {cls.MAINTAINER}\n"
            "Description: Inwestor 5.0\n"
            " Aplikacja do zarządzania "
            "portfelem inwestycyjnym.\n",
            encoding="utf-8",
        )

    def _validate_structure(
        self,
        result: DebianPackageResult,
    ) -> None:
        root = result.package_root
        control = (
            root / "DEBIAN/control"
        ).read_text(encoding="utf-8")
        postinst = (
            root / "DEBIAN/postinst"
        ).read_text(encoding="utf-8")
        launcher = (
            root / "usr/bin/inwestor"
        ).read_text(encoding="utf-8")

        # Podstawiamy architekturę po zapisaniu control.
        control = control.replace(
            "${Architecture}",
            self.architecture,
        )
        (
            root / "DEBIAN/control"
        ).write_text(
            control,
            encoding="utf-8",
        )

        required = (
            root
            / "opt/inwestor/AppDir/AppRun",
            root
            / "opt/inwestor/AppDir/"
            "usr/bin/python3",
            root
            / "opt/inwestor/AppDir/"
            "usr/lib/libtk8.6.so",
            root
            / "opt/inwestor/AppDir/"
            "usr/lib/libtcl8.6.so",
            root
            / "opt/inwestor/AppDir/"
            "usr/lib/inwestor/"
            "native_tk_runtime.json",
            root / "usr/bin/inwestor",
            root
            / "usr/share/applications/"
            "inwestor.desktop",
            root / "lib/systemd/system/inwestor-backend.service",
        )

        missing = [
            str(path)
            for path in required
            if not path.is_file()
        ]

        if missing:
            raise ValueError(
                "Niekompletna struktura .deb. "
                "Brak: "
                + ", ".join(missing)
            )

        if (
            "/opt/inwestor/AppDir/AppRun"
            not in launcher
        ):
            raise ValueError(
                "Launcher .deb nie uruchamia AppRun."
            )

        forbidden_text = (
            control + "\n"
            + postinst
        )

        for token in (
            "python3-venv",
            "python3-tk",
            "python3-pip",
            "python3 -m venv",
            "pip install",
            "/opt/inwestor/.venv",
            "vendor/wheels",
        ):
            if token in forbidden_text:
                raise ValueError(
                    "Stary runtime nadal obecny "
                    f"w .deb: {token}"
                )

    @classmethod
    def _validate_built_package(
        cls,
        *,
        info_output: str,
        contents_output: str,
    ) -> None:
        required = (
            "./opt/inwestor/AppDir/AppRun",
            "./opt/inwestor/AppDir/"
            "usr/bin/python3",
            "./opt/inwestor/AppDir/"
            "usr/lib/libtk8.6.so",
            "./opt/inwestor/AppDir/"
            "usr/lib/libtcl8.6.so",
            "./opt/inwestor/AppDir/"
            "usr/lib/inwestor/"
            "native_tk_runtime.json",
            "./usr/bin/inwestor",
            "./lib/systemd/system/inwestor-backend.service",
        )

        for item in required:
            if item not in contents_output:
                raise ValueError(
                    "Zbudowany .deb nie zawiera: "
                    f"{item}"
                )

        for token in (
            "python3-venv",
            "python3-tk",
            "python3-pip",
        ):
            if token in info_output:
                raise ValueError(
                    "Zbudowany .deb nadal wymaga: "
                    f"{token}"
                )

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

            relative = path.relative_to(
                package_root
            )
            digest = hashlib.md5(
                path.read_bytes()
            ).hexdigest()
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
        return (
            version.strip()
            .lower()
            .replace(" ", ".")
            .replace("_", ".")
            .replace("/", ".")
        )

    @staticmethod
    def _sha256(
        path: Path,
    ) -> str:
        digest = hashlib.sha256()

        with path.open("rb") as handle:
            for chunk in iter(
                lambda: handle.read(
                    1024 * 1024
                ),
                b"",
            ):
                digest.update(chunk)

        return digest.hexdigest()
