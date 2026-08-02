from types import SimpleNamespace
import unittest

from app.intelligence.decision_item_builder import (
    DecisionItemBuilder,
)


class FakeWatchlistService:
    def __init__(self, items):
        self.items = items
        self.calls = []

    def get_items(self, *, enabled_only=True):
        self.calls.append(enabled_only)
        return self.items


class DecisionItemBuilderTests(unittest.TestCase):
    def test_merges_decision_ranking_position_and_watchlist(self):
        decisions = [
            SimpleNamespace(
                ticker="PZU",
                score=81,
                confidence=100,
                recommendation="KUP",
                explanation="Sygnał decyzji.",
            )
        ]
        ranking = SimpleNamespace(
            insights=[
                SimpleNamespace(
                    ticker="PZU",
                    score=85,
                    confidence=80,
                    risk="LOW",
                    buy_strength=85,
                    sell_strength=15,
                    reasons=["Trend wzrostowy."],
                    warnings=[],
                )
            ]
        )
        positions = [
            SimpleNamespace(
                ticker="PZU",
                name="PZU SA",
                market="GPW",
                current_price=67.35,
            )
        ]
        watchlist = [
            SimpleNamespace(
                ticker="PZU",
                name="PZU SA",
                market="GPW",
                current_price=67.30,
                fair_value=81.20,
                margin_of_safety_pct=20.56,
            )
        ]
        service = FakeWatchlistService(watchlist)
        builder = DecisionItemBuilder(
            watchlist_service_instance=service,
        )

        result = builder.build(
            decisions=decisions,
            ranking=ranking,
            positions=positions,
        )

        self.assertEqual(len(result), 1)
        item = result[0]
        self.assertEqual(item.ticker, "PZU")
        self.assertEqual(item.name, "PZU SA")
        self.assertEqual(item.market, "GPW")
        self.assertEqual(item.current_price, 67.35)
        self.assertEqual(item.fair_value, 81.20)
        self.assertAlmostEqual(
            item.margin_of_safety_pct,
            20.56,
        )
        self.assertEqual(item.buy_strength, 85)
        self.assertEqual(item.sell_strength, 15)
        self.assertEqual(item.score, 81)
        self.assertEqual(item.confidence, 100)
        self.assertEqual(service.calls, [False])

    def test_keeps_duplicate_tickers_for_separate_accounts(self):
        decisions = [
            SimpleNamespace(ticker="OPM", score=81),
            SimpleNamespace(ticker="OPM", score=80),
        ]
        ranking = SimpleNamespace(
            insights=[
                SimpleNamespace(
                    ticker="OPM",
                    buy_strength=70,
                    sell_strength=10,
                ),
                SimpleNamespace(
                    ticker="OPM",
                    buy_strength=60,
                    sell_strength=20,
                ),
            ]
        )
        positions = [
            SimpleNamespace(
                ticker="OPM",
                name="OPTeam",
                market="GPW",
                current_price=8.10,
                account_type="IKE",
            ),
            SimpleNamespace(
                ticker="OPM",
                name="OPTeam",
                market="GPW",
                current_price=8.10,
                account_type="ZWYKŁY",
            ),
        ]
        builder = DecisionItemBuilder(
            watchlist_service_instance=FakeWatchlistService(
                [
                    SimpleNamespace(
                        ticker="OPM",
                        name="OPTeam",
                        market="GPW",
                        current_price=8.10,
                        fair_value=10.0,
                        margin_of_safety_pct=23.46,
                    )
                ]
            ),
        )

        result = builder.build(
            decisions=decisions,
            ranking=ranking,
            positions=positions,
        )

        self.assertEqual(len(result), 2)
        self.assertEqual(
            [item.ticker for item in result],
            ["OPM", "OPM"],
        )
        self.assertEqual(
            [item.buy_strength for item in result],
            [70, 60],
        )
        self.assertEqual(
            [item.current_price for item in result],
            [8.10, 8.10],
        )

    def test_calculates_margin_when_snapshot_has_no_margin(self):
        builder = DecisionItemBuilder(
            watchlist_service_instance=FakeWatchlistService(
                [
                    SimpleNamespace(
                        ticker="AAA",
                        market="GPW",
                        current_price=100.0,
                        fair_value=125.0,
                        margin_of_safety_pct=None,
                    )
                ]
            ),
        )

        result = builder.build(
            ranking=SimpleNamespace(
                insights=[
                    SimpleNamespace(
                        ticker="AAA",
                        score=70,
                    )
                ]
            ),
        )

        self.assertAlmostEqual(
            result[0].margin_of_safety_pct,
            25.0,
        )


if __name__ == "__main__":
    unittest.main()
