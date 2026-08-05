from __future__ import annotations

import unittest

from fastapi.testclient import TestClient

from app.backend.application import create_app
from app.backend.config import BackendSettings


class FakeAPI:
    def close(self) -> None:
        pass


class BackendFrontendTests(unittest.TestCase):
    def setUp(self) -> None:
        self.app = create_app(
            settings=BackendSettings(auth_required=False),
            api_factory=FakeAPI,
            initialize_runtime=False,
        )

    def test_root_serves_frontend(self) -> None:
        with TestClient(self.app) as client:
            response = client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn(
            "text/html",
            response.headers["content-type"],
        )
        self.assertIn(
            "Live Web Dashboard · Portfolio",
            response.text,
        )
        self.assertIn("AI Decision Center", response.text)
        self.assertIn("RC1.4.0a", response.text)
        self.assertIn(
            'src="/static/app.js"',
            response.text,
        )

    def test_stylesheet_is_available(self) -> None:
        with TestClient(self.app) as client:
            response = client.get("/static/styles.css")

        self.assertEqual(response.status_code, 200)
        self.assertIn(
            "text/css",
            response.headers["content-type"],
        )
        self.assertIn(".dashboard-grid", response.text)

    def test_javascript_is_available(self) -> None:
        with TestClient(self.app) as client:
            response = client.get("/static/app.js")

        self.assertEqual(response.status_code, 200)
        self.assertIn(
            "javascript",
            response.headers["content-type"],
        )
        self.assertIn(
            'dataset.inwestorFrontend = "ready"',
            response.text,
        )

    def test_static_missing_file_returns_404(self) -> None:
        with TestClient(self.app) as client:
            response = client.get("/static/missing.js")

        self.assertEqual(response.status_code, 404)

    def test_frontend_is_not_in_openapi(self) -> None:
        schema = self.app.openapi()

        self.assertNotIn("/", schema["paths"])
        self.assertNotIn("/static", schema["paths"])
