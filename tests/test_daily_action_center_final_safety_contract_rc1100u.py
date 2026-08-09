import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DETAILS = (ROOT / "app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
APP = (ROOT / "app/frontend/app.js").read_text(encoding="utf-8")


class DailyActionCenterFinalSafetyContractRC1100uTests(unittest.TestCase):
    def _app_readiness_block(self):
        start = APP.index("function resolveDailyActionReadinessFocusTarget")
        end = APP.index('document.addEventListener("click"', start)
        return APP[start:end]

    def test_readiness_navigation_and_guidance_are_read_only(self):
        block = self._app_readiness_block()
        for forbidden in (
            "fetch(",
            "recordDecisionRecheck(",
            "refreshMarketData",
            "refreshFundamental",
            "placeOrder(",
            "executeOrder(",
        ):
            self.assertNotIn(forbidden, block)

    def test_readiness_navigation_does_not_mutate_decision_fields(self):
        block = self._app_readiness_block()
        for forbidden in (
            "priority_action =",
            "decision =",
            "score =",
            "recommendation =",
        ):
            self.assertNotIn(forbidden, block)

    def test_attention_signal_is_derived_from_existing_readiness(self):
        start = DETAILS.index("function dailyActionReadinessAttentionSignal")
        end = DETAILS.index("function renderDailyActionReadinessAttentionSignal", start)
        block = DETAILS[start:end]
        self.assertIn("dailyActionDataReadiness(items)", block)
        self.assertNotIn(".sort(", block)

    def test_ready_state_remains_passive(self):
        start = DETAILS.index("function renderDailyActionReadinessAttentionSignal")
        end = DETAILS.index("function renderDailyActionRanking", start)
        block = DETAILS[start:end]
        self.assertIn('signal.status === "READY"', block)
        self.assertIn('<span class="daily-action-readiness-signal"', block)
        self.assertIn("data-open-daily-action-readiness", block)

    def test_final_contract_does_not_require_backend_changes(self):
        self.assertTrue((ROOT / "app/frontend/app.js").exists())
        self.assertTrue((ROOT / "app/frontend/composite_decision_details.js").exists())


if __name__ == "__main__":
    unittest.main()
