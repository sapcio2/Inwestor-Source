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
    def _release(
        self,
        root: Path,
    ) -> Path:
        release = root / "release"
        (release / "app").mkdir(
            parents=True
        )
        (release / "desktop").mkdir()

        files = {
            "main.py": "print('ok')\n",
            "requirements.txt": "",
            "start_release.sh": "#!/bin/sh\n",
            "desktop/inwestor.svg": "<svg/>",
            "desktop/inwestor.desktop.in": (
                "[Desktop Entry]\n"
                "Type=Application\n"
                "Name=@NAME@\n"
                "Exec=@EXEC@\n"
                "Icon=@ICON@\n"
            ),
            "README.md": "test\n",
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

    def test_build_creates_required_layout(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            result = DebianPackageBuilder(
                self._release(root),
                output_dir=root / "out",
            ).build_structure()

            package = result.package_root

            self.assertTrue(
                (
                    package / "DEBIAN/control"
                ).is_file()
            )
            self.assertTrue(
                (
                    package / "usr/bin/inwestor"
                ).is_file()
            )
            self.assertTrue(
                (
                    package
                    / "usr/share/applications/"
                    "inwestor.desktop"
                ).is_file()
            )
            self.assertTrue(
                (
                    package
                    / "opt/inwestor/main.py"
                ).is_file()
            )

    def test_control_contains_core_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            result = DebianPackageBuilder(
                self._release(root),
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
                "Version: 4.0.rc1",
                control,
            )
            self.assertIn(
                "Architecture: amd64",
                control,
            )
            self.assertIn(
                "python3-venv",
                control,
            )

    def test_md5sums_match_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            result = DebianPackageBuilder(
                self._release(root),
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
                    "opt/inwestor/main.py"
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

    def test_maintainer_scripts_are_executable(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            result = DebianPackageBuilder(
                self._release(root),
                output_dir=root / "out",
            ).build_structure()

            for name in (
                "postinst",
                "prerm",
                "postrm",
            ):
                path = (
                    result.package_root
                    / "DEBIAN"
                    / name
                )
                self.assertTrue(
                    path.stat().st_mode
                    & 0o111
                )

    def test_invalid_release_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            release = root / "release"
            release.mkdir()

            with self.assertRaises(
                ValueError
            ):
                DebianPackageBuilder(
                    release,
                    output_dir=root / "out",
                ).build_structure()


if __name__ == "__main__":
    unittest.main()
