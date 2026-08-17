from __future__ import annotations

import unittest

from fastapi.testclient import TestClient

from app.backend.application import create_app
from app.backend.config import BackendSettings


class FakeAPI:
    def close(self):
        pass


class FrontendStabilizationTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app(
            settings=BackendSettings(auth_required=False),
            api_factory=FakeAPI,
            initialize_runtime=False,
        )

    def test_api_reads_response_body_only_once(self):
        with TestClient(self.app) as client:
            response = client.get("/static/api.js")

        self.assertEqual(response.status_code, 200)
        self.assertIn(
            "const raw = await response.text()",
            response.text,
        )
        self.assertIn("JSON.parse(raw)", response.text)
        self.assertNotIn("await response.json()", response.text)
        self.assertIn("error.path = path", response.text)

    def test_api_has_stable_error_detail_parser(self):
        with TestClient(self.app) as client:
            response = client.get("/static/api.js")

        self.assertIn("function errorDetail(body)", response.text)
        self.assertIn('typeof body.detail === "string"', response.text)
        self.assertIn("JSON.stringify(body.detail)", response.text)

    def test_app_preserves_partial_successes(self):
        with TestClient(self.app) as client:
            response = client.get("/static/app.js")

        self.assertEqual(response.status_code, 200)
        self.assertIn("const settledPromises = requests.map(([name, promise]) =>", response.text)
        self.assertIn("state[name] = value;", response.text)
        self.assertIn("const progressiveResults = await Promise.all(settledPromises);", response.text)
        self.assertIn("Część danych niedostępna", response.text)
        self.assertIn("successes > 0", response.text)

    def test_error_banner_is_accessible(self):
        with TestClient(self.app) as client:
            response = client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn(
            'id="dashboard-error" class="alert" role="status" '
            'aria-live="polite"',
            response.text,
        )
        self.assertIn("RC1.1.0c", response.text)
