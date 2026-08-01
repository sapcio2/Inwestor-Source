from pathlib import Path
import hashlib
import json
import shutil
import tempfile
import unittest

from app.services.debian_package_builder import (
    DebianPackageBuilder,
)


@unittest.skipUnless(
    shutil.which("dpkg-deb"),
    "Brak dpkg-deb",
)
class DebianPackageBuildTests(
    unittest.TestCase
):
    def _wheelhouse(
        self,
        root: Path,
    ) -> Path:
        wheelhouse = root / "wheelhouse"
        wheelhouse.mkdir()

        wheel = (
            wheelhouse
            / "sample-1.0-py3-none-any.whl"
        )
        wheel.write_bytes(b"wheel")

        digest = hashlib.sha256(
            wheel.read_bytes()
        ).hexdigest()

        (
            wheelhouse
            / "wheelhouse_manifest.json"
        ).write_text(
            json.dumps(
                {
                    "format": (
                        "inwestor-offline-wheelhouse"
                    ),
                    "format_version": 1,
                    "python_version": "3.13",
                    "python_tag": "cp313",
                    "architecture": "x86_64",
                    "wheels": [
                        {
                            "name": wheel.name,
                            "size_bytes": (
                                wheel.stat().st_size
                            ),
                            "sha256": digest,
                        }
                    ],
                }
            ),
            encoding="utf-8",
        )

        return wheelhouse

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

    def test_build_creates_real_deb_and_checksum(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            result = DebianPackageBuilder(
                self._release(root),
                output_dir=root / "dist/debian",
                wheelhouse_dir=(
                    self._wheelhouse(root)
                ),
            ).build_deb()

            self.assertTrue(
                result.deb_path.is_file()
            )
            self.assertTrue(
                result.sha256_path.is_file()
            )
            self.assertGreater(
                result.archive_size_bytes,
                0,
            )

    def test_built_deb_contains_required_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            result = DebianPackageBuilder(
                self._release(root),
                output_dir=root / "dist/debian",
                wheelhouse_dir=(
                    self._wheelhouse(root)
                ),
            ).build_deb()

            self.assertIn(
                "./opt/inwestor/main.py",
                result.contents_output,
            )
            self.assertIn(
                "./usr/bin/inwestor",
                result.contents_output,
            )
            self.assertIn(
                " Package: inwestor",
                result.info_output,
            )

    def test_postinst_prepares_runtime(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            structure = DebianPackageBuilder(
                self._release(root),
                output_dir=root / "dist/debian",
                wheelhouse_dir=(
                    self._wheelhouse(root)
                ),
            ).build_structure()

            postinst = (
                structure.package_root
                / "DEBIAN/postinst"
            ).read_text(
                encoding="utf-8"
            )

            self.assertIn(
                "python3 -m venv",
                postinst,
            )
            self.assertIn(
                "--no-index",
                postinst,
            )
            self.assertIn(
                "--find-links",
                postinst,
            )
            self.assertIn(
                "/opt/inwestor/vendor/wheels",
                postinst,
            )
            self.assertNotIn(
                "pip install --upgrade pip",
                postinst,
            )


if __name__ == "__main__":
    unittest.main()
