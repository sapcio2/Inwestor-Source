from __future__ import annotations

import unittest
from types import SimpleNamespace
from unittest.mock import patch

from app.core.services.scanner_service import ScannerSnapshot
from app.intelligence.portfolio_intelligence import PortfolioIntelligence
from app.intelligence.watchlist_intelligence import WatchlistIntelligence


def make_scan(
    *,
    ticker: str,
    market: str,
    name: str,
    score: int,
) -> ScannerSnapshot:
    return ScannerSnapshot(
        ticker=ticker,
        name=name,
        market=market,
        currency="PLN" if market == "GPW" else "USD",
        provider_ticker=f"{ticker}.WA" if market == "GPW" else ticker,
        scan_time="2026-07-31T12:00:00",
        price=100.0,
        ema20=99.0,
        ema50=98.0,
        ema200=90.0,
        rsi=55.0,
        macd=1.0,
        macd_signal=0.8,
        atr=2.0,
        volume_ratio=1.2,
        support=95.0,
        resistance=110.0,
        distance_support_pct=5.0,
        upside_resistance_pct=10.0,
        trend="WZROSTOWY",
        technical_score=score,
        scan_signal="OBSERWUJ / KUP",
    )


def make_position(
    *,
    ticker: str,
    market: str,
) -> SimpleNamespace:
    return SimpleNamespace(
        ticker=ticker,
        market=market,
        position_weight=5.0,
        profit_loss_pct=2.0,
    )


def make_watchlist_item(
    *,
    ticker: str,
    market: str,
    name: str,
) -> SimpleNamespace:
    return SimpleNamespace(
        ticker=ticker,
        market=market,
        name=name,
        margin_of_safety_pct=20.0,
        upside_pct=25.0,
        valuation_rating="ATRAKCYJNA",
        valuation_confidence=80,
        current_price=100.0,
        signal="KUP 1",
    )


class PortfolioIntelligenceMultiMarketTests(unittest.TestCase):
    @patch(
        "app.intelligence.portfolio_intelligence."
        "scanner_service.get_scans_by_identity"
    )
    def test_portfolio_uses_market_and_ticker_identity(
        self,
        get_scans,
    ):
        get_scans.return_value = {
            "GPW:BDX": make_scan(
                ticker="BDX",
                market="GPW",
                name="Budimex",
                score=85,
            ),
            "USA:BDX": make_scan(
                ticker="BDX",
                market="USA",
                name="Becton Dickinson",
                score=35,
            ),
        }

        positions = [
            make_position(ticker="BDX", market="GPW"),
            make_position(ticker="BDX", market="USA"),
        ]

        insights = PortfolioIntelligence().analyze_portfolio(
            positions
        )

        requested = list(get_scans.call_args.args[0])
        self.assertEqual(
            requested,
            [
                ("GPW", "BDX"),
                ("USA", "BDX"),
            ],
        )

        self.assertEqual(
            {item.technical_score for item in insights},
            {35, 85},
        )

    @patch(
        "app.intelligence.portfolio_intelligence."
        "scanner_service.get_scans_by_identity"
    )
    def test_portfolio_identity_specific_trend_override(
        self,
        get_scans,
    ):
        get_scans.return_value = {}

        positions = [
            make_position(ticker="BDX", market="GPW"),
            make_position(ticker="BDX", market="USA"),
        ]

        insights = PortfolioIntelligence().analyze_portfolio(
            positions,
            trends={
                "GPW:BDX": "UP",
                "USA:BDX": "DOWN",
            },
        )

        self.assertEqual(
            {item.trend for item in insights},
            {"UP", "DOWN"},
        )


class WatchlistIntelligenceMultiMarketTests(unittest.TestCase):
    @patch(
        "app.intelligence.watchlist_intelligence."
        "scanner_service.get_scans_by_identity"
    )
    def test_watchlist_uses_market_and_ticker_identity(
        self,
        get_scans,
    ):
        get_scans.return_value = {
            "GPW:BDX": make_scan(
                ticker="BDX",
                market="GPW",
                name="Budimex",
                score=90,
            ),
            "USA:BDX": make_scan(
                ticker="BDX",
                market="USA",
                name="Becton Dickinson",
                score=20,
            ),
        }

        items = [
            make_watchlist_item(
                ticker="BDX",
                market="GPW",
                name="Budimex",
            ),
            make_watchlist_item(
                ticker="BDX",
                market="USA",
                name="Becton Dickinson",
            ),
        ]

        ranking = WatchlistIntelligence().rank_items(items)

        requested = list(get_scans.call_args.args[0])
        self.assertEqual(
            requested,
            [
                ("GPW", "BDX"),
                ("USA", "BDX"),
            ],
        )

        scores = {
            item.name: item.technical_score
            for item in ranking.insights
        }
        self.assertEqual(
            scores,
            {
                "Budimex": 90,
                "Becton Dickinson": 20,
            },
        )

    def test_watchlist_keeps_legacy_ticker_keyed_scans(self):
        item = make_watchlist_item(
            ticker="PZU",
            market="GPW",
            name="PZU",
        )
        scan = make_scan(
            ticker="PZU",
            market="GPW",
            name="PZU",
            score=80,
        )

        ranking = WatchlistIntelligence().rank_items(
            [item],
            scans={"PZU": scan},
        )

        self.assertEqual(
            ranking.insights[0].technical_score,
            80,
        )


if __name__ == "__main__":
    unittest.main()
