from pathlib import Path
import json
import tempfile
import unittest

from app.services.appimage_builder import (
    AppImageBuilder,
)


class AppImageBuildTests(unittest.TestCase):
    def _appdir(
        self,
        root: Path,
    ) -> Path:
        appdir = root / "AppDir"

        content = {
            "AppRun": (
                "#!/bin/sh\nexit 0\n"
            ),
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
                        "version": "4.0 RC1",
                    }
                )
            ),
            "usr/lib/inwestor/"
            "appdir_info.json": "{}",
            "usr/lib/inwestor/"
            "embedded_python_info.json": "{}",
        }

        for relative, value in content.items():
            path = appdir / relative
            path.parent.mkdir(
                parents=True,
                exist_ok=True,
            )
            path.write_text(
                value,
                encoding="utf-8",
            )

        for relative in (
            "AppRun",
            "usr/bin/inwestor",
            "usr/bin/python3",
        ):
            (appdir / relative).chmod(0o755)

        return appdir

    def _fake_tool(
        self,
        root: Path,
    ) -> Path:
        tool = root / "appimagetool"
        tool.write_text(
            "#!/bin/sh\n"
            "set -eu\n"
            "output=\"$2\"\n"
            "cat > \"$output\" <<'EOF'\n"
            "#!/bin/sh\n"
            "if [ \"${1:-}\" = "
            "\"--appimage-version\" ]; then\n"
            "  echo 'Version: fake AppImage runtime'\n"
            "  exit 0\n"
            "fi\n"
            "exit 0\n"
            "EOF\n"
            "chmod +x \"$output\"\n",
            encoding="utf-8",
        )
        tool.chmod(0o755)
        return tool

    def test_build_creates_artifact_checksum_report(
        self,
    ):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            result = AppImageBuilder(
                self._appdir(root),
                output_dir=root / "dist",
                appimagetool_path=(
                    self._fake_tool(root)
                ),
            ).build()

            self.assertTrue(
                result.artifact_path.is_file()
            )
            self.assertTrue(
                result.checksum_path.is_file()
            )
            self.assertTrue(
                result.report_path.is_file()
            )
            self.assertGreater(
                result.artifact_size_bytes,
                0,
            )
            self.assertIn(
                result.artifact_sha256,
                result.checksum_path.read_text(
                    encoding="utf-8"
                ),
            )

    def test_build_report_has_expected_format(
        self,
    ):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            result = AppImageBuilder(
                self._appdir(root),
                output_dir=root / "dist",
                appimagetool_path=(
                    self._fake_tool(root)
                ),
            ).build()

            report = json.loads(
                result.report_path.read_text(
                    encoding="utf-8"
                )
            )
            self.assertEqual(
                report["format"],
                "inwestor-appimage-build",
            )
            self.assertEqual(
                report["format_version"],
                1,
            )

    def test_unready_plan_rejects_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)

            with self.assertRaisesRegex(
                RuntimeError,
                "appimagetool",
            ):
                AppImageBuilder(
                    self._appdir(root),
                    output_dir=root / "dist",
                    appimagetool_path=(
                        root / "missing"
                    ),
                ).build()


if __name__ == "__main__":
    unittest.main()
