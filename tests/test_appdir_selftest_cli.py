import unittest
from unittest.mock import Mock, patch

from deployment.appdir_selftest_cli import main


class AppDirSelfTestCliTests(
    unittest.TestCase
):
    @patch(
        "deployment.appdir_selftest_cli."
        "AppDirRuntimeValidator"
    )
    def test_success_returns_zero(
        self,
        validator_class,
    ):
        report = Mock()
        report.ok = True
        report.errors = ()
        report.warnings = ()
        report.checks = ()
        validator_class.return_value.validate.return_value = (
            report
        )

        with patch("builtins.print"):
            code = main([])

        self.assertEqual(code, 0)

    @patch(
        "deployment.appdir_selftest_cli."
        "AppDirRuntimeValidator"
    )
    def test_failure_returns_one(
        self,
        validator_class,
    ):
        report = Mock()
        report.ok = False
        report.errors = (Mock(),)
        report.warnings = ()
        report.checks = ()
        validator_class.return_value.validate.return_value = (
            report
        )

        with patch("builtins.print"):
            code = main([])

        self.assertEqual(code, 1)

    @patch(
        "deployment.appdir_selftest_cli."
        "AppDirRuntimeValidator"
    )
    def test_strict_warning_returns_two(
        self,
        validator_class,
    ):
        report = Mock()
        report.ok = True
        report.errors = ()
        report.warnings = (Mock(),)
        report.checks = ()
        validator_class.return_value.validate.return_value = (
            report
        )

        with patch("builtins.print"):
            code = main(
                ["--strict-warnings"]
            )

        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
