import unittest
from app.backend.routes.market_intelligence import router

class FinancialHealthRouteRC170h4c4Tests(unittest.TestCase):
    def test_route_registered(self):
        matches=[r for r in router.routes if getattr(r,"path","")=="/api/v1/market-intelligence/financial-health/{market}/{ticker}"]
        self.assertEqual(len(matches),1)
        route=matches[0]
        self.assertEqual(route.methods,{"GET"})
        self.assertEqual(route.operation_id,"market_intelligence.financial_health.get")
        self.assertIsNotNone(route.response_model)

if __name__=="__main__": unittest.main()
