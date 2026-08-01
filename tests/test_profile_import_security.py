from __future__ import annotations

from pathlib import Path
import json
import stat
import tempfile
import unittest
import zipfile

from app.services.profile_manager import (
    PROFILE_MANIFEST,
    _safe_extract_archive,
    inspect_profile,
)


class ProfileImportSecurityTests(unittest.TestCase):
    def _archive(self, directory, manifest=None, members=None):
        path = Path(directory) / "profile.inv"
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
            if manifest is not None:
                archive.writestr(PROFILE_MANIFEST, json.dumps(manifest))
            for name, content in members or ():
                archive.writestr(name, content)
        return path

    @staticmethod
    def _valid_manifest():
        return {
            "format": "inwestor-profile",
            "format_version": 1,
            "app_version": "4.0 RC1",
            "created_at": "2026-08-01T12:00:00",
            "includes": {"database": True, "config": True},
        }

    def test_inspect_accepts_valid_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = self._archive(tmp, self._valid_manifest())
            result = inspect_profile(source)
        self.assertEqual(result["format"], "inwestor-profile")
        self.assertEqual(result["format_version"], 1)

    def test_inspect_rejects_missing_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = self._archive(
                tmp,
                members=[("profile/data/file.txt", "ok")],
            )
            with self.assertRaisesRegex(ValueError, "manifest"):
                inspect_profile(source)

    def test_inspect_rejects_wrong_format(self):
        manifest = self._valid_manifest()
        manifest["format"] = "other-format"
        with tempfile.TemporaryDirectory() as tmp:
            source = self._archive(tmp, manifest)
            with self.assertRaisesRegex(ValueError, "format"):
                inspect_profile(source)

    def test_inspect_rejects_unsupported_version(self):
        manifest = self._valid_manifest()
        manifest["format_version"] = 999
        with tempfile.TemporaryDirectory() as tmp:
            source = self._archive(tmp, manifest)
            with self.assertRaisesRegex(ValueError, "wersja formatu"):
                inspect_profile(source)

    def test_inspect_rejects_invalid_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "profile.inv"
            with zipfile.ZipFile(source, "w") as archive:
                archive.writestr(PROFILE_MANIFEST, "{invalid json")
            with self.assertRaisesRegex(ValueError, "manifest"):
                inspect_profile(source)

    def test_safe_extract_accepts_normal_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = self._archive(
                root,
                self._valid_manifest(),
                [("profile/config/config.json", '{"ok": true}')],
            )
            destination = root / "out"
            with zipfile.ZipFile(source, "r") as archive:
                _safe_extract_archive(archive, destination)
            extracted = destination / "profile/config/config.json"
            self.assertTrue(extracted.exists())
            self.assertEqual(extracted.read_text(), '{"ok": true}')

    def test_safe_extract_rejects_parent_traversal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = self._archive(
                root,
                self._valid_manifest(),
                [("../outside.txt", "bad")],
            )
            with zipfile.ZipFile(source, "r") as archive:
                with self.assertRaisesRegex(ValueError, "Niebezpieczna ścieżka"):
                    _safe_extract_archive(archive, root / "out")

    def test_safe_extract_rejects_absolute_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = self._archive(
                root,
                self._valid_manifest(),
                [("/tmp/outside.txt", "bad")],
            )
            with zipfile.ZipFile(source, "r") as archive:
                with self.assertRaisesRegex(ValueError, "Niebezpieczna ścieżka"):
                    _safe_extract_archive(archive, root / "out")

    def test_safe_extract_rejects_backslash_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = self._archive(
                root,
                self._valid_manifest(),
                [(r"profile\..\outside.txt", "bad")],
            )
            with zipfile.ZipFile(source, "r") as archive:
                with self.assertRaisesRegex(ValueError, "Niebezpieczna ścieżka"):
                    _safe_extract_archive(archive, root / "out")

    def test_safe_extract_rejects_symbolic_link(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "profile.inv"
            with zipfile.ZipFile(source, "w") as archive:
                archive.writestr(
                    PROFILE_MANIFEST,
                    json.dumps(self._valid_manifest()),
                )
                member = zipfile.ZipInfo("profile/data/link")
                member.create_system = 3
                member.external_attr = (stat.S_IFLNK | 0o777) << 16
                archive.writestr(member, "../../outside")
            with zipfile.ZipFile(source, "r") as archive:
                with self.assertRaisesRegex(ValueError, "symboliczny"):
                    _safe_extract_archive(archive, root / "out")


if __name__ == "__main__":
    unittest.main()
