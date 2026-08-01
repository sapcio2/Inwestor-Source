from pathlib import Path
import unittest

from app.services.appdir_cleanup import (
    AppDirCleanup,
)
from app.services.appimage_builder import (
    AppImageBuilder,
)


class AppDirCleanupIntegrationTests(
    unittest.TestCase
):
    def test_built_appdir_has_no_python_cache(
        self,
    ):
        appdir = Path(
            "dist/Inwestor_4.AppDir"
        )

        if not appdir.is_dir():
            self.skipTest(
                "Brak zbudowanego AppDir."
            )

        cleanup = AppDirCleanup(appdir)
        self.assertEqual(
            cleanup.scan(),
            (),
        )

    def test_appimage_plan_has_no_cache_error(
        self,
    ):
        appdir = Path(
            "dist/Inwestor_4.AppDir"
        )

        if not appdir.is_dir():
            self.skipTest(
                "Brak zbudowanego AppDir."
            )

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
