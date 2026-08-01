from pathlib import Path
import subprocess
import unittest


class AppDirLauncherShellTests(
    unittest.TestCase
):
    def test_built_launcher_has_valid_shell_variables(
        self,
    ):
        launcher = Path(
            "dist/Inwestor_4.AppDir/usr/bin/inwestor"
        )

        if not launcher.is_file():
            self.skipTest(
                "Brak zbudowanego AppDir."
            )

        text = launcher.read_text(
            encoding="utf-8"
        )

        self.assertNotIn(
            "${{",
            text,
        )
        self.assertIn(
            "${XDG_CACHE_HOME:-$HOME/.cache}",
            text,
        )

        completed = subprocess.run(
            [
                "bash",
                "-n",
                str(launcher),
            ],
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
