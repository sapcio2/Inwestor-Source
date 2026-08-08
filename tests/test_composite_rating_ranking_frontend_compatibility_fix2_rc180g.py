from pathlib import Path
import unittest


class CompositeRatingRankingFrontendCompatibilityFix2RC180gTests(unittest.TestCase):
    def test_legacy_composite_function_precedes_ranking_function(self):
        source = Path("app/frontend/api.js").read_text()
        legacy = source.index("function getCompositeRating(market, ticker)")
        ranking = source.index("function getCompositeRatingRanking")
        self.assertLess(legacy, ranking)

    def test_app_import_keeps_legacy_prefix_and_ranking_api(self):
        source = Path("app/frontend/app.js").read_text()
        self.assertIn(
            'import { getCompositeRating, getCashReserveSetting, saveCashReserveSetting,',
            source,
        )
        self.assertIn("getCompositeRatingRanking", source)
        self.assertIn("await getCompositeRatingRanking({market,limit,minCoveragePct})", source)


if __name__ == "__main__":
    unittest.main()
