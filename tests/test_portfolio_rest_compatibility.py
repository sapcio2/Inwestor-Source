from __future__ import annotations
import unittest
from fastapi.testclient import TestClient
from app.backend.application import create_app
from app.backend.config import BackendSettings

class Fake:
    def portfolio_summary(self, *, user_id=None):
        return {"summary":{"position_count":0,"value_pln":0.0,"gain_pln":0.0,"gain_pct":0.0,
                           "total_cash_pln":0.0,"reserved_cash_pln":0.0,"available_cash_pln":0.0,
                           "net_worth_pln":0.0},
                "cash":{"total":0.0,"reserved":0.0,"available":0.0,"accounts":[]},
                "allocation":{"markets":[],"sectors":[],"currencies":[],"account_types":[]},
                "positions":[]}
    def close(self): pass

class PortfolioRestCompatibilityTests(unittest.TestCase):
    def test_protected(self):
        app = create_app(settings=BackendSettings(auth_required=True), api_factory=Fake, initialize_runtime=False)
        with TestClient(app) as client:
            self.assertEqual(client.get("/api/v1/portfolio").status_code, 401)
    def test_operation_id(self):
        app = create_app(settings=BackendSettings(auth_required=False), api_factory=Fake, initialize_runtime=False)
        self.assertEqual(app.openapi()["paths"]["/api/v1/portfolio"]["get"]["operationId"], "portfolio.summary")
