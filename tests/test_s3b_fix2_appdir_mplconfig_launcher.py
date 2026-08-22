from pathlib import Path
import subprocess
import unittest


class S3bFix2AppDirMPLConfigLauncherTests(unittest.TestCase):
    def test_builder_has_valid_mplconfig_shell_expression(self):
        source = Path(
            "app/services/appdir_builder.py"
        ).read_text(encoding="utf-8")

        self.assertIn(
            'export MPLCONFIGDIR="${XDG_CACHE_HOME:-',
            source,
        )
        self.assertIn(
            '$HOME/.cache}/inwestor/matplotlib',
            source,
        )
        self.assertNotIn("${{XDG_CACHE_HOME", source)
        self.assertNotIn(".cache}}/inwestor", source)

    def test_built_launcher_uses_single_brace_parameter_expansion(self):
        launcher = Path(
            "dist/Inwestor_5.AppDir/usr/bin/inwestor"
        )
        if not launcher.is_file():
            self.skipTest("Brak zbudowanego AppDir.")

        text = launcher.read_text(encoding="utf-8")
        self.assertIn(
            '${XDG_CACHE_HOME:-$HOME/.cache}/inwestor/matplotlib',
            text,
        )
        self.assertNotIn("${{", text)

    def test_built_launcher_shell_syntax_is_valid(self):
        launcher = Path(
            "dist/Inwestor_5.AppDir/usr/bin/inwestor"
        )
        if not launcher.is_file():
            self.skipTest("Brak zbudowanego AppDir.")

        completed = subprocess.run(
            ["bash", "-n", str(launcher)],
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(
            completed.returncode,
            0,
            msg=completed.stderr,
        )


if __name__ == "__main__":
    unittest.main()
