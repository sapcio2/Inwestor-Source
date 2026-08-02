from __future__ import annotations
import unittest
from fastapi.testclient import TestClient
from app.backend.application import create_app
from app.backend.config import BackendSettings
class FakeAPI:
    def close(self): pass
class FrontendRestDashboardTests(unittest.TestCase):
    def setUp(self):
        self.app=create_app(settings=BackendSettings(auth_required=False),api_factory=FakeAPI,initialize_runtime=False)
    def test_index_contains_rest_dashboard_widgets(self):
        with TestClient(self.app) as client: response=client.get("/")
        for element_id in ("backend-status","websocket-connections","tasks-running","orders-active","refresh-dashboard"):
            self.assertIn(f'id="{element_id}"',response.text)
    def test_api_module_is_available(self):
        with TestClient(self.app) as client: response=client.get("/static/api.js")
        self.assertEqual(response.status_code,200)
        self.assertIn("/api/v1/dashboard/summary",response.text)
    def test_app_imports_api_module(self):
        with TestClient(self.app) as client: response=client.get("/static/app.js")
        self.assertIn('from "./api.js"',response.text)
