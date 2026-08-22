from pathlib import Path
import unittest

from app.services.appdir_runtime_validator import (
    AppDirRuntimeValidator,
)


class AppDirRuntimeIntegrationTests(
    unittest.TestCase
):
    def test_built_appdir_imports_core_modules(self):
        appdir = Path(
            "dist/Inwestor_5.AppDir"
        )

        if not appdir.is_dir():
            self.skipTest(
                "Brak zbudowanego AppDir."
            )

        report = AppDirRuntimeValidator(
            appdir,
            imports=(
                "sqlite3",
                "numpy",
                "pandas",
                "matplotlib",
                "app",
                "app.database.db",
            ),
        ).validate()

        self.assertTrue(
            report.ok,
            msg=[
                check.detail
                for check in report.errors
            ],
        )


if __name__ == "__main__":
    unittest.main()
