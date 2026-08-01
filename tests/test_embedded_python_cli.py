import unittest
from unittest.mock import Mock, patch

from deployment.embedded_python_cli import main


class EmbeddedPythonCliTests(unittest.TestCase):
    @patch(
        "deployment.embedded_python_cli.EmbeddedPythonBuilder"
    )
    def test_success_returns_zero(self, builder_class):
        result = Mock()
        result.appdir_path = "/tmp/AppDir"
        result.python_version = "3.13.5"
        result.stdlib_destination = "/tmp/stdlib"
        result.libpython_destination = "/tmp/libpython"
        result.file_count = 10
        result.total_size_bytes = 100
        builder_class.return_value.build.return_value = result

        with patch("builtins.print"):
            code = main([])

        self.assertEqual(code, 0)

    @patch(
        "deployment.embedded_python_cli.EmbeddedPythonBuilder"
    )
    def test_failure_returns_one(self, builder_class):
        builder_class.return_value.build.side_effect = RuntimeError(
            "broken"
        )

        with patch("sys.stderr"):
            code = main([])

        self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
