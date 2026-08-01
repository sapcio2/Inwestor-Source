from pathlib import Path
import json
import shutil
import sys
import tempfile
import unittest

from app.services.embedded_python_builder import (
    EmbeddedPythonBuilder,
)


class EmbeddedPythonBuilderTests(unittest.TestCase):
    def _appdir(self, root: Path) -> Path:
        appdir = root / "AppDir"
        application = (
            appdir / "usr/lib/inwestor/application"
        )
        application.mkdir(parents=True)
        (application / "main.py").write_text(
            "print('ok')\n",
            encoding="utf-8",
        )

        site = (
            appdir
            / "usr/lib/inwestor"
            / f"python{sys.version_info.major}.{sys.version_info.minor}"
            / "site-packages"
        )
        site.mkdir(parents=True)

        python = appdir / "usr/bin/python3"
        python.parent.mkdir(parents=True)
        shutil.copy2(
            sys.executable,
            python,
            follow_symlinks=True,
        )
        python.chmod(0o755)

        launcher = appdir / "usr/bin/inwestor"
        launcher.write_text(
            "#!/usr/bin/env bash\n"
            'APPDIR="$(cd "$(dirname "$0")/../.." && pwd)"\n'
            'APP_ROOT="$APPDIR/usr/lib/inwestor/application"\n'
            'exec "$APPDIR/usr/bin/python3" "$APP_ROOT/main.py"\n',
            encoding="utf-8",
        )
        launcher.chmod(0o755)

        apprun = appdir / "AppRun"
        apprun.write_text(
            "#!/usr/bin/env bash\nexit 0\n",
            encoding="utf-8",
        )
        apprun.chmod(0o755)
        return appdir

    def test_build_copies_stdlib(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = EmbeddedPythonBuilder(
                self._appdir(Path(tmp))
            ).build()

            self.assertTrue(
                (
                    result.stdlib_destination
                    / "encodings/__init__.py"
                ).is_file()
            )
            self.assertTrue(
                (
                    result.stdlib_destination
                    / "lib-dynload"
                ).is_dir()
            )

    def test_launcher_sets_isolated_runtime(self):
        with tempfile.TemporaryDirectory() as tmp:
            appdir = self._appdir(Path(tmp))
            EmbeddedPythonBuilder(appdir).build()
            launcher = (
                appdir / "usr/bin/inwestor"
            ).read_text(encoding="utf-8")

            self.assertIn("PYTHONHOME", launcher)
            self.assertIn("PYTHONNOUSERSITE", launcher)
            self.assertIn("LD_LIBRARY_PATH", launcher)

    def test_metadata_is_created(self):
        with tempfile.TemporaryDirectory() as tmp:
            appdir = self._appdir(Path(tmp))
            EmbeddedPythonBuilder(appdir).build()
            metadata = (
                appdir
                / "usr/lib/inwestor/embedded_python_info.json"
            )
            data = json.loads(
                metadata.read_text(encoding="utf-8")
            )
            self.assertEqual(
                data["format"],
                "inwestor-embedded-python",
            )

    def test_missing_appdir_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(FileNotFoundError):
                EmbeddedPythonBuilder(
                    Path(tmp) / "missing"
                ).build()


if __name__ == "__main__":
    unittest.main()
