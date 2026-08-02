from __future__ import annotations

import unittest
from fastapi.testclient import TestClient
from app.backend.application import create_app
from app.backend.config import BackendSettings


class FakeAPI:
    def close(self):
        pass


class FrontendPortfolioUiTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app(
            settings=BackendSettings(auth_required=False),
            api_factory=FakeAPI,
            initialize_runtime=False,
        )

    def test_index_contains_portfolio_summary_and_filters(self):
        with TestClient(self.app) as client:
            response = client.get("/")
        self.assertEqual(response.status_code, 200)
        for element_id in (
            "portfolio-value", "portfolio-gain", "portfolio-cash",
            "portfolio-net-worth", "portfolio-search",
            "portfolio-market-filter", "portfolio-account-filter",
            "portfolio-sector-filter", "portfolio-positions-body",
        ):
            self.assertIn(f'id="{element_id}"', response.text)
        self.assertIn("Live Web Dashboard · Portfolio", response.text)

    def test_portfolio_module_is_available(self):
        with TestClient(self.app) as client:
            response = client.get("/static/portfolio.js")
        self.assertEqual(response.status_code, 200)
        self.assertIn("class PortfolioView", response.text)
        self.assertIn("filteredPositions()", response.text)
        self.assertIn("changeSort(key)", response.text)
        self.assertIn("clearFilters()", response.text)

    def test_api_exports_portfolio_request(self):
        with TestClient(self.app) as client:
            response = client.get("/static/api.js")
        self.assertEqual(response.status_code, 200)
        self.assertIn('requestJson("/api/v1/portfolio")', response.text)
        self.assertIn("getPortfolio", response.text)

    def test_app_integrates_portfolio_and_realtime(self):
        with TestClient(self.app) as client:
            response = client.get("/static/app.js")
        self.assertEqual(response.status_code, 200)
        self.assertIn('from "./portfolio.js"', response.text)
        self.assertIn("getPortfolio()", response.text)
        self.assertIn('"portfolio.updated"', response.text)
        self.assertIn("portfolioView.setData", response.text)

    def test_styles_include_responsive_portfolio_table(self):
        with TestClient(self.app) as client:
            response = client.get("/static/styles.css")
        self.assertEqual(response.status_code, 200)
        self.assertIn(".portfolio-table", response.text)
        self.assertIn(".portfolio-toolbar", response.text)
        self.assertIn(".portfolio-summary-grid", response.text)
        self.assertIn("@media (max-width: 650px)", response.text)
