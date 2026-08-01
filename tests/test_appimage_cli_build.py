import unittest
from unittest.mock import Mock, patch

from deployment.appimage_cli import main


class AppImageCliBuildTests(
    unittest.TestCase
):
    @patch(
        "deployment.appimage_cli.AppImageBuilder"
    )
    def test_default_build_returns_zero(
        self,
        builder_class,
    ):
        result = Mock()
        result.version = "4.0 RC1"
        result.architecture = "x86_64"
        result.artifact_path = "/tmp/a.AppImage"
        result.artifact_size_bytes = 100
        result.artifact_sha256 = "abc"
        result.checksum_path = "/tmp/a.sha256"
        result.report_path = "/tmp/report.json"
        result.appimagetool_path = "/tmp/tool"
        result.validation_output = "Version"
        result.build_seconds = 1.0
        builder_class.return_value.build.return_value = (
            result
        )

        with patch("builtins.print"):
            code = main([])

        self.assertEqual(code, 0)
        builder_class.return_value.build.assert_called_once_with()

    @patch(
        "deployment.appimage_cli.AppImageToolManager"
    )
    @patch(
        "deployment.appimage_cli.AppImageBuilder"
    )
    def test_download_tool_is_passed_to_builder(
        self,
        builder_class,
        manager_class,
    ):
        manager_class.return_value.ensure.return_value.path = (
            "/tmp/tool"
        )
        result = Mock()
        result.version = "4.0 RC1"
        result.architecture = "x86_64"
        result.artifact_path = "/tmp/a.AppImage"
        result.artifact_size_bytes = 100
        result.artifact_sha256 = "abc"
        result.checksum_path = "/tmp/a.sha256"
        result.report_path = "/tmp/report.json"
        result.appimagetool_path = "/tmp/tool"
        result.validation_output = "Version"
        result.build_seconds = 1.0
        builder_class.return_value.build.return_value = (
            result
        )

        with patch("builtins.print"):
            code = main(
                ["--download-tool"]
            )

        self.assertEqual(code, 0)
        self.assertEqual(
            builder_class.call_args.kwargs[
                "appimagetool_path"
            ],
            "/tmp/tool",
        )

    @patch(
        "deployment.appimage_cli.AppImageBuilder"
    )
    def test_build_failure_returns_one(
        self,
        builder_class,
    ):
        builder_class.return_value.build.side_effect = (
            RuntimeError("broken")
        )

        with patch("sys.stderr"):
            code = main([])

        self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
