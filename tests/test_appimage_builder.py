from pathlib import Path
import json
import os
import tempfile
import unittest

from app.services.appimage_builder import (
    AppImageBuilder,
)


class AppImageBuilderTests(unittest.TestCase):
    def _appdir(
        self,
        root: Path,
    ) -> Path:
        appdir = root / "AppDir"

        files = {
            "AppRun": "#!/bin/sh\nexit 0\n",
            "inwestor.desktop": (
                "[Desktop Entry]\n"
                "Type=Application\n"
                "Exec=inwestor\n"
                "Icon=inwestor\n"
            ),
            "inwestor.svg": "<svg/>",
            "usr/bin/inwestor": (
                "#!/bin/sh\nexit 0\n"
            ),
            "usr/bin/python3": (
                "#!/bin/sh\nexit 0\n"
            ),
            "usr/lib/inwestor/"
            "application/main.py": (
                "print('ok')\n"
            ),
            "usr/lib/inwestor/"
            "application/release_info.json": (
                json.dumps(
                    {
                        "format": (
                            "inwestor-release"
                        ),
                        "version": "4.0 RC1",
                    }
                )
            ),
            "usr/lib/inwestor/"
            "appdir_info.json": "{}",
            "usr/lib/inwestor/"
            "embedded_python_info.json": "{}",
        }

        for relative, content in files.items():
            path = appdir / relative
            path.parent.mkdir(
                parents=True,
                exist_ok=True,
            )
            path.write_text(
                content,
                encoding="utf-8",
            )

        for relative in (
            "AppRun",
            "usr/bin/inwestor",
            "usr/bin/python3",
        ):
            (appdir / relative).chmod(0o755)

        return appdir

    def _tool(
        self,
        root: Path,
    ) -> Path:
        path = root / "appimagetool"
        path.write_text(
            "#!/bin/sh\nexit 0\n",
            encoding="utf-8",
        )
        path.chmod(0o755)
        return path

    def test_valid_appdir_creates_ready_plan(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan = AppImageBuilder(
                self._appdir(root),
                output_dir=root / "dist",
                appimagetool_path=(
                    self._tool(root)
                ),
            ).prepare()

            self.assertTrue(plan.ready)
            self.assertEqual(plan.errors, ())
            self.assertTrue(
                plan.manifest_path.is_file()
            )

    def test_missing_tool_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan = AppImageBuilder(
                self._appdir(root),
                output_dir=root / "dist",
                appimagetool_path=(
                    root / "missing"
                ),
            ).prepare()

            self.assertFalse(plan.ready)
            self.assertIn(
                "appimagetool_invalid",
                plan.errors,
            )

    def test_missing_appdir_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan = AppImageBuilder(
                root / "missing",
                output_dir=root / "dist",
                appimagetool_path=(
                    self._tool(root)
                ),
            ).prepare()

            self.assertFalse(plan.ready)
            self.assertIn(
                "appdir_missing",
                plan.errors,
            )

    def test_artifact_name_contains_version(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan = AppImageBuilder(
                self._appdir(root),
                output_dir=root / "dist",
                appimagetool_path=(
                    self._tool(root)
                ),
            ).prepare()

            self.assertIn(
                "4.0_RC1",
                plan.artifact_path.name,
            )
            self.assertTrue(
                plan.artifact_path.name.endswith(
                    ".AppImage"
                )
            )

    def test_non_executable_tool_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tool = root / "appimagetool"
            tool.write_text(
                "tool",
                encoding="utf-8",
            )
            tool.chmod(0o644)

            plan = AppImageBuilder(
                self._appdir(root),
                output_dir=root / "dist",
                appimagetool_path=tool,
            ).prepare()

            self.assertFalse(plan.ready)
            self.assertIn(
                "appimagetool_not_executable",
                plan.errors,
            )


if __name__ == "__main__":
    unittest.main()
