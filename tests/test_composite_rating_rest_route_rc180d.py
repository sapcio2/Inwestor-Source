import unittest
from app.backend.routes.market_intelligence import router

class CompositeRatingRestRouteRC180dTests(unittest.TestCase):
    def test_route_is_registered(self):
        matches = [
            route for route in router.routes
            if getattr(route, "path", "") ==
            "/api/v1/market-intelligence/composite-rating/{market}/{ticker}"
        ]
        self.assertEqual(len(matches), 1)
        route = matches[0]
        self.assertEqual(route.methods, {"GET"})
        self.assertEqual(route.operation_id, "market_intelligence.composite_rating.get")
        self.assertIsNotNone(route.response_model)

if __name__ == "__main__":
    unittest.main()
