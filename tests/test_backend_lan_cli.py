from __future__ import annotations

import os
import unittest
from unittest.mock import patch

from deployment.backend_cli import main


class BackendLanCliTests(unittest.TestCase):
    @patch("deployment.backend_cli.uvicorn.run")
    def test_lan_mode_binds_all_network_interfaces(self, run):
        code = main(["--lan", "--port", "8123"])

        self.assertEqual(code, 0)
        run.assert_called_once_with(
            "app.backend.application:app",
            host="0.0.0.0",
            port=8123,
            reload=False,
            log_level="info",
        )

    @patch("deployment.backend_cli.uvicorn.run")
    def test_default_mode_remains_local_only(self, run):
        with patch.dict(os.environ, {}, clear=True):
            code = main([])

        self.assertEqual(code, 0)
        run.assert_called_once_with(
            "app.backend.application:app",
            host="127.0.0.1",
            port=8000,
            reload=False,
            log_level="info",
        )

    def test_lan_and_explicit_host_are_mutually_exclusive(self):
        with patch("sys.stderr"):
            code = main(
                [
                    "--lan",
                    "--host",
                    "192.168.0.30",
                    "--check",
                ]
            )

        self.assertEqual(code, 1)

    def test_lan_check_reports_network_access(self):
        lines: list[str] = []

        with patch("builtins.print", side_effect=lines.append):
            code = main(
                [
                    "--lan",
                    "--port",
                    "8123",
                    "--check",
                ]
            )

        self.assertEqual(code, 0)
        output = "\n".join(lines)
        self.assertIn("Tryb dostępu: LAN", output)
        self.assertIn("http://<adres-ip-komputera>:8123", output)

    @patch("deployment.backend_cli.uvicorn.run")
    def test_cli_preserves_non_server_environment_settings(self, run):
        environment = {
            "INWESTOR_AUTH_REQUIRED": "0",
            "INWESTOR_AUTH_COOKIE_NAME": "custom_session",
            "INWESTOR_AUTH_SESSION_HOURS": "24",
            "INWESTOR_AUTH_REMEMBER_SESSION_HOURS": "240",
            "INWESTOR_WEBSOCKET_MAX_CONNECTIONS": "321",
        }

        with patch.dict(os.environ, environment, clear=True):
            code = main(["--port", "8123"])

        self.assertEqual(code, 0)
        run.assert_called_once()
