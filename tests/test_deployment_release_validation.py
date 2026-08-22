from pathlib import Path
import json
import tempfile
import unittest

from deployment.validate_release import (
    validate_release,
)


class DeploymentReleaseValidationTests(
    unittest.TestCase
):
    def _minimal_release(
        self,
        root: Path,
    ) -> Path:
        release = root / "release"
        (release / "app").mkdir(
            parents=True
        )
        (release / "data").mkdir()
        (release / "desktop").mkdir()
        (release / "deployment").mkdir()

        files = {
            "desktop/inwestor.svg": "<svg/>",
            "config.json": "{}",
            "main.py": "print('ok')\n",
            "requirements.txt": "",
            "start_release.sh": (
                "#!/bin/sh\n"
                "exec python -m app.startup_launcher\n"
            ),
            "install_release.sh": "#!/bin/sh\n",
            "app/startup_launcher.py": (
                "def main():\n"
                "    return 0\n"
            ),
            "deployment/backend_cli.py": (
                "def main():\n"
                "    return 0\n"
            ),
            "release_info.json": json.dumps(
                {
                    "format": "inwestor-release",
                    "format_version": 1,
                    "version": "5.0 RC1",
                    "source_commit": "abc",
                }
            ),
        }

        for relative, content in files.items():
            path = release / relative
            path.parent.mkdir(
                parents=True,
                exist_ok=True,
            )
            path.write_text(
                content,
                encoding="utf-8",
            )

        return release

    def test_valid_minimal_release_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            release = self._minimal_release(
                Path(tmp)
            )
            errors = validate_release(release)

        self.assertEqual(errors, [])

    def test_missing_required_file_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            release = self._minimal_release(
                Path(tmp)
            )
            (release / "main.py").unlink()

            errors = validate_release(release)

        self.assertTrue(
            any(
                "main.py" in error
                for error in errors
            )
        )

    def test_forbidden_directory_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            release = self._minimal_release(
                Path(tmp)
            )
            (release / "tests").mkdir()

            errors = validate_release(release)

        self.assertTrue(
            any(
                "Zabroniony element" in error
                for error in errors
            )
        )

    def test_invalid_release_info_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            release = self._minimal_release(
                Path(tmp)
            )
            (
                release
                / "release_info.json"
            ).write_text(
                "{broken",
                encoding="utf-8",
            )

            errors = validate_release(release)

        self.assertTrue(
            any(
                "release_info.json" in error
                for error in errors
            )
        )


if __name__ == "__main__":
    unittest.main()
