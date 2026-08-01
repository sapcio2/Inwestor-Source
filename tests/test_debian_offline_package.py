from pathlib import Path
import hashlib
import json
import tempfile
import unittest

from app.services.debian_package_builder import DebianPackageBuilder


class DebianOfflinePackageTests(unittest.TestCase):
    def _release(self, root: Path) -> Path:
        release = root / "release"
        (release / "app").mkdir(parents=True)
        (release / "desktop").mkdir()
        files = {
            "main.py": "print('ok')\n",
            "requirements.txt": "sample==1.0\n",
            "start_release.sh": "#!/bin/sh\n",
            "desktop/inwestor.svg": "<svg/>",
            "desktop/inwestor.desktop.in": "[Desktop Entry]\nType=Application\nName=@NAME@\nExec=@EXEC@\nIcon=@ICON@\n",
            "release_info.json": json.dumps({"format": "inwestor-release", "format_version": 1, "version": "4.0 RC1"}),
        }
        for relative, content in files.items():
            path = release / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        return release

    def _wheelhouse(self, root: Path) -> Path:
        wheelhouse = root / "wheelhouse"
        wheelhouse.mkdir()
        wheel = wheelhouse / "sample-1.0-py3-none-any.whl"
        wheel.write_bytes(b"wheel")
        digest = hashlib.sha256(wheel.read_bytes()).hexdigest()
        (wheelhouse / "wheelhouse_manifest.json").write_text(json.dumps({
            "format": "inwestor-offline-wheelhouse", "format_version": 1,
            "wheels": [{"name": wheel.name, "sha256": digest}],
        }), encoding="utf-8")
        return wheelhouse

    def test_structure_contains_offline_wheels(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            result = DebianPackageBuilder(self._release(root), output_dir=root / "out", wheelhouse_dir=self._wheelhouse(root)).build_structure()
            self.assertTrue((result.package_root / "opt/inwestor/vendor/wheels/sample-1.0-py3-none-any.whl").is_file())

    def test_postinst_uses_no_index(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            result = DebianPackageBuilder(self._release(root), output_dir=root / "out", wheelhouse_dir=self._wheelhouse(root)).build_structure()
            postinst = (result.package_root / "DEBIAN/postinst").read_text(encoding="utf-8")
            self.assertIn("--no-index", postinst)
            self.assertIn("--find-links", postinst)
            self.assertNotIn("pip install --upgrade pip", postinst)

    def test_missing_wheelhouse_is_rejected_for_deb(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with self.assertRaises(FileNotFoundError):
                DebianPackageBuilder(self._release(root), output_dir=root / "out").build_deb()


if __name__ == "__main__":
    unittest.main()
