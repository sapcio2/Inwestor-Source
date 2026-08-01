import unittest
from unittest.mock import Mock, patch

from deployment.build_release_cli import main


class ReleaseBuilderCliTests(unittest.TestCase):
    def _result(self):
        result = Mock()
        result.version = "4.0 RC1"
        result.source_commit = "abc"
        result.python_version = "3.13"
        result.file_count = 10
        result.archive_path = "/tmp/release.tar.gz"
        result.archive_size_bytes = 100
        result.sha256 = "deadbeef"
        result.sha256_path = "/tmp/release.sha256"
        result.duration_seconds = 1.25
        return result

    @patch("deployment.build_release_cli.ReleaseBuilder")
    def test_cli_prints_release_report(self, builder_class):
        builder_class.return_value.build.return_value = self._result()
        with patch("builtins.print"):
            code = main(["--project-root", "/tmp/project"])
        self.assertEqual(code, 0)
        builder_class.return_value.build.assert_called_once_with(require_clean_repository=True)

    @patch("deployment.build_release_cli.ReleaseBuilder")
    def test_allow_dirty_disables_clean_check(self, builder_class):
        builder_class.return_value.build.return_value = self._result()
        with patch("builtins.print"):
            code = main(["--allow-dirty"])
        self.assertEqual(code, 0)
        builder_class.return_value.build.assert_called_once_with(require_clean_repository=False)

    @patch("deployment.build_release_cli.ReleaseBuilder")
    def test_failure_returns_nonzero(self, builder_class):
        builder_class.return_value.build.side_effect = RuntimeError("dirty")
        with patch("sys.stderr"):
            code = main([])
        self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
