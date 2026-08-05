from __future__ import annotations

import unittest

from fastapi.testclient import TestClient

from app.backend.application import create_app
from app.backend.config import BackendSettings


class FakeAPI:
    def close(self):
        pass


class PortfolioWebFoundationTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app(
            settings=BackendSettings(auth_required=False),
            api_factory=FakeAPI,
            initialize_runtime=False,
        )

    def test_portfolio_view_contains_foundation_sections(self):
        with TestClient(self.app) as client:
            response = client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn("RC1.4.0a", response.text)
        self.assertIn("Portfolio Web", response.text)
        for element_id in (
            "portfolio-largest-position",
            "portfolio-largest-weight",
            "portfolio-top3-weight",
            "portfolio-concentration-label",
            "portfolio-best-position",
            "portfolio-best-return",
            "portfolio-quotes-freshness",
            "portfolio-oldest-quote",
            "portfolio-account-allocation",
            "portfolio-currency-allocation",
        ):
            self.assertIn(f'id="{element_id}"', response.text)

    def test_portfolio_module_renders_insights_and_allocation(self):
        with TestClient(self.app) as client:
            response = client.get("/static/portfolio.js")

        self.assertEqual(response.status_code, 200)
        self.assertIn("renderInsights()", response.text)
        self.assertIn("top3Weight", response.text)
        self.assertIn("quoteTimes", response.text)
        self.assertIn('"portfolio-account-allocation"', response.text)
        self.assertIn('"portfolio-currency-allocation"', response.text)

    def test_styles_include_responsive_foundation(self):
        with TestClient(self.app) as client:
            response = client.get("/static/styles.css")

        self.assertEqual(response.status_code, 200)
        self.assertIn(".portfolio-insight-grid", response.text)
        self.assertIn(".portfolio-cash-card", response.text)
        self.assertIn("RC1.4.0a", response.text)

    def test_frontend_version_is_updated(self):
        with TestClient(self.app) as client:
            response = client.get("/static/app.js")

        self.assertEqual(response.status_code, 200)
        self.assertIn('version: "RC1.4.0a"', response.text)


if __name__ == "__main__":
    unittest.main()
