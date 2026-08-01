import unittest
from unittest.mock import Mock, patch

from deployment.installer_cli import main


class InstallerCliRealInstallTests(
    unittest.TestCase
):
    @patch(
        "deployment.installer_cli."
        "InstallerService"
    )
    @patch(
        "deployment.installer_cli."
        "require_system_privileges"
    )
    def test_install_invokes_service(
        self,
        privilege_mock,
        service_class,
    ):
        result = Mock()
        result.action = "install"
        result.application_dir = "/tmp/app"
        result.validation.ok = True
        service_class.return_value.install.return_value = (
            result
        )

        with patch("builtins.print"):
            code = main(
                [
                    "--mode",
                    "user",
                    "--action",
                    "install",
                    "--source",
                    "/tmp/release",
                    "--skip-dependencies",
                ]
            )

        self.assertEqual(code, 0)
        service_class.return_value.install.assert_called_once_with(
            "install",
            install_dependencies=False,
        )
        privilege_mock.assert_called_once_with(
            "user"
        )

    @patch(
        "deployment.installer_cli."
        "InstallerService"
    )
    @patch(
        "deployment.installer_cli."
        "require_system_privileges"
    )
    def test_service_failure_returns_one(
        self,
        privilege_mock,
        service_class,
    ):
        service_class.return_value.install.side_effect = (
            RuntimeError("broken")
        )

        with patch("sys.stderr"):
            code = main(
                [
                    "--action",
                    "upgrade",
                    "--source",
                    "/tmp/release",
                ]
            )

        self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
