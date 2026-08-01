import unittest
from unittest.mock import Mock, patch

from deployment.installer_cli import main


class InstallerCliTests(unittest.TestCase):
    @patch(
        "deployment.installer_cli."
        "installer_report"
    )
    @patch(
        "deployment.installer_cli."
        "require_system_privileges"
    )
    def test_ready_report_returns_zero(
        self,
        privilege_mock,
        report_mock,
    ):
        report = Mock()
        report.mode = "user"
        report.distribution = "Debian"
        report.python_version = "3.13"
        report.checks = ()
        report.ready = True
        report.paths.application_dir = "/tmp/app"
        report.paths.launcher_path = "/tmp/bin"
        report.paths.desktop_path = "/tmp/a.desktop"
        report.paths.icon_path = "/tmp/icon.svg"
        report_mock.return_value = report

        with patch("builtins.print"):
            code = main(["--mode", "user"])

        self.assertEqual(code, 0)
        privilege_mock.assert_called_once_with(
            "user"
        )

    @patch(
        "deployment.installer_cli."
        "require_system_privileges"
    )
    def test_privilege_failure_returns_one(
        self,
        privilege_mock,
    ):
        privilege_mock.side_effect = (
            PermissionError("sudo")
        )

        with patch("sys.stderr"):
            code = main(["--mode", "system"])

        self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
