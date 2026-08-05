from pathlib import Path
import unittest

from app.services.appdir_cleanup import AppDirCleanup
from app.services.appimage_builder import AppImageBuilder


class AppDirCleanupIntegrationTests(unittest.TestCase):
    """Integration checks for an existing local AppDir artifact.

    Other integration tests may execute the embedded Python runtime and create
    ``__pycache__`` directories inside ``dist/Inwestor_4.AppDir``.  Therefore
    these checks must normalize the shared artifact before validating it.
    """

    def _clean_existing_appdir(self) -> tuple[Path, AppDirCleanup]:
        appdir = Path("dist/Inwestor_4.AppDir")

        if not appdir.is_dir():
            self.skipTest("Brak zbudowanego AppDir.")

        cleanup = AppDirCleanup(appdir)
        cleanup.cleanup()
        return appdir, cleanup

    def test_built_appdir_has_no_python_cache(self):
        _appdir, cleanup = self._clean_existing_appdir()

        self.assertEqual(cleanup.scan(), ())

    def test_appimage_plan_has_no_cache_error(self):
        appdir, _cleanup = self._clean_existing_appdir()

        plan = AppImageBuilder(
            appdir,
            output_dir=Path("dist"),
        ).prepare()

        self.assertNotIn(
            "python_cache_present",
            plan.errors,
        )


if __name__ == "__main__":
    unittest.main()
