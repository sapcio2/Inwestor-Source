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
        technical_score=None,
        valuation_rating="",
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
            technical_score=technical_score,
            valuation_rating=valuation_rating,
            reasons=list(reasons or []),
            warnings=list(warnings or []),
        )

    def test_score_stars_uses_five_levels(self):
        self.assertEqual(WatchlistTab._score_stars(91), "★★★★★")
        self.assertEqual(WatchlistTab._score_stars(61), "★★★★☆")
        self.assertEqual(WatchlistTab._score_stars(40), "★★☆☆☆")
        self.assertEqual(WatchlistTab._score_stars(0), "★☆☆☆☆")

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
                    technical_score=78,
                    valuation_rating="ATRAKCYJNA",
                    reasons=[
                        "Wysoki margines bezpieczeństwa.",
                        "Mocny wynik techniczny.",
                    ],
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
                    technical_score=None,
                    valuation_rating="NEUTRALNA",
                ),
            ],
            average_score=72,
        )

        result = WatchlistTab._format_intelligence_panel(
            ranking,
            limit=5,
        )

        self.assertIn("1. ★★★★★ AAA", result)
        self.assertIn("AI Score 91/100", result)
        self.assertIn("Priorytet WYSOKI", result)
        self.assertIn("Margin 24.5%", result)
        self.assertIn("Upside 31.2%", result)
        self.assertIn("Pewność 84%", result)
        self.assertIn("Technika 78/100", result)
        self.assertIn("Wycena ATRAKCYJNA", result)
        self.assertIn("✓ Wysoki margines bezpieczeństwa.", result)
        self.assertIn("⚠ Podwyższona zmienność.", result)
        self.assertIn("2. ★★★★☆ BBB", result)
        self.assertIn("Technika —", result)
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
                    reasons=[
                        "Powód pierwszy.",
                        "Powód drugi.",
                        "Powód trzeci.",
                    ],
                    warnings=[
                        "Ostrzeżenie pierwsze.",
                        "Ostrzeżenie drugie.",
                        "Ostrzeżenie trzecie.",
                    ],
                ),
            ],
            average_score=80,
        )

        result = WatchlistTab._format_intelligence_panel(
            ranking,
            explanation_limit=2,
        )

        self.assertIn("Powód pierwszy.", result)
        self.assertIn("Powód drugi.", result)
        self.assertNotIn("Powód trzeci.", result)
        self.assertIn("Ostrzeżenie pierwsze.", result)
        self.assertIn("Ostrzeżenie drugie.", result)
        self.assertNotIn("Ostrzeżenie trzecie.", result)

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
        self.assertIn("Brak dodatkowego uzasadnienia.", result)

    def test_handles_empty_ranking(self):
        ranking = SimpleNamespace(
            insights=[],
            average_score=0,
        )

        result = WatchlistTab._format_intelligence_panel(ranking)

        self.assertEqual(result, "Brak danych do analizy AI.")


if __name__ == "__main__":
    unittest.main()
