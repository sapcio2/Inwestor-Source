from __future__ import annotations

import unittest

from fastapi.testclient import TestClient

from app.backend.application import create_app
from app.backend.config import BackendSettings


class FakeAPI:
    def close(self):
        pass


class FrontendWebSocketDashboardTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app(
            settings=BackendSettings(auth_required=False),
            api_factory=FakeAPI,
            initialize_runtime=False,
        )

    def test_websocket_module_is_available(self):
        with TestClient(self.app) as client:
            response = client.get("/static/websocket.js")

        self.assertEqual(response.status_code, 200)
        self.assertIn("class RealtimeClient", response.text)
        self.assertIn("/api/v1/ws", response.text)
        self.assertIn("system.ping", response.text)
        self.assertIn("reconnectDelayMs", response.text)

    def test_app_uses_realtime_client(self):
        with TestClient(self.app) as client:
            response = client.get("/static/app.js")

        self.assertEqual(response.status_code, 200)
        self.assertIn('from "./websocket.js"', response.text)
        self.assertIn("orders.created", response.text)
        self.assertIn("task.finished", response.text)
        self.assertIn("realtime.connect()", response.text)

    def test_index_contains_realtime_widgets(self):
        with TestClient(self.app) as client:
            response = client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn('id="realtime-state"', response.text)
        self.assertIn('id="recent-events"', response.text)
        self.assertIn("Live Web Dashboard · Portfolio", response.text)

    def test_styles_include_event_rows(self):
        with TestClient(self.app) as client:
            response = client.get("/static/styles.css")

        self.assertEqual(response.status_code, 200)
        self.assertIn(".event-row", response.text)
        self.assertIn(".events-card", response.text)
