from pathlib import Path
import shutil
import tempfile
import unittest

from app.services.debian_package_builder import (
    DebianPackageBuilder,
)
from tests.test_debian_package_builder import (
    DebianPackageBuilderTests,
)


@unittest.skipUnless(
    shutil.which("dpkg-deb"),
    "Brak dpkg-deb",
)
class DebianPackageBuildTests(
    unittest.TestCase
):
    def _appdir(
        self,
        root: Path,
    ) -> Path:
        return (
            DebianPackageBuilderTests()
            ._appdir(root)
        )

    def test_build_creates_real_deb_and_checksum(
        self,
    ):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            result = DebianPackageBuilder(
                self._appdir(root),
                output_dir=root / "dist/debian",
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

    def test_built_deb_contains_complete_appdir(
        self,
    ):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            result = DebianPackageBuilder(
                self._appdir(root),
                output_dir=root / "dist/debian",
            ).build_deb()

            required = (
                "./opt/inwestor/AppDir/AppRun",
                "./opt/inwestor/AppDir/"
                "usr/bin/python3",
                "./opt/inwestor/AppDir/"
                "usr/lib/libtk8.6.so",
                "./opt/inwestor/AppDir/"
                "usr/lib/libtcl8.6.so",
                "./usr/bin/inwestor",
            )

            for item in required:
                self.assertIn(
                    item,
                    result.contents_output,
                )

    def test_built_deb_has_no_old_runtime_deps(
        self,
    ):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            result = DebianPackageBuilder(
                self._appdir(root),
                output_dir=root / "dist/debian",
            ).build_deb()

            for token in (
                "python3-venv",
                "python3-tk",
                "python3-pip",
            ):
                self.assertNotIn(
                    token,
                    result.info_output,
                )


if __name__ == "__main__":
    unittest.main()
