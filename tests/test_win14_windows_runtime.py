from __future__ import annotations

import io
import json
import socket
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from app import windows_portable_launcher as launcher


class WindowsRuntimeTests(unittest.TestCase):
    def test_localhost_only(self):
        self.assertEqual(launcher.HOST, "127.0.0.1")

    def test_port_available_on_ephemeral_port(self):
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            self.assertFalse(launcher.port_available(port=sock.getsockname()[1]))

    def test_health_connection_failure(self):
        with patch.object(launcher, "urlopen", side_effect=OSError("offline")):
            self.assertFalse(launcher.backend_ready("http://127.0.0.1:8000/api/v1/health"))

    def test_health_requires_identity(self):
        for payload in ({"status": "ok"}, {"status": "bad", "service": "inwestor-backend"}, {}):
            response = io.BytesIO(json.dumps(payload).encode())
            response.status = 200
            with patch.object(launcher, "urlopen", return_value=response):
                self.assertFalse(launcher.backend_ready("http://localhost/health"))
        response = io.BytesIO(b'{"status":"ok","service":"inwestor-backend"}')
        response.status = 200
        with patch.object(launcher, "urlopen", return_value=response):
            self.assertTrue(launcher.backend_ready("http://localhost/health"))

    def test_busy_port_does_not_start_backend(self):
        with patch.object(launcher, "port_available", return_value=False), patch("app.config.ensure_user_directories"), patch("app.config.LOG_DIR", Path("/tmp")):
            self.assertEqual(launcher.run(), 2)

    def test_wait_fails_when_server_dies(self):
        with self.assertRaisesRegex(RuntimeError, "zakończył pracę"):
            launcher.wait_until_ready(SimpleNamespace(started=False), SimpleNamespace(is_alive=lambda: False), "http://localhost", timeout=1)

    def test_wait_fails_on_timeout(self):
        with patch.object(launcher.time, "monotonic", side_effect=[0, 2]):
            with self.assertRaisesRegex(RuntimeError, "Przekroczono"):
                launcher.wait_until_ready(SimpleNamespace(started=False), SimpleNamespace(is_alive=lambda: True), "http://localhost", timeout=1)

    def test_wait_succeeds_only_after_server_started_and_health(self):
        thread = SimpleNamespace(is_alive=lambda: True)
        with patch.object(launcher, "backend_ready", return_value=True) as health:
            launcher.wait_until_ready(SimpleNamespace(started=True), thread, "http://localhost", timeout=1)
            health.assert_called_once()

    def test_stop_sets_exit_and_joins(self):
        server = SimpleNamespace(should_exit=False)
        thread = MagicMock()
        thread.ident = 123
        thread.is_alive.return_value = False
        self.assertTrue(launcher.stop_server(server, thread))
        self.assertTrue(server.should_exit)
        thread.join.assert_called_once()

    def test_stop_timeout_does_not_block_forever(self):
        server = SimpleNamespace(should_exit=False)
        thread = MagicMock()
        thread.ident = 123
        thread.is_alive.return_value = True
        self.assertFalse(launcher.stop_server(server, thread, timeout=0.01))
        thread.join.assert_called_once_with(timeout=0.01)


if __name__ == "__main__":
    unittest.main()
