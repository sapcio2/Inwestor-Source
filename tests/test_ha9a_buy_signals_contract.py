from __future__ import annotations

from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class HA9aBuySignalsContractTests(unittest.TestCase):
    def test_route_contract_is_read_only_and_does_not_export_levels(self):
        source = (ROOT / "app/backend/routes/home_assistant.py").read_text(encoding="utf-8")
        self.assertIn('"/buy-signals"', source)
        self.assertIn('operation_id="home_assistant.buy_signals"', source)
        self.assertIn('api.watchlist_items(enabled_only=True, user_id=int(source_user_id))', source)
        self.assertIn('signal not in {"KUP 1", "KUP 2", "KUP 3"}', source)
        self.assertNotIn('@router.post(\n    "/buy-signals"', source)
        self.assertNotIn('@router.put(\n    "/buy-signals"', source)
        self.assertNotIn('@router.patch(\n    "/buy-signals"', source)
        self.assertNotIn('@router.delete(\n    "/buy-signals"', source)

    def test_schema_contains_only_safe_signal_fields(self):
        source = (ROOT / "app/backend/schemas.py").read_text(encoding="utf-8")
        start = source.index("class HomeAssistantBuySignalItem")
        end = source.index("class HomeAssistantBuySignalsResponse", start)
        item = source[start:end]
        for required in ("ticker: str", "name: str", "market: str", "currency: str", "current_price: float", "quote_time: str", 'signal: Literal["KUP 1", "KUP 2", "KUP 3"]'):
            self.assertIn(required, item)
        for forbidden in ("buy1", "buy2", "buy3", "stop_loss", "take_profit", "target_weight", "notes", "fair_value"):
            self.assertNotIn(forbidden, item)

    def test_backend_protocol_declares_user_scoped_watchlist(self):
        source = (ROOT / "app/backend/dependencies.py").read_text(encoding="utf-8")
        start = source.index("    def watchlist_items(")
        end = source.index("    def watchlist_item(", start)
        block = source[start:end]
        self.assertIn("user_id: int | None = None", block)


if __name__ == "__main__":
    unittest.main()
