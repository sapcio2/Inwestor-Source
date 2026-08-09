import unittest

from app.backend.routes.decision_center import router


class DecisionCenterRoutePrecedenceTests(unittest.TestCase):
    def test_composite_routes_precede_generic_ticker_route(self):
        paths = [getattr(route, "path", "") for route in router.routes]

        queue_path = "/api/v1/decision-center/composite-actions"
        details_path = "/api/v1/decision-center/composite-actions/{market}/{ticker}"
        ticker_path = "/api/v1/decision-center/{ticker}"

        self.assertIn(queue_path, paths)
        self.assertIn(details_path, paths)
        self.assertIn(ticker_path, paths)

        self.assertLess(paths.index(queue_path), paths.index(ticker_path))
        self.assertLess(paths.index(details_path), paths.index(ticker_path))

    def test_static_queue_route_is_unique(self):
        paths = [getattr(route, "path", "") for route in router.routes]
        queue_path = "/api/v1/decision-center/composite-actions"
        self.assertEqual(paths.count(queue_path), 1)


if __name__ == "__main__":
    unittest.main()
