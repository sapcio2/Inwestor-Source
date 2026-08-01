import unittest
from unittest.mock import Mock, patch

from deployment.appdir_cli import main


class AppDirCliTests(unittest.TestCase):
    @patch(
        "deployment.appdir_cli.AppDirBuilder"
    )
    def test_cli_builds_appdir(
        self,
        builder_class,
    ):
        result = Mock()
        result.version = "4.0 RC1"
        result.architecture = "x86_64"
        result.appdir_path = "/tmp/AppDir"
        result.python_path = "/tmp/python3"
        result.site_packages_path = "/tmp/site"
        result.file_count = 10
        result.total_size_bytes = 100

        builder_class.return_value.build.return_value = (
            result
        )

        with patch("builtins.print"):
            code = main([])

        self.assertEqual(code, 0)
        builder_class.return_value.build.assert_called_once_with()

    @patch(
        "deployment.appdir_cli.AppDirBuilder"
    )
    def test_failure_returns_one(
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
