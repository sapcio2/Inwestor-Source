import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "app/frontend/composite_decision_details.js").read_text(encoding="utf-8")

class T(unittest.TestCase):
    def test_adapter_helpers_exist(self):
        self.assertIn("function normalizeDailyActionRankingRecords(records)", JS)
        self.assertIn("function buildDailyActionRankingFromDecisionRecords(records)", JS)
        self.assertIn('function renderDailyActionRankingFromDecisionRecords(records, limit = 5, activeSymbol = "")', JS)

    def test_accepts_symbol_and_ticker(self):
        self.assertIn("record?.symbol || record?.ticker", JS)

    def test_accepts_history_variants(self):
        for token in ("record?.history", "record?.decision_history", "record?.timeline"):
            self.assertIn(token, JS)

    def test_filters_missing_and_duplicates(self):
        self.assertIn("if (!symbol || seen.has(symbol)) continue;", JS)
        self.assertIn("seen.add(symbol);", JS)

    def test_normalizes_symbol_case(self):
        self.assertIn(".trim().toUpperCase()", JS)

    def test_reuses_existing_ranking(self):
        self.assertIn("rankDailyActionItems(normalizeDailyActionRankingRecords(records))", JS)
        self.assertIn("renderDailyActionRanking(", JS)
        self.assertIn("normalizeDailyActionRankingRecords(records)", JS)
        self.assertIn("activeSymbol", JS)

if __name__ == "__main__":
    unittest.main()
