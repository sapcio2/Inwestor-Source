from __future__ import annotations

import unittest
from pathlib import Path
from types import SimpleNamespace

from app.backend.routes.home_assistant import home_assistant_entities

ROOT = Path(__file__).resolve().parents[1]
COMPONENT = ROOT / "integrations" / "home_assistant" / "custom_components" / "inwestor"


class API:
    def home_assistant_source_user_id(self, _reader):
        return 2

    def portfolio_summary(self, *, user_id):
        assert user_id == 2
        return {
            "summary": {"value_pln":10000,"net_worth_pln":12000,"available_cash_pln":2000,"gain_pln":500,"gain_pct":5,"position_count":1},
            "positions": [{"ticker":"AAPL","ticker_full":"AAPL.US","name":"Apple","market":"USA","currency":"USD","shares":10,"average_price":200,"current_price":230,"value_pln":9000,"unrealized_pln":900,"position_weight_pct":90,"sector":"Technology","quote_time":"2026-09-13"}],
        }

    def watchlist_items(self, *, enabled_only=True, user_id=None):
        return [{"ticker":"MSFT.US","name":"Microsoft","market":"USA","currency":"USD","current_price":510,"sector":"Technology","quote_time":"2026-09-13","group_name":"Ulubione","notes":"SECRET","buy1":480}]


class HA8cDashboardCompatibilityTests(unittest.TestCase):
    def test_backend_price_entities_expose_dashboard_contract(self):
        payload = home_assistant_entities(identity=SimpleNamespace(user={"id":4}), api=API())
        by_key = {row["entity_key"]: row for row in payload["entities"]}
        pos = by_key["inwestor_aapl_usa_price"]["attributes"]
        self.assertEqual(pos["entity_role"], "portfolio")
        self.assertEqual(pos["metric"], "price")
        self.assertEqual(pos["shares"], 10)
        self.assertEqual(pos["average_price"], 200)
        self.assertEqual(pos["current_price"], 230)
        self.assertEqual(pos["value_pln"], 9000)
        self.assertEqual(pos["unrealized_pln"], 900)
        self.assertEqual(pos["position_weight_pct"], 90)
        fav = by_key["inwestor_msft_usa_price"]["attributes"]
        self.assertEqual(fav["entity_role"], "watchlist")
        self.assertEqual(fav["metric"], "price")
        self.assertEqual(fav["current_price"], 510)
        self.assertNotIn("SECRET", repr(payload))
        self.assertNotIn("buy1", repr(payload))

    def test_runtime_has_history_cache_summary_and_online_sensor(self):
        const = (COMPONENT / "const.py").read_text()
        coordinator = (COMPONENT / "coordinator.py").read_text()
        sensor = (COMPONENT / "sensor.py").read_text()
        binary = (COMPONENT / "binary_sensor.py").read_text()
        self.assertIn('PLATFORMS = ["sensor", "binary_sensor"]', const)
        self.assertIn('HISTORY_ENDPOINT = "/api/v1/home-assistant/history/{ticker}"', const)
        self.assertIn("HISTORY_REFRESH_SECONDS = 1800", const)
        self.assertIn('attrs["price_history"]', coordinator)
        self.assertIn('attrs["price_history_count"]', coordinator)
        self.assertIn("asyncio.Semaphore(4)", coordinator)
        self.assertIn("inwestor:dashboard_summary", sensor)
        self.assertIn("inwestor:backend_online", binary)

    def test_history_is_only_attached_to_price_entities(self):
        coordinator = (COMPONENT / "coordinator.py").read_text()
        self.assertIn('str(attrs.get("metric") or "") == "price"', coordinator)
        self.assertIn('str(attrs.get("entity_role") or "") in {"portfolio", "watchlist"}', coordinator)


if __name__ == "__main__":
    unittest.main()
