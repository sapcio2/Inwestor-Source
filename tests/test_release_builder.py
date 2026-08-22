from pathlib import Path
import hashlib
import json
import tarfile
import tempfile
import unittest
from unittest.mock import patch

from app.services.release_builder import ReleaseBuilder


class ReleaseBuilderTests(unittest.TestCase):
    def _project(self, root: Path) -> Path:
        project = root / "project"
        (project / "app" / "services").mkdir(parents=True)
        (project / "deployment").mkdir()
        (project / "data").mkdir()
        (project / "app" / "config.py").write_text('VERSION = "4.0 TEST"\n', encoding="utf-8")
        (project / "main.py").write_text("print('ok')\n", encoding="utf-8")
        (project / "data" / "scanner.csv").write_text("ticker\nPZU\n", encoding="utf-8")
        (project / "start_release.sh").write_text("#!/bin/sh\n", encoding="utf-8")
        (project / "install_release.sh").write_text("#!/bin/sh\n", encoding="utf-8")
        manifest = {
            "format": "inwestor-release",
            "format_version": 1,
            "include": ["app", "data", "main.py", "start_release.sh", "install_release.sh"],
        }
        (project / "deployment" / "release_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        return project

    @patch.object(ReleaseBuilder, "_source_commit", return_value="abc123")
    def test_build_creates_archive_and_checksum(self, _commit_mock):
        with tempfile.TemporaryDirectory() as tmp:
            project = self._project(Path(tmp))
            result = ReleaseBuilder(project).build(require_clean_repository=False)
            self.assertTrue(result.archive_path.exists())
            self.assertTrue(result.sha256_path.exists())
            self.assertEqual(result.version, "4.0 TEST")
            expected = hashlib.sha256(result.archive_path.read_bytes()).hexdigest()
            self.assertEqual(result.sha256, expected)

    @patch.object(ReleaseBuilder, "_source_commit", return_value="abc123")
    def test_archive_contains_release_info(self, _commit_mock):
        with tempfile.TemporaryDirectory() as tmp:
            result = ReleaseBuilder(self._project(Path(tmp))).build(require_clean_repository=False)
            with tarfile.open(result.archive_path, "r:gz") as archive:
                names = set(archive.getnames())
            self.assertIn("Inwestor_5_Release/release_info.json", names)
            self.assertIn("Inwestor_5_Release/main.py", names)

    @patch.object(ReleaseBuilder, "_source_commit", return_value="abc123")
    def test_build_excludes_python_cache(self, _commit_mock):
        with tempfile.TemporaryDirectory() as tmp:
            project = self._project(Path(tmp))
            cache = project / "app" / "__pycache__"
            cache.mkdir()
            (cache / "config.pyc").write_bytes(b"cache")
            result = ReleaseBuilder(project).build(require_clean_repository=False)
            self.assertFalse((result.stage_directory / "app" / "__pycache__").exists())

    def test_missing_manifest_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(FileNotFoundError):
                ReleaseBuilder(Path(tmp)).build(require_clean_repository=False)

    @patch.object(ReleaseBuilder, "_source_commit", return_value="abc123")
    def test_missing_required_source_is_rejected(self, _commit_mock):
        with tempfile.TemporaryDirectory() as tmp:
            project = self._project(Path(tmp))
            (project / "main.py").unlink()
            with self.assertRaisesRegex(FileNotFoundError, "main.py"):
                ReleaseBuilder(project).build(require_clean_repository=False)


if __name__ == "__main__":
    unittest.main()
