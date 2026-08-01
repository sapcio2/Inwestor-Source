from pathlib import Path
import tempfile
import unittest

from app.services.debian_package_builder import (
    DebianPackageBuilder,
)
from tests.test_debian_package_builder import (
    DebianPackageBuilderTests,
)


class DebianAppDirPackageTests(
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

    def test_structure_contains_no_wheelhouse(
        self,
    ):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            result = DebianPackageBuilder(
                self._appdir(root),
                output_dir=root / "out",
            ).build_structure()

            self.assertFalse(
                (
                    result.package_root
                    / "opt/inwestor/vendor/wheels"
                ).exists()
            )

    def test_postinst_does_not_run_pip(
        self,
    ):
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
                "--no-index",
                postinst,
            )
            self.assertNotIn(
                "--find-links",
                postinst,
            )
            self.assertNotIn(
                "pip",
                postinst,
            )

    def test_wheelhouse_argument_is_ignored_for_compatibility(
        self,
    ):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            result = DebianPackageBuilder(
                self._appdir(root),
                output_dir=root / "out",
                wheelhouse_dir=(
                    root / "unused"
                ),
            ).build_structure()

            self.assertTrue(
                (
                    result.package_root
                    / "opt/inwestor/AppDir/AppRun"
                ).is_file()
            )


if __name__ == "__main__":
    unittest.main()
