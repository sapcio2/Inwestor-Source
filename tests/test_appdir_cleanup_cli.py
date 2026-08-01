import unittest
from unittest.mock import Mock, patch

from deployment.appdir_cleanup_cli import (
    main,
)


class AppDirCleanupCliTests(
    unittest.TestCase
):
    @patch(
        "deployment.appdir_cleanup_cli."
        "AppDirCleanup"
    )
    def test_cleanup_returns_zero(
        self,
        cleanup_class,
    ):
        report = Mock()
        report.appdir_path = "/tmp/AppDir"
        report.scanned_count = 3
        report.removed_count = 3
        report.removed_size_bytes = 100
        cleanup_class.return_value.cleanup.return_value = (
            report
        )

        with patch("builtins.print"):
            code = main([])

        self.assertEqual(code, 0)

    @patch(
        "deployment.appdir_cleanup_cli."
        "AppDirCleanup"
    )
    def test_scan_only_returns_zero(
        self,
        cleanup_class,
    ):
        cleanup_class.return_value.scan.return_value = (
            ()
        )
        cleanup_class.return_value.appdir_path = (
            "/tmp/AppDir"
        )

        with patch("builtins.print"):
            code = main(["--scan-only"])

        self.assertEqual(code, 0)

    @patch(
        "deployment.appdir_cleanup_cli."
        "AppDirCleanup"
    )
    def test_failure_returns_one(
        self,
        cleanup_class,
    ):
        cleanup_class.return_value.cleanup.side_effect = (
            RuntimeError("broken")
        )

        with patch("sys.stderr"):
            code = main([])

        self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
