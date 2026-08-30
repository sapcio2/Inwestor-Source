
import inspect
import unittest

from app.backend.routes import home_assistant


class HA7eHistoryContractTests(unittest.TestCase):
    def test_route_is_read_only_get_and_has_no_sync_route(self):
        paths = {
            route.path: sorted(route.methods or [])
            for route in home_assistant.router.routes
        }
        path = "/api/v1/home-assistant/history/{ticker}"
        self.assertIn(path, paths)
        self.assertEqual(paths[path], ["GET"])
        self.assertNotIn("/api/v1/home-assistant/history/{ticker}/sync", paths)

    def test_implementation_reads_local_history_and_checks_shared_portfolio(self):
        source = inspect.getsource(home_assistant.home_assistant_price_history)
        self.assertIn("home_assistant_source_user_id", source)
        self.assertIn("portfolio_summary", source)
        self.assertIn("_ha_history_find_portfolio_instrument", source)
        self.assertIn("_ha_history_read_local", source)

    def test_local_reader_contains_no_market_sync_call(self):
        source = inspect.getsource(home_assistant._ha_history_read_local)
        lowered = source.lower()
        self.assertIn("instrument_price_history", lowered)
        self.assertNotIn("yfinance", lowered)
        self.assertNotIn("sync_instrument_history", lowered)
        self.assertNotIn("refresh", lowered)


if __name__ == "__main__":
    unittest.main()
