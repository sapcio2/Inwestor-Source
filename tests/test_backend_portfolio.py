from __future__ import annotations
import unittest
from fastapi.testclient import TestClient
from app.backend.application import create_app
from app.backend.config import BackendSettings

REPORT = {
    "summary": {"position_count": 1, "value_pln": 2500.0, "gain_pln": 500.0, "gain_pct": 25.0,
                "total_cash_pln": 1000.0, "reserved_cash_pln": 150.0,
                "available_cash_pln": 850.0, "net_worth_pln": 3500.0},
    "cash": {"total": 1000.0, "reserved": 150.0, "available": 850.0,
             "accounts": [{"account_number": "ACC-1", "total": 1000.0,
                           "reserved": 150.0, "available": 850.0}]},
    "allocation": {
        "markets": [{"name": "GPW", "value_pln": 2500.0, "weight_pct": 100.0}],
        "sectors": [{"name": "Przemysł", "value_pln": 2500.0, "weight_pct": 100.0}],
        "currencies": [{"name": "PLN", "value_pln": 2500.0, "weight_pct": 100.0}],
        "account_types": [{"name": "ZWYKŁY", "value_pln": 2500.0, "weight_pct": 100.0}],
    },
    "positions": [{
        "account_number": "ACC-1", "account_type": "ZWYKŁY", "ticker": "ABC",
        "ticker_full": "ABC.PL", "name": "ABC SA", "market": "GPW", "currency": "PLN",
        "shares": 100.0, "average_price": 20.0, "current_price": 25.0, "fx": 1.0,
        "cost_pln": 2000.0, "value_pln": 2500.0, "unrealized_pln": 500.0,
        "return_pct": 25.0, "realized_result": 0.0, "position_weight_pct": 100.0,
        "sector": "Przemysł", "liquidity_risk": "NORMALNE",
        "quote_time": "2026-08-02T10:00:00",
    }],
}

class Fake:
    closed = 0
    def portfolio_summary(self, *, user_id=None): return REPORT
    def close(self): type(self).closed += 1

class BackendPortfolioTests(unittest.TestCase):
    def setUp(self):
        Fake.closed = 0
        self.app = create_app(settings=BackendSettings(auth_required=False),
                              api_factory=Fake, initialize_runtime=False)
    def test_portfolio_returns_stable_contract(self):
        with TestClient(self.app) as client:
            response = client.get("/api/v1/portfolio")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(set(data), {"summary", "cash", "allocation", "positions"})
        self.assertEqual(data["summary"]["net_worth_pln"], 3500.0)
        self.assertEqual(data["positions"][0]["position_weight_pct"], 100.0)
    def test_resource_closed(self):
        with TestClient(self.app) as client:
            client.get("/api/v1/portfolio")
        self.assertEqual(Fake.closed, 1)
    def test_typed_openapi(self):
        schemas = self.app.openapi()["components"]["schemas"]
        self.assertIn("PortfolioResponse", schemas)
        self.assertIn("PortfolioPositionResponse", schemas)
        self.assertIn("PortfolioCashResponse", schemas)
