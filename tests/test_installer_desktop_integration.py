from pathlib import Path
import os
import tempfile
import unittest
from unittest.mock import patch

from app.services.installer_service import (
    InstallerService,
)


class InstallerDesktopIntegrationTests(
    unittest.TestCase
):
    def _installed_application(
        self,
        root: Path,
    ) -> Path:
        app = root / "installed"
        (app / "desktop").mkdir(parents=True)
        (app / "start_release.sh").write_text(
            "#!/bin/sh\n",
            encoding="utf-8",
        )
        (app / "desktop/inwestor.svg").write_text(
            "<svg/>",
            encoding="utf-8",
        )
        (app / "desktop/inwestor.desktop.in").write_text(
            "[Desktop Entry]\n"
            "Type=Application\n"
            "Name=@NAME@\n"
            "Exec=@EXEC@\n"
            "Icon=@ICON@\n"
            "Terminal=false\n"
            "Categories=Office;Finance;\n",
            encoding="utf-8",
        )
        return app

    def _service(
        self,
        root: Path,
        app: Path,
    ) -> InstallerService:
        source = root / "source"
        source.mkdir()
        return InstallerService(
            source,
            home=root / "home",
            application_dir=app,
        )

    @patch(
        "app.services.installer_service."
        "validate_desktop_entry",
        return_value=(True, "OK"),
    )
    @patch.object(
        InstallerService,
        "_run_optional_command",
        return_value=True,
    )
    def test_installs_launcher_icon_and_desktop(
        self,
        _command_mock,
        _validate_mock,
    ):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            app = self._installed_application(root)
            service = self._service(root, app)

            result = service.install_desktop_integration()

            self.assertTrue(result.launcher_path.is_file())
            self.assertTrue(
                os.access(
                    result.launcher_path,
                    os.X_OK,
                )
            )
            self.assertTrue(result.desktop_path.is_file())
            self.assertTrue(result.icon_path.is_file())

    @patch(
        "app.services.installer_service."
        "validate_desktop_entry",
        return_value=(True, "OK"),
    )
    @patch.object(
        InstallerService,
        "_run_optional_command",
        return_value=False,
    )
    def test_reinstall_replaces_existing_files(
        self,
        _command_mock,
        _validate_mock,
    ):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            app = self._installed_application(root)
            service = self._service(root, app)

            service.paths.launcher_path.parent.mkdir(
                parents=True,
                exist_ok=True,
            )
            service.paths.launcher_path.write_text(
                "old",
                encoding="utf-8",
            )

            service.install_desktop_integration()

            text = service.paths.launcher_path.read_text(
                encoding="utf-8"
            )
            self.assertIn("start_release.sh", text)
            self.assertNotEqual(text, "old")

    @patch(
        "app.services.installer_service."
        "validate_desktop_entry",
        return_value=(True, "OK"),
    )
    @patch.object(
        InstallerService,
        "_run_optional_command",
        return_value=True,
    )
    def test_validate_reports_complete_integration(
        self,
        _command_mock,
        _validate_mock,
    ):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            app = self._installed_application(root)
            service = self._service(root, app)
            service.install_desktop_integration()

            ok, errors = (
                service.validate_desktop_integration()
            )

            self.assertTrue(ok)
            self.assertEqual(errors, ())

    def test_missing_installed_application_is_rejected(
        self,
    ):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            service = self._service(
                root,
                root / "missing",
            )

            with self.assertRaises(
                FileNotFoundError
            ):
                service.install_desktop_integration()


if __name__ == "__main__":
    unittest.main()
