from types import SimpleNamespace
import unittest

from app.intelligence.action_recommendation_engine import (
    ActionRecommendationEngine,
)


class FakePurchaseService:
    def __init__(self, plan):
        self.plan = plan
        self.calls = []

    def get_purchase_plan(
        self,
        *,
        summary=None,
        positions=None,
        ranking=None,
    ):
        self.calls.append(
            {
                "summary": summary,
                "positions": positions,
                "ranking": ranking,
            }
        )
        return self.plan


class FakeWatchlistService:
    def __init__(self, item):
        self.item = item
        self.calls = []

    def get_item(self, ticker):
        self.calls.append(ticker)
        return self.item


class ActionRecommendationEngineTests(unittest.TestCase):
    def test_builds_ready_plan_from_existing_services(self):
        purchase = SimpleNamespace(
            ticker="PZU",
            quantity=40,
            amount_pln=2600.0,
            action="USTAW LIMIT",
            buy_strength=91,
            risk="LOW",
            reasons=["Silna okazja."],
            warnings=[],
        )
        watch = SimpleNamespace(
            ticker="PZU",
            buy1=67.0,
            buy2=65.3,
            buy3=64.8,
            stop_loss=61.9,
            take_profit=72.5,
        )
        insight = SimpleNamespace(
            ticker="PZU",
            confidence=84,
            buy_strength=91,
            risk="LOW",
            reasons=["Dodatnia ocena techniczna."],
            warnings=[],
        )
        ranking = SimpleNamespace(insights=[insight])

        purchase_service = FakePurchaseService(
            {"recommendations": [purchase]}
        )
        watchlist_service = FakeWatchlistService(watch)

        engine = ActionRecommendationEngine(
            purchase_service_instance=purchase_service,
            watchlist_service_instance=watchlist_service,
        )

        result = engine.build(
            "pzu",
            ranking=ranking,
        )

        self.assertEqual(result.ticker, "PZU")
        self.assertEqual(result.action, "KUP")
        self.assertEqual(result.status, "READY")
        self.assertEqual(result.suggested_quantity, 40)
        self.assertEqual(result.estimated_cost, 2600.0)
        self.assertEqual(result.entry_from, 64.8)
        self.assertEqual(result.entry_to, 67.0)
        self.assertEqual(result.max_entry, 67.0)
        self.assertEqual(result.stop_loss, 61.9)
        self.assertEqual(result.take_profit, 72.5)
        self.assertEqual(result.buy_strength, 91)
        self.assertEqual(result.confidence, 84)
        self.assertEqual(result.risk, "LOW")
        self.assertIn("Silna okazja.", result.reasons)
        self.assertIn(
            "Dodatnia ocena techniczna.",
            result.reasons,
        )
        self.assertEqual(result.warnings, ())
        self.assertEqual(watchlist_service.calls, ["PZU"])

    def test_uses_prebuilt_purchase_plan_without_second_service_call(self):
        purchase = {
            "ticker": "PZU",
            "quantity": 25,
            "amount_pln": 1625.0,
            "action": "USTAW LIMIT",
            "buy_strength": 80,
            "risk": "LOW",
        }
        watch = SimpleNamespace(
            buy1=67.0,
            buy2=65.5,
            buy3=64.8,
            stop_loss=61.9,
            take_profit=72.5,
        )
        purchase_service = FakePurchaseService(
            {"recommendations": []}
        )
        engine = ActionRecommendationEngine(
            purchase_service_instance=purchase_service,
            watchlist_service_instance=FakeWatchlistService(watch),
        )

        result = engine.build(
            "PZU",
            purchase_plan={"recommendations": [purchase]},
        )

        self.assertEqual(result.status, "READY")
        self.assertEqual(result.suggested_quantity, 25)
        self.assertEqual(purchase_service.calls, [])

    def test_missing_levels_returns_incomplete_without_guessing(self):
        purchase = {
            "ticker": "ABC",
            "quantity": 10,
            "amount_pln": 1000.0,
            "action": "OBSERWUJ",
            "buy_strength": 60,
            "risk": "MEDIUM",
            "reasons": [],
            "warnings": [],
        }

        engine = ActionRecommendationEngine(
            purchase_service_instance=FakePurchaseService(
                {"recommendations": [purchase]}
            ),
            watchlist_service_instance=FakeWatchlistService(
                None
            ),
        )

        result = engine.build("ABC")

        self.assertEqual(result.status, "INCOMPLETE")
        self.assertIsNone(result.entry_from)
        self.assertIsNone(result.entry_to)
        self.assertIsNone(result.max_entry)
        self.assertIsNone(result.stop_loss)
        self.assertIsNone(result.take_profit)
        self.assertIn(
            "Brak instrumentu na Watchliście.",
            result.warnings,
        )
        self.assertIn(
            "Brak pełnej strefy wejścia Buy1-Buy3.",
            result.warnings,
        )

    def test_blocked_action_stays_blocked(self):
        purchase = {
            "ticker": "XYZ",
            "quantity": 50,
            "amount_pln": 5000.0,
            "action": "NIE ZWIĘKSZAJ",
            "buy_strength": 85,
            "risk": "HIGH",
        }
        watch = SimpleNamespace(
            buy1=100.0,
            buy2=95.0,
            buy3=90.0,
            stop_loss=85.0,
            take_profit=115.0,
        )

        engine = ActionRecommendationEngine(
            purchase_service_instance=FakePurchaseService(
                {"recommendations": [purchase]}
            ),
            watchlist_service_instance=FakeWatchlistService(
                watch
            ),
        )

        result = engine.build("XYZ")

        self.assertEqual(result.status, "BLOCKED")
        self.assertEqual(result.action, "NIE ZWIĘKSZAJ")
        self.assertEqual(result.priority, 0)

    def test_blocked_status_ignores_high_quality_scores(self):
        priority = ActionRecommendationEngine._build_priority(
            status="BLOCKED",
            buy_strength=100,
            confidence=100,
        )

        self.assertEqual(priority, 0)

    def test_empty_ticker_is_rejected(self):
        engine = ActionRecommendationEngine(
            purchase_service_instance=FakePurchaseService({}),
            watchlist_service_instance=FakeWatchlistService(None),
        )

        with self.assertRaises(ValueError):
            engine.build("  ")


if __name__ == "__main__":
    unittest.main()
