import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "app/frontend/composite_decision_details.js").read_text(encoding="utf-8")

class T(unittest.TestCase):
    def test_read_only(self):
        a = JS.index("function dailyActionCoverageTrustLevel(summary)")
        b = JS.index("function renderDailyActionCoverageSummary", a)
        block = JS[a:b]
        for f in ("fetch(", "recordDecisionRecheck(", "refreshMarketData", "refreshFundamental", "placeOrder(", "executeOrder("):
            self.assertNotIn(f, block)
    def test_no_rewrite(self):
        a = JS.index("function dailyActionCoverageTrustLevel(summary)")
        b = JS.index("function renderDailyActionCoverageSummary", a)
        block = JS[a:b]
        self.assertNotIn("priority_action =", block)
        self.assertNotIn("decision =", block)
    def test_coverage_only(self):
        a = JS.index("function dailyActionCoverageTrustLevel(summary)")
        b = JS.index("function renderDailyActionCoverageSummary", a)
        self.assertIn("summary?.coveragePct", JS[a:b])
    def test_previous_contract(self):
        for t in ("dailyActionCoverageSummary", "coveragePct", "Pełna historia", "Częściowa", "Brak historii"):
            self.assertIn(t, JS)

if __name__ == "__main__":
    unittest.main()
