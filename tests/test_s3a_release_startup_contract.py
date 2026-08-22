from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

from deployment.validate_release import (
    REQUIRED_PATHS,
    validate_release,
)


class S3aReleaseStartupContractTests(unittest.TestCase):
    def test_validator_requires_s2_runtime_files(self):
        self.assertIn("app/startup_launcher.py", REQUIRED_PATHS)
        self.assertIn("deployment/backend_cli.py", REQUIRED_PATHS)
        self.assertIn("start_release.sh", REQUIRED_PATHS)

    def test_manifest_copies_app_tree_and_backend_cli(self):
        manifest = json.loads(
            Path("deployment/release_manifest.json").read_text(
                encoding="utf-8"
            )
        )
        include = manifest["include"]
        self.assertIn("app", include)
        self.assertIn("deployment/backend_cli.py", include)
        self.assertIn("start_release.sh", include)

    def test_source_release_launcher_uses_canonical_supervisor(self):
        text = Path("start_release.sh").read_text(encoding="utf-8")
        self.assertIn("-m app.startup_launcher", text)

    def test_validator_rejects_release_without_startup_launcher(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._minimal_release(root)
            (root / "app/startup_launcher.py").unlink()
            errors = validate_release(root)

        self.assertTrue(
            any("app/startup_launcher.py" in error for error in errors),
            errors,
        )

    def test_validator_rejects_release_without_backend_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._minimal_release(root)
            (root / "deployment/backend_cli.py").unlink()
            errors = validate_release(root)

        self.assertTrue(
            any("deployment/backend_cli.py" in error for error in errors),
            errors,
        )

    def test_validator_rejects_legacy_release_launcher(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._minimal_release(root)
            (root / "start_release.sh").write_text(
                "#!/usr/bin/env bash\n"
                "exec .venv/bin/python main.py\n",
                encoding="utf-8",
            )
            errors = validate_release(root)

        self.assertIn(
            "start_release.sh nie używa "
            "kanonicznego app.startup_launcher",
            errors,
        )

    def test_minimal_s2_release_contract_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._minimal_release(root)
            errors = validate_release(root)

        self.assertEqual([], errors)

    @staticmethod
    def _minimal_release(root: Path) -> None:
        (root / "app").mkdir(parents=True)
        (root / "data").mkdir()
        (root / "desktop").mkdir()
        (root / "deployment").mkdir()

        (root / "desktop/inwestor.svg").write_text(
            "<svg/>",
            encoding="utf-8",
        )
        (root / "config.json").write_text("{}\n", encoding="utf-8")
        (root / "main.py").write_text(
            "print('ok')\n",
            encoding="utf-8",
        )
        (root / "requirements.txt").write_text("", encoding="utf-8")
        (root / "start_release.sh").write_text(
            "#!/usr/bin/env bash\n"
            'exec "$VENV_DIR/bin/python" -m app.startup_launcher\n',
            encoding="utf-8",
        )
        (root / "install_release.sh").write_text(
            "#!/usr/bin/env bash\nexit 0\n",
            encoding="utf-8",
        )
        (root / "app/startup_launcher.py").write_text(
            "def main():\n"
            "    return 0\n",
            encoding="utf-8",
        )
        (root / "deployment/backend_cli.py").write_text(
            "def main():\n"
            "    return 0\n",
            encoding="utf-8",
        )
        (root / "release_info.json").write_text(
            json.dumps(
                {
                    "format": "inwestor-release",
                    "version": "5.0 RC1",
                }
            )
            + "\n",
            encoding="utf-8",
        )


if __name__ == "__main__":
    unittest.main()
