from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from app.services.appimage_tool_manager import (
    AppImageToolManager,
)


class AppImageToolManagerTests(
    unittest.TestCase
):
    def test_default_url_uses_official_asset(self):
        url = AppImageToolManager.default_url(
            "x86_64"
        )

        self.assertIn(
            "AppImage/appimagetool",
            url,
        )
        self.assertTrue(
            url.endswith(
                "appimagetool-x86_64.AppImage"
            )
        )

    def test_unknown_architecture_is_rejected(self):
        with self.assertRaises(ValueError):
            AppImageToolManager.default_url(
                "mips"
            )

    def test_discover_finds_cached_tool(self):
        with tempfile.TemporaryDirectory() as tmp:
            manager = AppImageToolManager(
                cache_dir=Path(tmp),
                architecture="x86_64",
            )
            path = manager.cached_path
            path.write_text(
                "#!/bin/sh\nexit 0\n",
                encoding="utf-8",
            )
            path.chmod(0o755)

            with patch(
                "shutil.which",
                return_value=None,
            ):
                discovered = (
                    manager.discover()
                )

            self.assertEqual(
                discovered,
                path.resolve(),
            )

    def test_sha256_is_stable(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "tool"
            path.write_bytes(b"abc")

            self.assertEqual(
                AppImageToolManager.sha256(
                    path
                ),
                (
                    "ba7816bf8f01cfea414140de"
                    "5dae2223b00361a396177a9c"
                    "b410ff61f20015ad"
                ),
            )


if __name__ == "__main__":
    unittest.main()
