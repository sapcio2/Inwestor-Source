from pathlib import Path
import json
import os
import tempfile
import unittest

from app.services.appdir_runtime_validator import (
    AppDirRuntimeValidator,
)


class AppDirRuntimeValidatorTests(
    unittest.TestCase
):
    def _appdir(self, root: Path) -> Path:
        appdir = root / "AppDir"
        application = (
            appdir
            / "usr/lib/inwestor/application"
        )
        application.mkdir(parents=True)
        (application / "main.py").write_text(
            "print('ok')\n",
            encoding="utf-8",
        )
        (application / "app").mkdir()
        (
            application / "app/__init__.py"
        ).write_text("", encoding="utf-8")

        python = appdir / "usr/bin/python3"
        python.parent.mkdir(parents=True)
        python.write_text(
            "#!/usr/bin/env bash\n"
            "exec python3 \"$@\"\n",
            encoding="utf-8",
        )
        python.chmod(0o755)

        launcher = appdir / "usr/bin/inwestor"
        launcher.write_text(
            "#!/usr/bin/env bash\n"
            "export PYTHONPATH=x\n"
            "export MPLCONFIGDIR=x\n"
            "# ~/.local/share/inwestor\n"
            "# ~/.config/inwestor\n"
            "# ~/.local/state/inwestor\n"
            "exec \"$APPDIR/usr/bin/python3\" "
            "\"$APPDIR/usr/lib/inwestor/"
            "application/main.py\"\n",
            encoding="utf-8",
        )
        launcher.chmod(0o755)

        apprun = appdir / "AppRun"
        apprun.write_text(
            "#!/usr/bin/env bash\n"
            "exec \"$(dirname \"$0\")/"
            "usr/bin/inwestor\" \"$@\"\n",
            encoding="utf-8",
        )
        apprun.chmod(0o755)

        metadata = (
            appdir
            / "usr/lib/inwestor/appdir_info.json"
        )
        metadata.write_text(
            json.dumps(
                {
                    "format": "inwestor-appdir",
                    "version": "4.0 RC1",
                    "architecture": "x86_64",
                    "python_version": "3.13.5",
                }
            ),
            encoding="utf-8",
        )
        return appdir

    def test_missing_paths_are_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = AppDirRuntimeValidator(
                Path(tmp) / "missing",
                imports=("json",),
            ).validate()

        self.assertFalse(report.ok)
        self.assertTrue(report.errors)

    def test_valid_minimal_runtime_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = AppDirRuntimeValidator(
                self._appdir(Path(tmp)),
                imports=("json", "sqlite3"),
            ).validate()

        self.assertTrue(report.ok)

    def test_external_stdlib_is_warning(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = AppDirRuntimeValidator(
                self._appdir(Path(tmp)),
                imports=("json",),
            ).validate()

        names = {
            warning.name
            for warning in report.warnings
        }
        self.assertIn(
            "embedded_stdlib",
            names,
        )

    def test_user_paths_are_detected(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = AppDirRuntimeValidator(
                self._appdir(Path(tmp)),
                imports=("json",),
            ).validate()

        check = next(
            item
            for item in report.checks
            if item.name == "user_data_paths"
        )
        self.assertTrue(check.ok)


if __name__ == "__main__":
    unittest.main()
