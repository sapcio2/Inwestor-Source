from pathlib import Path
import unittest


class FinancialHealthRESTWebContractRC170h4c5Tests(unittest.TestCase):
    def test_backend_route_and_schema_remain_available(self):
        routes=Path("app/backend/routes/market_intelligence.py").read_text()
        schemas=Path("app/backend/schemas.py").read_text()
        internal=Path("app/api/internal.py").read_text()

        self.assertIn('"/financial-health/{market}/{ticker}"',routes)
        self.assertIn("FinancialHealthSnapshotResponse",schemas)
        self.assertIn("market_intelligence_financial_health",internal)
        self.assertIn(
            'operation_id="market_intelligence.financial_health.get"',
            routes,
        )

    def test_frontend_calls_same_rest_contract(self):
        api=Path("app/frontend/api.js").read_text()
        self.assertIn(
            "/api/v1/market-intelligence/financial-health/",
            api,
        )


if __name__=="__main__":
    unittest.main()
