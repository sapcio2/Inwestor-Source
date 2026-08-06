import unittest
from app.backend.routes.fair_value import router


class FairValueRoutePriorityRC160dTests(unittest.TestCase):
    def test_review_route_precedes_dynamic_market_ticker_route(self):
        paths = [route.path for route in router.routes]
        review = "/api/v1/fair-value/proposals/{proposal_id}/review"
        create = "/api/v1/fair-value/proposals/{market}/{ticker}"
        self.assertIn(review, paths)
        self.assertIn(create, paths)
        self.assertLess(paths.index(review), paths.index(create))


if __name__ == "__main__":
    unittest.main()
