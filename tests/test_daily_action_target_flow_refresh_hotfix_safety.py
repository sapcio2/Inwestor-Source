import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = (ROOT / "app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
A = (ROOT / "app/frontend/app.js").read_text(encoding="utf-8")


class DailyActionTargetFlowRefreshHotfixSafetyTests(unittest.TestCase):
    def test_price_is_only_forwarded_not_recalculated_in_record_builder(self):
        block = D[
            D.index("function dailyActionRecordFromDecisionDetails(details)"):
            D.index("function registerDailyActionLiveDecision(details)")
        ]
        for forbidden in (
            "exchangeRate",
            "fxRate",
            "convertCurrency",
            "placeOrder(",
            "executeOrder(",
        ):
            self.assertNotIn(forbidden, block)

    def test_normalizer_does_not_sort_or_change_decision(self):
        block = D[
            D.index("function normalizeDailyActionRankingRecords(records)"):
            D.index("function buildDailyActionRankingFromDecisionRecords(records)")
        ]
        for forbidden in (
            "priority_action =",
            "decision =",
            "score =",
            ".sort(",
            "placeOrder(",
            "executeOrder(",
        ):
            self.assertNotIn(forbidden, block)

    def test_save_local_refresh_does_not_touch_trading_cash_or_network(self):
        start = A.index("function saveDailyActionWorkflowContext(sourceElement)")
        end = A.index("function setDailyActionWorkflowState", start)
        block = A[start:end].lower()

        for forbidden in (
            "placeorder(",
            "executeorder(",
            "buying_power",
            "available_cash",
            "fetch(",
            "loadcompositedecisiondetails(",
        ):
            self.assertNotIn(forbidden, block)

    def test_scroll_workarounds_are_not_used_in_save_flow(self):
        start = A.index("function saveDailyActionWorkflowContext(sourceElement)")
        end = A.index("function setDailyActionWorkflowState", start)
        block = A[start:end]

        for forbidden in (
            "scrollBy",
            "requestAnimationFrame",
            "overflowAnchor",
            "previousPanelTop",
        ):
            self.assertNotIn(forbidden, block)

    def test_existing_context_storage_key_is_unchanged(self):
        self.assertIn('"inwestor.dailyActionWorkflowContextBySymbol.v1"', A)
        self.assertIn('"inwestor.dailyActionWorkflowContextBySymbol.v1"', D)


if __name__ == "__main__":
    unittest.main()
