import unittest

from app.services.historical_decision_alignment import (
    build_historical_decision_alignment,
)


def history(
    *, potential="HIGH", risk="HIGH", repeatability="HIGH",
    median=20.0, p10=-10.0, drawdown=-40.0,
):
    return {
        "status": "OK",
        "profile": f"{potential}/{risk}",
        "potential_level": potential,
        "risk_level": risk,
        "repeatability_level": repeatability,
        "median_pct": median,
        "p10_pct": p10,
        "worst_drawdown_pct": drawdown,
    }


class HistoricalDecisionAlignmentRC1170hTests(unittest.TestCase):
    def test_avoid_is_supported_by_very_high_historical_risk(self):
        result = build_historical_decision_alignment(
            {"priority_action": "AVOID"},
            history(potential="VERY_HIGH", risk="VERY_HIGH", repeatability="HIGH", median=61.0, p10=-26.0, drawdown=-66.0),
        )
        self.assertEqual(result["alignment"], "SUPPORTS")
        self.assertEqual(result["label"], "WSPIERA")

    def test_watch_is_neutral_for_high_potential_and_high_risk(self):
        result = build_historical_decision_alignment(
            {"priority_action": "WATCH"},
            history(potential="HIGH", risk="HIGH", repeatability="HIGH", median=21.0, p10=-10.0, drawdown=-43.0),
        )
        self.assertEqual(result["alignment"], "NEUTRAL")

    def test_watch_warns_for_moderate_potential_and_high_risk(self):
        result = build_historical_decision_alignment(
            {"priority_action": "WATCH"},
            history(potential="MODERATE", risk="HIGH", repeatability="MODERATE", median=6.0, p10=-25.0, drawdown=-49.0),
        )
        self.assertEqual(result["alignment"], "WARNS")
        self.assertEqual(result["label"], "OSTRZEGA")

    def test_buy_warns_on_very_high_risk(self):
        result = build_historical_decision_alignment(
            {"priority_action": "BUY"},
            history(potential="VERY_HIGH", risk="VERY_HIGH", repeatability="HIGH", median=35.0, p10=-31.0, drawdown=-57.0),
        )
        self.assertEqual(result["alignment"], "WARNS")

    def test_alignment_is_explicitly_informational_only(self):
        result = build_historical_decision_alignment(
            {"priority_action": "WAIT"}, history()
        )
        self.assertTrue(result["informational_only"])
        self.assertFalse(result["affects_decision"])
        self.assertFalse(result["affects_confidence"])
        self.assertFalse(result["affects_evidence_quality"])

    def test_missing_history_is_unavailable(self):
        result = build_historical_decision_alignment(
            {"priority_action": "WATCH"}, {"status": "INSUFFICIENT_HISTORY"}
        )
        self.assertEqual(result["status"], "UNAVAILABLE")
        self.assertEqual(result["alignment"], "UNAVAILABLE")


if __name__ == "__main__":
    unittest.main()
