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
        reasons=None,
        warnings=None,
    ):
        return SimpleNamespace(
            ticker=ticker,
            score=score,
            confidence=confidence,
            action=action,
            priority=priority,
            margin_of_safety_pct=margin,
            upside_pct=upside,
            reasons=list(reasons or []),
            warnings=list(warnings or []),
        )

    def test_score_stars_uses_five_levels(self):
        self.assertEqual(WatchlistTab._score_stars(91), "★★★★★")
        self.assertEqual(WatchlistTab._score_stars(61), "★★★★☆")
        self.assertEqual(WatchlistTab._score_stars(40), "★★☆☆☆")
        self.assertEqual(WatchlistTab._score_stars(0), "★☆☆☆☆")

    def test_formats_compact_ai_opportunities(self):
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
                    reasons=["Wysoki margines bezpieczeństwa."],
                    warnings=["Podwyższona zmienność."],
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

        result = WatchlistTab._format_intelligence_panel(ranking)

        self.assertIn("1. ★★★★★ AAA", result)
        self.assertIn("AI 91/100", result)
        self.assertIn("KUP", result)
        self.assertIn("WYSOKI", result)
        self.assertIn("Margin 24.5%", result)
        self.assertIn("Upside 31.2%", result)
        self.assertIn("Pewność 84%", result)
        self.assertIn("✓ Wysoki margines bezpieczeństwa.", result)
        self.assertIn("⚠ Podwyższona zmienność.", result)
        self.assertIn("2. ★★★★☆ BBB", result)
        self.assertIn("Średni AI Score Watchlisty: 72/100", result)

    def test_default_limit_keeps_panel_compact(self):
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

        result = WatchlistTab._format_intelligence_panel(ranking)

        self.assertIn("T1", result)
        self.assertIn("T2", result)
        self.assertIn("T3", result)
        self.assertNotIn("T4", result)

    def test_limits_reasons_and_warnings(self):
        ranking = SimpleNamespace(
            insights=[
                self._insight(
                    ticker="AAA",
                    score=80,
                    confidence=75,
                    action="KUP",
                    priority="WYSOKI",
                    margin=20.0,
                    upside=25.0,
                    reasons=["Powód pierwszy.", "Powód drugi."],
                    warnings=[
                        "Ostrzeżenie pierwsze.",
                        "Ostrzeżenie drugie.",
                    ],
                ),
            ],
            average_score=80,
        )

        result = WatchlistTab._format_intelligence_panel(
            ranking,
            explanation_limit=1,
        )

        self.assertIn("Powód pierwszy.", result)
        self.assertNotIn("Powód drugi.", result)
        self.assertIn("Ostrzeżenie pierwsze.", result)
        self.assertNotIn("Ostrzeżenie drugie.", result)

    def test_omits_empty_explanation_line(self):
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
        self.assertNotIn("Brak dodatkowego uzasadnienia.", result)

    def test_handles_empty_ranking(self):
        ranking = SimpleNamespace(insights=[], average_score=0)

        result = WatchlistTab._format_intelligence_panel(ranking)

        self.assertEqual(result, "Brak danych do analizy AI.")


if __name__ == "__main__":
    unittest.main()
