from pathlib import Path
import hashlib
import json
import tempfile
import unittest

from app.services.offline_dependency_bundle import OfflineDependencyBundle


class OfflineDependencyBundleTests(unittest.TestCase):
    def _bundle(self, root: Path) -> Path:
        wheelhouse = root / "wheels"
        wheelhouse.mkdir()
        wheel = wheelhouse / "sample-1.0-py3-none-any.whl"
        wheel.write_bytes(b"wheel")
        digest = hashlib.sha256(wheel.read_bytes()).hexdigest()
        (wheelhouse / "wheelhouse_manifest.json").write_text(json.dumps({
            "format": "inwestor-offline-wheelhouse",
            "format_version": 1,
            "wheels": [{"name": wheel.name, "sha256": digest}],
        }), encoding="utf-8")
        return wheelhouse

    def test_validate_accepts_complete_bundle(self):
        with tempfile.TemporaryDirectory() as tmp:
            ok, errors = OfflineDependencyBundle.validate(self._bundle(Path(tmp)))
        self.assertTrue(ok)
        self.assertEqual(errors, ())

    def test_validate_rejects_changed_wheel(self):
        with tempfile.TemporaryDirectory() as tmp:
            wheelhouse = self._bundle(Path(tmp))
            next(wheelhouse.glob("*.whl")).write_bytes(b"changed")
            ok, errors = OfflineDependencyBundle.validate(wheelhouse)
        self.assertFalse(ok)
        self.assertTrue(any(e.startswith("wheel_checksum:") for e in errors))

    def test_validate_rejects_missing_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            ok, errors = OfflineDependencyBundle.validate(Path(tmp))
        self.assertFalse(ok)
        self.assertIn("wheelhouse_manifest_missing", errors)


if __name__ == "__main__":
    unittest.main()
