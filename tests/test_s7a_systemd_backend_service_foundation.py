from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

from app.services.systemd_backend_service import (
    SystemdBackendServiceConfig,
    render_systemd_backend_service,
    write_systemd_backend_service,
)
from deployment.systemd_backend_cli import main


class S7aSystemdBackendServiceFoundationTests(unittest.TestCase):
    def test_default_service_targets_inwestor_and_lan_backend(self):
        text = render_systemd_backend_service()

        self.assertIn("User=inwestor", text)
        self.assertIn("Environment=HOME=/var/lib/inwestor", text)
        self.assertIn(
            "WorkingDirectory=/opt/inwestor/AppDir/usr/lib/inwestor/application",
            text,
        )
        self.assertIn(
            "ExecStart=/opt/inwestor/AppDir/usr/bin/python3 "
            "-m deployment.backend_cli --lan --port 8000",
            text,
        )
        self.assertIn("Restart=on-failure", text)
        self.assertIn("WantedBy=multi-user.target", text)

    def test_service_uses_embedded_runtime_environment(self):
        text = render_systemd_backend_service()

        self.assertIn(
            "Environment=PYTHONHOME=/opt/inwestor/AppDir/usr",
            text,
        )
        self.assertIn("Environment=PYTHONNOUSERSITE=1", text)
        self.assertIn(
            "Environment=LD_LIBRARY_PATH=/opt/inwestor/AppDir/usr/lib",
            text,
        )
        self.assertIn(
            "Environment=PYTHONPATH="
            "/opt/inwestor/AppDir/usr/lib/inwestor/python3.13/site-packages:"
            "/opt/inwestor/AppDir/usr/lib/inwestor/application",
            text,
        )

    def test_custom_user_and_home_are_supported(self):
        text = render_systemd_backend_service(
            SystemdBackendServiceConfig(
                user="inwestorvm",
                home=Path("/srv/inwestor-home"),
                port=8123,
            )
        )

        self.assertIn("User=inwestorvm", text)
        self.assertIn("Environment=HOME=/srv/inwestor-home", text)
        self.assertIn("--lan --port 8123", text)

    def test_invalid_user_is_rejected(self):
        with self.assertRaises(ValueError):
            render_systemd_backend_service(
                SystemdBackendServiceConfig(user="bad user")
            )

    def test_invalid_port_is_rejected(self):
        with self.assertRaises(ValueError):
            render_systemd_backend_service(
                SystemdBackendServiceConfig(port=70000)
            )

    def test_writer_creates_unit(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "inwestor-backend.service"
            path = write_systemd_backend_service(output)
            self.assertEqual(path, output)
            self.assertTrue(output.is_file())
            self.assertIn("[Service]", output.read_text(encoding="utf-8"))

    def test_cli_check(self):
        self.assertEqual(
            main(["--user", "sapcio2", "--port", "8000", "--check"]),
            0,
        )

    def test_cli_writes_requested_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "inwestor-backend.service"
            code = main(
                [
                    "--user",
                    "sapcio2",
                    "--output",
                    str(output),
                ]
            )
            self.assertEqual(code, 0)
            self.assertTrue(output.is_file())
            self.assertIn(
                "User=sapcio2",
                output.read_text(encoding="utf-8"),
            )


if __name__ == "__main__":
    unittest.main()
