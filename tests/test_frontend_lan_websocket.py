from __future__ import annotations

import unittest

from fastapi.testclient import TestClient

from app.backend.application import create_app
from app.backend.config import BackendSettings


class FakeAPI:
    def close(self):
        pass


class FrontendLanWebSocketTests(unittest.TestCase):
    def test_websocket_uses_current_browser_host(self):
        app = create_app(
            settings=BackendSettings(auth_required=False),
            api_factory=FakeAPI,
            initialize_runtime=False,
        )

        with TestClient(app) as client:
            response = client.get("/static/websocket.js")

        self.assertEqual(response.status_code, 200)
        self.assertIn("window.location.host", response.text)
        self.assertIn(
            'window.location.protocol === "https:"',
            response.text,
        )
        self.assertNotIn("127.0.0.1", response.text)
        self.assertNotIn("localhost", response.text)
