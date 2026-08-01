from pathlib import Path
import json
import os
import tempfile
import unittest

from app.services.appdir_builder import (
    AppDirBuilder,
)


class AppDirBuilderTests(unittest.TestCase):
    def _release(self, root: Path) -> Path:
        release = root / "release"
        (release / "app").mkdir(
            parents=True
        )
        (release / "desktop").mkdir()

        files = {
            "main.py": "print('ok')\n",
            "requirements.txt": "",
            "app/__init__.py": "",
            "desktop/inwestor.svg": "<svg/>",
            "desktop/inwestor.desktop.in": (
                "[Desktop Entry]\n"
                "Type=Application\n"
                "Name=@NAME@\n"
                "Exec=@EXEC@\n"
                "Icon=@ICON@\n"
                "Terminal=false\n"
            ),
            "release_info.json": json.dumps(
                {
                    "format": "inwestor-release",
                    "format_version": 1,
                    "version": "4.0 RC1",
                }
            ),
        }

        for relative, content in files.items():
            path = release / relative
            path.parent.mkdir(
                parents=True,
                exist_ok=True,
            )
            path.write_text(
                content,
                encoding="utf-8",
            )

        return release

    def _runtime(self, root: Path) -> tuple[Path, Path]:
        python = root / "python3"
        python.write_bytes(b"python")
        python.chmod(0o755)

        site_packages = root / "site-packages"
        package = site_packages / "sample"
        package.mkdir(parents=True)
        (package / "__init__.py").write_text(
            "",
            encoding="utf-8",
        )

        return python, site_packages

    def test_build_creates_required_structure(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            python, site_packages = (
                self._runtime(root)
            )

            result = AppDirBuilder(
                self._release(root),
                output_dir=root / "dist",
                python_executable=python,
                source_site_packages=site_packages,
            ).build()

            appdir = result.appdir_path

            self.assertTrue(
                (appdir / "AppRun").is_file()
            )
            self.assertTrue(
                (
                    appdir / "usr/bin/inwestor"
                ).is_file()
            )
            self.assertTrue(
                (
                    appdir / "usr/bin/python3"
                ).is_file()
            )
            self.assertTrue(
                (
                    appdir
                    / "usr/lib/inwestor/"
                    "application/main.py"
                ).is_file()
            )

    def test_launchers_are_executable(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            python, site_packages = (
                self._runtime(root)
            )

            result = AppDirBuilder(
                self._release(root),
                output_dir=root / "dist",
                python_executable=python,
                source_site_packages=site_packages,
            ).build()

            for path in (
                result.appdir_path / "AppRun",
                result.appdir_path
                / "usr/bin/inwestor",
                result.appdir_path
                / "usr/bin/python3",
            ):
                self.assertTrue(
                    os.access(path, os.X_OK)
                )

    def test_desktop_uses_appimage_names(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            python, site_packages = (
                self._runtime(root)
            )

            result = AppDirBuilder(
                self._release(root),
                output_dir=root / "dist",
                python_executable=python,
                source_site_packages=site_packages,
            ).build()

            desktop = (
                result.appdir_path
                / "inwestor.desktop"
            ).read_text(encoding="utf-8")

            self.assertIn(
                "Exec=inwestor",
                desktop,
            )
            self.assertIn(
                "Icon=inwestor",
                desktop,
            )
            self.assertNotIn("@", desktop)

    def test_site_packages_are_copied(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            python, site_packages = (
                self._runtime(root)
            )

            result = AppDirBuilder(
                self._release(root),
                output_dir=root / "dist",
                python_executable=python,
                source_site_packages=site_packages,
            ).build()

            self.assertTrue(
                (
                    result.site_packages_path
                    / "sample/__init__.py"
                ).is_file()
            )

    def test_invalid_release_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            python, site_packages = (
                self._runtime(root)
            )
            release = root / "release"
            release.mkdir()

            with self.assertRaises(
                FileNotFoundError
            ):
                AppDirBuilder(
                    release,
                    output_dir=root / "dist",
                    python_executable=python,
                    source_site_packages=site_packages,
                ).build()


if __name__ == "__main__":
    unittest.main()
