from pathlib import Path
import unittest

from app.services.appdir_runtime_validator import AppDirRuntimeValidator


class S3bFix1CanonicalLauncherValidationTests(unittest.TestCase):
    def test_validator_contract_tracks_s2_supervisor(self):
        source = Path(
            "app/services/appdir_runtime_validator.py"
        ).read_text(encoding="utf-8")

        self.assertIn(
            '"-m app.startup_launcher"',
            source,
        )
        self.assertNotIn(
            '''                    "main.py",
                    "usr/bin/python3",''',
            source,
        )

    def test_real_built_appdir_launcher_has_s2_supervisor(self):
        launcher = Path(
            "dist/Inwestor_5.AppDir/usr/bin/inwestor"
        )
        if not launcher.is_file():
            self.skipTest("Brak zbudowanego AppDir.")

        text = launcher.read_text(encoding="utf-8")
        self.assertIn("-m app.startup_launcher", text)

    def test_real_built_appdir_selftest_accepts_launcher(self):
        appdir = Path("dist/Inwestor_5.AppDir")
        if not appdir.is_dir():
            self.skipTest("Brak zbudowanego AppDir.")

        report = AppDirRuntimeValidator(
            appdir,
            imports=("json",),
        ).validate()

        check = next(
            item
            for item in report.checks
            if item.name == "launcher_environment"
        )
        self.assertTrue(check.ok, check.detail)


if __name__ == "__main__":
    unittest.main()
