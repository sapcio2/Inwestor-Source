import unittest
from types import SimpleNamespace

from app.ui.watchlist_tab import WatchlistTab


class WatchlistTabIntelligenceTests(unittest.TestCase):

    @staticmethod
    def _insight(
        *,
        ticker,
        score,
        confidence,
        action,
        priority,
        margin,
        upside,
    ):
        return SimpleNamespace(
            ticker=ticker,
            score=score,
            confidence=confidence,
            action=action,
            priority=priority,
            margin_of_safety_pct=margin,
            upside_pct=upside,
        )

    def test_formats_ranked_ai_opportunities(self):
        ranking = SimpleNamespace(
            insights=[
                self._insight(
                    ticker="AAA",
                    score=91,
                    confidence=84,
                    action="KUP",
                    priority="WYSOKI",
                    margin=24.5,
                    upside=31.2,
                ),
                self._insight(
                    ticker="BBB",
                    score=76,
                    confidence=68,
                    action="OBSERWUJ",
                    priority="NORMALNY",
                    margin=12.0,
                    upside=18.4,
                ),
            ],
            average_score=72,
        )

        result = WatchlistTab._format_intelligence_panel(
            ranking,
            limit=5,
        )

        self.assertIn("1. AAA", result)
        self.assertIn("AI Score 91/100", result)
        self.assertIn("KUP", result)
        self.assertIn("WYSOKI", result)
        self.assertIn("Margin 24.5%", result)
        self.assertIn("Upside 31.2%", result)
        self.assertIn("Pewność 84%", result)
        self.assertIn("2. BBB", result)
        self.assertIn(
            "Średni AI Score Watchlisty: 72/100",
            result,
        )

    def test_limits_number_of_displayed_insights(self):
        ranking = SimpleNamespace(
            insights=[
                self._insight(
                    ticker=f"T{number}",
                    score=80 - number,
                    confidence=70,
                    action="OBSERWUJ",
                    priority="NORMALNY",
                    margin=10.0,
                    upside=15.0,
                )
                for number in range(1, 7)
            ],
            average_score=75,
        )

        result = WatchlistTab._format_intelligence_panel(
            ranking,
            limit=3,
        )

        self.assertIn("T1", result)
        self.assertIn("T2", result)
        self.assertIn("T3", result)
        self.assertNotIn("T4", result)

    def test_handles_missing_margin_and_upside(self):
        ranking = SimpleNamespace(
            insights=[
                self._insight(
                    ticker="AAA",
                    score=40,
                    confidence=25,
                    action="CZEKAJ",
                    priority="NISKI",
                    margin=None,
                    upside=None,
                ),
            ],
            average_score=40,
        )

        result = WatchlistTab._format_intelligence_panel(ranking)

        self.assertIn("Margin —", result)
        self.assertIn("Upside —", result)

    def test_handles_empty_ranking(self):
        ranking = SimpleNamespace(
            insights=[],
            average_score=0,
        )

        result = WatchlistTab._format_intelligence_panel(ranking)

        self.assertEqual(result, "Brak danych do analizy AI.")


if __name__ == "__main__":
    unittest.main()
