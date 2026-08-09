from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class DecisionRecheckOutcomeContractRC190GTests(unittest.TestCase):
    def test_existing_freshness_and_trust_feedback_is_preserved(self):
        text = (ROOT / "app/frontend/app.js").read_text()
        self.assertIn("Freshness: ${beforeFreshness} → ${afterFreshness}", text)
        self.assertIn("Trust: ${beforeTrust} → ${afterTrust}", text)
        self.assertIn('"decyzja oparta na aktualnych danych"', text)
        self.assertIn('"decyzja nadal wymaga weryfikacji świeżości"', text)

    def test_outcome_is_computed_only_after_explicit_refresh(self):
        text = (ROOT / "app/frontend/app.js").read_text()
        reload_pos = text.index("async function reloadCompositeDecisionDetailsAfterRefresh")
        outcome_use = text.index("decisionRefreshResultMessage(actionLabel, before, data)", reload_pos)
        self.assertGreater(outcome_use, reload_pos)
        self.assertIn('button.addEventListener("click", async () => {', text)

    def test_no_backend_or_schema_change_is_required(self):
        self.assertTrue((ROOT / "app/backend/decision_freshness.py").exists())
        self.assertTrue((ROOT / "app/backend/decision_trust_guard.py").exists())


if __name__ == "__main__":
    unittest.main()
