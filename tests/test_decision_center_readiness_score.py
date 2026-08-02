from types import SimpleNamespace
import unittest

from app.backend.decision_center import build_decision_center_response


class DecisionCenterReadinessScoreTests(unittest.TestCase):
    def _snapshot(self, recommendation):
        return SimpleNamespace(
            recommendation=recommendation,
            ranking=SimpleNamespace(
                portfolio_score=58,
                priority="Obserwuj portfel.",
                insights=[],
            ),
            decisions=[],
        )

    def test_maps_daily_recommendation_score_to_readiness_score(self):
        response = build_decision_center_response(
            self._snapshot(
                SimpleNamespace(
                    level="HOLD",
                    score=0,
                    confidence=80,
                    reasons=[],
                    warnings=[],
                )
            )
        )

        self.assertEqual(
            response["recommendation"]["readiness_score"],
            0,
        )
        self.assertNotIn("score", response["recommendation"])

    def test_accepts_explicit_readiness_score_and_clamps_range(self):
        response = build_decision_center_response(
            self._snapshot(
                {
                    "level": "BUY",
                    "readiness_score": 140,
                    "score": 25,
                    "confidence": 75,
                    "reasons": [],
                    "warnings": [],
                }
            )
        )

        self.assertEqual(
            response["recommendation"]["readiness_score"],
            100,
        )


if __name__ == "__main__":
    unittest.main()
