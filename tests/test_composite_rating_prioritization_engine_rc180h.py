import unittest

from app.backend.composite_rating_prioritization import prioritize_composite_rating_universe


class T(unittest.TestCase):
    def test_actions(self):
        import app.backend.composite_rating_prioritization as m

        original = m.rank_composite_rating_universe
        try:
            m.rank_composite_rating_universe = lambda *args, **kwargs: {
                "items": [
                    {
                        "market": "USA",
                        "ticker": "TOP",
                        "name": "Top",
                        "score": 80.0,
                        "coverage_pct": 100.0,
                        "confidence_pct": 80.0,
                        "quality_score": 70.0,
                    },
                    {
                        "market": "USA",
                        "ticker": "WATCH",
                        "name": "Watch",
                        "score": 60.0,
                        "coverage_pct": 100.0,
                        "confidence_pct": 60.0,
                        "quality_score": 55.0,
                    },
                    {
                        "market": "USA",
                        "ticker": "WAIT",
                        "name": "Wait",
                        "score": 45.0,
                        "coverage_pct": 100.0,
                        "confidence_pct": 60.0,
                        "quality_score": 50.0,
                    },
                    {
                        "market": "USA",
                        "ticker": "AVOID",
                        "name": "Insufficient data",
                        "score": 25.0,
                        "coverage_pct": 40.0,
                        "confidence_pct": 35.0,
                        "quality_score": 20.0,
                    },
                ],
                "count": 4,
                "universe_count": 4,
                "error_count": 0,
                "errors": [],
                "min_coverage_pct": 0.0,
                "limit": 100,
            }

            result = prioritize_composite_rating_universe(
                None,
                [],
                limit=100,
                min_coverage_pct=0.0,
            )

            actions = {item["ticker"]: item["priority_action"] for item in result["items"]}
            self.assertEqual(
                actions,
                {
                    "TOP": "TOP_PICK",
                    "WATCH": "WATCH",
                    "WAIT": "WAIT",
                    # RC1.8.0p: weak evidence is not a negative company judgement.
                    # Insufficient data must remain a WAIT / preliminary state.
                    "AVOID": "WAIT",
                },
            )
        finally:
            m.rank_composite_rating_universe = original


if __name__ == "__main__":
    unittest.main()
