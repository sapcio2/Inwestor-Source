from __future__ import annotations

import unittest

from fastapi.testclient import TestClient

from app.backend.application import create_app
from app.backend.config import BackendSettings


class FakeAPI:
    def dashboard_snapshot(self, *, force_refresh=False):
        return {}

    def close(self):
        pass


class DecisionCenterAuthorizationTests(unittest.TestCase):
    def test_routes_require_authenticated_session(self):
        app = create_app(
            settings=BackendSettings(auth_required=True),
            api_factory=FakeAPI,
            initialize_runtime=False,
        )

        with TestClient(app) as client:
            listing = client.get("/api/v1/decision-center")
            item = client.get("/api/v1/decision-center/PKO")

        self.assertEqual(listing.status_code, 401)
        self.assertEqual(item.status_code, 401)
