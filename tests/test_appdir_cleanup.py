from pathlib import Path
import tempfile
import unittest

from app.services.appdir_cleanup import (
    AppDirCleanup,
)


class AppDirCleanupTests(unittest.TestCase):
    def _appdir(
        self,
        root: Path,
    ) -> Path:
        appdir = root / "AppDir"
        appdir.mkdir()

        keep = (
            appdir
            / "usr/lib/inwestor/application"
        )
        keep.mkdir(parents=True)

        (keep / "main.py").write_text(
            "print('ok')\n",
            encoding="utf-8",
        )

        cache = keep / "__pycache__"
        cache.mkdir()
        (cache / "main.cpython-313.pyc").write_bytes(
            b"cache"
        )

        nested = (
            appdir
            / "usr/lib/inwestor/"
            "python3.13/site-packages/sample"
        )
        nested.mkdir(parents=True)
        (nested / "module.pyc").write_bytes(
            b"compiled"
        )
        (nested / "module.py").write_text(
            "",
            encoding="utf-8",
        )

        pytest_cache = (
            appdir / ".pytest_cache"
        )
        pytest_cache.mkdir()
        (pytest_cache / "state").write_text(
            "x",
            encoding="utf-8",
        )

        return appdir

    def test_scan_finds_cache_artifacts(self):
        with tempfile.TemporaryDirectory() as tmp:
            cleanup = AppDirCleanup(
                self._appdir(Path(tmp))
            )
            candidates = cleanup.scan()

            names = {
                candidate.path.name
                for candidate in candidates
            }

            self.assertIn(
                "__pycache__",
                names,
            )
            self.assertIn(
                "module.pyc",
                names,
            )
            self.assertIn(
                ".pytest_cache",
                names,
            )

    def test_cleanup_removes_only_cache(self):
        with tempfile.TemporaryDirectory() as tmp:
            appdir = self._appdir(
                Path(tmp)
            )

            report = AppDirCleanup(
                appdir
            ).cleanup()

            self.assertGreater(
                report.removed_count,
                0,
            )
            self.assertTrue(
                (
                    appdir
                    / "usr/lib/inwestor/"
                    "application/main.py"
                ).is_file()
            )
            self.assertTrue(
                (
                    appdir
                    / "usr/lib/inwestor/"
                    "python3.13/site-packages/"
                    "sample/module.py"
                ).is_file()
            )
            self.assertFalse(
                (
                    appdir
                    / "usr/lib/inwestor/"
                    "application/__pycache__"
                ).exists()
            )

    def test_validate_clean_rejects_cache(self):
        with tempfile.TemporaryDirectory() as tmp:
            cleanup = AppDirCleanup(
                self._appdir(Path(tmp))
            )

            with self.assertRaises(
                ValueError
            ):
                cleanup.validate_clean()

    def test_missing_appdir_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            cleanup = AppDirCleanup(
                Path(tmp) / "missing"
            )

            with self.assertRaises(
                FileNotFoundError
            ):
                cleanup.scan()


if __name__ == "__main__":
    unittest.main()
