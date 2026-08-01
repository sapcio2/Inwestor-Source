from pathlib import Path
import hashlib
import json
import tempfile
import unittest

from app.services.debian_package_builder import (
    DebianPackageBuilder,
)


class DebianPackageBuilderTests(
    unittest.TestCase
):
    def _appdir(
        self,
        root: Path,
    ) -> Path:
        appdir = root / "AppDir"

        files = {
            "AppRun": (
                "#!/bin/sh\nexit 0\n"
            ),
            "inwestor.desktop": (
                "[Desktop Entry]\n"
                "Type=Application\n"
                "Name=Inwestor 4.0 RC1\n"
                "Exec=inwestor\n"
                "Icon=inwestor\n"
            ),
            "inwestor.svg": "<svg/>",
            "usr/bin/inwestor": (
                "#!/bin/sh\nexit 0\n"
            ),
            "usr/bin/python3": (
                "#!/bin/sh\nexit 0\n"
            ),
            "usr/lib/inwestor/"
            "application/main.py": (
                "print('ok')\n"
            ),
            "usr/lib/inwestor/application/"
            "release_info.json": json.dumps(
                {
                    "format": "inwestor-release",
                    "format_version": 1,
                    "version": "4.0 RC1",
                }
            ),
            "usr/lib/inwestor/"
            "embedded_python_info.json": "{}",
            "usr/lib/inwestor/"
            "native_tk_runtime.json": "{}",
            "usr/lib/libtk8.6.so": "tk",
            "usr/lib/libtcl8.6.so": "tcl",
        }

        for relative, content in files.items():
            path = appdir / relative
            path.parent.mkdir(
                parents=True,
                exist_ok=True,
            )
            path.write_text(
                content,
                encoding="utf-8",
            )

        for relative in (
            "AppRun",
            "usr/bin/inwestor",
            "usr/bin/python3",
        ):
            (
                appdir / relative
            ).chmod(0o755)

        return appdir

    def test_build_creates_appdir_layout(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            result = DebianPackageBuilder(
                self._appdir(root),
                output_dir=root / "out",
            ).build_structure()

            package = result.package_root

            self.assertTrue(
                (
                    package
                    / "opt/inwestor/AppDir/AppRun"
                ).is_file()
            )
            self.assertTrue(
                (
                    package
                    / "opt/inwestor/AppDir/"
                    "usr/bin/python3"
                ).is_file()
            )
            self.assertTrue(
                (
                    package
                    / "usr/bin/inwestor"
                ).is_file()
            )

    def test_control_has_no_python_runtime_deps(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            result = DebianPackageBuilder(
                self._appdir(root),
                output_dir=root / "out",
            ).build_structure()

            control = (
                result.package_root
                / "DEBIAN/control"
            ).read_text(
                encoding="utf-8"
            )

            self.assertIn(
                "Package: inwestor",
                control,
            )
            self.assertIn(
                "Architecture: amd64",
                control,
            )

            for token in (
                "python3-venv",
                "python3-tk",
                "python3-pip",
            ):
                self.assertNotIn(
                    token,
                    control,
                )

    def test_launcher_executes_apprun(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            result = DebianPackageBuilder(
                self._appdir(root),
                output_dir=root / "out",
            ).build_structure()

            launcher = (
                result.package_root
                / "usr/bin/inwestor"
            ).read_text(
                encoding="utf-8"
            )

            self.assertIn(
                "/opt/inwestor/AppDir/AppRun",
                launcher,
            )

    def test_postinst_has_no_venv_or_pip(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            result = DebianPackageBuilder(
                self._appdir(root),
                output_dir=root / "out",
            ).build_structure()

            postinst = (
                result.package_root
                / "DEBIAN/postinst"
            ).read_text(
                encoding="utf-8"
            )

            self.assertNotIn(
                "python3 -m venv",
                postinst,
            )
            self.assertNotIn(
                "pip install",
                postinst,
            )
            self.assertNotIn(
                "/opt/inwestor/.venv",
                postinst,
            )

    def test_md5sums_match_apprun(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            result = DebianPackageBuilder(
                self._appdir(root),
                output_dir=root / "out",
            ).build_structure()

            package = result.package_root
            lines = (
                package / "DEBIAN/md5sums"
            ).read_text(
                encoding="utf-8"
            ).splitlines()

            entry = next(
                line
                for line in lines
                if line.endswith(
                    "opt/inwestor/AppDir/AppRun"
                )
            )
            digest, relative = (
                entry.split(None, 1)
            )

            expected = hashlib.md5(
                (
                    package / relative
                ).read_bytes()
            ).hexdigest()

            self.assertEqual(
                digest,
                expected,
            )

    def test_invalid_appdir_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            appdir = root / "AppDir"
            appdir.mkdir()

            with self.assertRaises(
                FileNotFoundError
            ):
                DebianPackageBuilder(
                    appdir,
                    output_dir=root / "out",
                ).build_structure()


if __name__ == "__main__":
    unittest.main()
