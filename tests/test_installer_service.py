from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from app.services.installer_service import (
    InstallMode,
    install_paths,
    installer_report,
    render_desktop_entry,
    require_system_privileges,
)


class InstallerServiceTests(unittest.TestCase):
    def test_user_paths_stay_under_home(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            paths = install_paths(
                InstallMode.USER,
                home=home,
            )

        self.assertEqual(
            paths.application_dir,
            home / ".local/opt/inwestor",
        )
        self.assertEqual(
            paths.launcher_path,
            home / ".local/bin/inwestor",
        )
        self.assertEqual(
            paths.user_data_dir,
            home / ".local/share/inwestor",
        )

    def test_system_paths_use_standard_locations(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            paths = install_paths(
                InstallMode.SYSTEM,
                home=home,
            )

        self.assertEqual(
            paths.application_dir,
            Path("/opt/inwestor"),
        )
        self.assertEqual(
            paths.launcher_path,
            Path("/usr/local/bin/inwestor"),
        )
        self.assertEqual(
            paths.user_config_dir,
            home / ".config/inwestor",
        )

    def test_report_contains_required_checks(self):
        report = installer_report(
            InstallMode.USER
        )
        names = {
            check.name
            for check in report.checks
        }

        self.assertIn(
            "python_version",
            names,
        )
        self.assertIn("venv", names)
        self.assertIn("tkinter", names)
        self.assertIn("sqlite3", names)

    def test_desktop_template_is_rendered(self):
        template = (
            "Name=@NAME@\n"
            "Exec=@EXEC@\n"
            "Icon=@ICON@\n"
        )
        result = render_desktop_entry(
            template,
            name="Inwestor 4.0 RC1",
            exec_path=Path(
                "/usr/local/bin/inwestor"
            ),
            icon_path=Path(
                "/usr/share/icons/inwestor.svg"
            ),
        )

        self.assertNotIn("@", result)
        self.assertIn(
            "Name=Inwestor 4.0 RC1",
            result,
        )

    @patch(
        "app.services.installer_service.os.geteuid",
        return_value=1000,
        create=True,
    )
    def test_system_mode_requires_root(
        self,
        _geteuid,
    ):
        with self.assertRaises(
            PermissionError
        ):
            require_system_privileges(
                InstallMode.SYSTEM
            )

    @patch(
        "app.services.installer_service.os.geteuid",
        return_value=1000,
        create=True,
    )
    def test_user_mode_does_not_require_root(
        self,
        _geteuid,
    ):
        require_system_privileges(
            InstallMode.USER
        )


if __name__ == "__main__":
    unittest.main()
