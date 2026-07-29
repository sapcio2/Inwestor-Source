import unittest

from app.core.services.scanner_service import ScannerSnapshot
from app.core.services.watchlist_service import WatchlistItem
from app.intelligence.watchlist_intelligence import (
    WatchlistIntelligence,
)


def make_item(
    *,
    ticker="AAA",
    name="Alpha",
    current_price=90.0,
    signal="KUP 1",
    margin=25.0,
    upside=30.0,
    rating="ATRAKCYJNA",
    valuation_confidence=80,
):
    return WatchlistItem(
        id=1,
        ticker=ticker,
        name=name,
        market="GPW",
        currency="PLN",
        group_name="Test",
        sector="Technologia",
        index_name="",
        current_price=current_price,
        quote_time="2026-07-29T12:00:00",
        buy1=100.0,
        buy2=90.0,
        buy3=80.0,
        fair_value=120.0,
        fair_value_source="MANUAL",
        margin_of_safety_pct=margin,
        upside_pct=upside,
        valuation_confidence=valuation_confidence,
        valuation_rating=rating,
        valuation_created_at="2026-07-29T12:00:00",
        dividend_yield=None,
        next_dividend_ex_date="",
        next_dividend_payment_date="",
        stop_loss=70.0,
        take_profit=130.0,
        target_weight=5.0,
        notes="",
        enabled=True,
        signal=signal,
    )


def make_scan(
    *,
    ticker="AAA",
    score=80,
):
    return ScannerSnapshot(
        ticker=ticker,
        name=ticker,
        market="GPW",
        currency="PLN",
        provider_ticker=f"{ticker}.WA",
        scan_time="2026-07-29T12:00:00",
        price=90.0,
        ema20=88.0,
        ema50=85.0,
        ema200=80.0,
        rsi=55.0,
        macd=1.0,
        macd_signal=0.8,
        atr=2.0,
        volume_ratio=1.2,
        support=85.0,
        resistance=110.0,
        distance_support_pct=5.0,
        upside_resistance_pct=20.0,
        trend="WZROSTOWY",
        technical_score=score,
        scan_signal="KUP",
    )


class WatchlistIntelligenceTests(unittest.TestCase):

    def setUp(self):
        self.engine = WatchlistIntelligence()

    def test_strong_opportunity_receives_high_score(self):
        insight = self.engine.analyze_item(
            make_item(),
            scan=make_scan(),
        )

        self.assertGreaterEqual(insight.score, 75)
        self.assertEqual(insight.action, "KUP")
        self.assertEqual(insight.priority, "WYSOKI")
        self.assertEqual(insight.technical_score, 80)
        self.assertTrue(insight.reasons)

    def test_missing_data_is_safe_and_creates_warnings(self):
        item = make_item(
            current_price=0.0,
            signal="BRAK KURSU",
            margin=None,
            upside=None,
            rating="",
            valuation_confidence=None,
        )

        insight = self.engine.analyze_item(
            item,
            scan=None,
        )

        self.assertEqual(insight.score, 0)
        self.assertEqual(insight.confidence, 0)
        self.assertEqual(insight.action, "CZEKAJ")
        self.assertEqual(insight.priority, "NISKI")
        self.assertGreaterEqual(len(insight.warnings), 3)

    def test_warning_signal_overrides_positive_score_action(self):
        item = make_item(
            signal="STOP / WERYFIKUJ",
            margin=35.0,
            upside=40.0,
        )

        insight = self.engine.analyze_item(
            item,
            scan=make_scan(score=95),
        )

        self.assertEqual(insight.action, "WERYFIKUJ")
        self.assertIn(
            "Sygnał ostrzegawczy: STOP / WERYFIKUJ.",
            insight.warnings,
        )

    def test_rank_items_orders_by_score(self):
        strong = make_item(
            ticker="STR",
            name="Strong",
            signal="KUP 2",
            margin=30.0,
            upside=35.0,
        )
        weak = make_item(
            ticker="WEA",
            name="Weak",
            signal="CZEKAJ",
            margin=-20.0,
            upside=-5.0,
            rating="DROGA",
            valuation_confidence=30,
        )

        ranking = self.engine.rank_items(
            [weak, strong],
            scans={
                "STR": make_scan(ticker="STR", score=90),
                "WEA": make_scan(ticker="WEA", score=25),
            },
        )

        self.assertEqual(
            [item.ticker for item in ranking.insights],
            ["STR", "WEA"],
        )
        self.assertEqual(
            ranking.best_opportunity.ticker,
            "STR",
        )
        self.assertEqual(
            ranking.strongest_signal.ticker,
            "STR",
        )
        self.assertGreater(ranking.average_score, 0)

    def test_empty_ranking_has_safe_defaults(self):
        ranking = self.engine.rank_items(
            [],
            scans={},
        )

        self.assertEqual(ranking.insights, [])
        self.assertIsNone(ranking.best_opportunity)
        self.assertIsNone(ranking.strongest_signal)
        self.assertEqual(ranking.average_score, 0)


if __name__ == "__main__":
    unittest.main()
