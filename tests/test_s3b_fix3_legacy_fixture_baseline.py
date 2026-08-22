from pathlib import Path
import unittest


class S3bFix3LegacyFixtureBaselineTests(unittest.TestCase):
    def test_appdir_runtime_integration_uses_current_appdir_name(self):
        source = Path(
            "tests/test_appdir_runtime_integration.py"
        ).read_text(encoding="utf-8")

        self.assertIn(
            'dist/Inwestor_5.AppDir',
            source,
        )
        self.assertNotIn(
            'dist/Inwestor_4.AppDir',
            source,
        )

    def test_release_validation_fixture_contains_s2_runtime(self):
        source = Path(
            "tests/test_deployment_release_validation.py"
        ).read_text(encoding="utf-8")

        for marker in (
            "app/startup_launcher.py",
            "deployment/backend_cli.py",
            "-m app.startup_launcher",
            '"version": "5.0 RC1"',
        ):
            self.assertIn(marker, source)


if __name__ == "__main__":
    unittest.main()
