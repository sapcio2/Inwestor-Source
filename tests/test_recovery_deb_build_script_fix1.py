from pathlib import Path
import unittest


class RecoveryDebBuildScriptFix1Tests(unittest.TestCase):
    def test_build_script_uses_current_inwestor5_appdir(self):
        text = Path("build_deb_package.sh").read_text(
            encoding="utf-8"
        )

        self.assertIn(
            'APPDIR="dist/Inwestor_5.AppDir"',
            text,
        )
        self.assertIn(
            '--appdir "$APPDIR"',
            text,
        )
        self.assertNotIn(
            "dist/Inwestor_4.AppDir",
            text,
        )

    def test_build_script_keeps_strict_runtime_selftest(self):
        text = Path("build_deb_package.sh").read_text(
            encoding="utf-8"
        )

        self.assertIn(
            "./build_appdir_selftest.sh",
            text,
        )
        self.assertIn(
            "--strict-warnings",
            text,
        )


if __name__ == "__main__":
    unittest.main()
