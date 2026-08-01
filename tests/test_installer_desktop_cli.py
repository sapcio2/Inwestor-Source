import unittest
from unittest.mock import Mock, patch

from deployment.installer_cli import main


class InstallerDesktopCliTests(unittest.TestCase):
    @patch(
        "deployment.installer_cli.InstallerService"
    )
    @patch(
        "deployment.installer_cli."
        "require_system_privileges"
    )
    def test_desktop_flag_runs_integration(
        self,
        _privilege_mock,
        service_class,
    ):
        result = Mock()
        result.validation.ok = True
        result.action = "install"
        result.application_dir = "/tmp/app"

        desktop = Mock()
        desktop.launcher_path = "/tmp/bin/inwestor"
        desktop.desktop_path = "/tmp/inwestor.desktop"
        desktop.icon_path = "/tmp/inwestor.svg"

        service_class.return_value.install.return_value = result
        service_class.return_value.install_desktop_integration.return_value = desktop

        with patch("builtins.print"):
            code = main(
                [
                    "--action",
                    "install",
                    "--source",
                    "/tmp/release",
                    "--skip-dependencies",
                    "--desktop-integration",
                ]
            )

        self.assertEqual(code, 0)
        service_class.return_value.install_desktop_integration.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
