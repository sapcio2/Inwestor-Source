import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
CSS = (ROOT / "app/frontend/styles.css").read_text(encoding="utf-8")

class T(unittest.TestCase):
    def test_helpers_exist(self):
        self.assertIn("function decisionDailyActionSummary(history)", JS)
        self.assertIn("function renderDecisionDailyActionSummary(history)", JS)

    def test_uses_existing_attention(self):
        start = JS.index("function decisionDailyActionSummary(history)")
        end = JS.index("function renderDecisionDailyActionSummary", start)
        block = JS[start:end]
        self.assertIn("decisionAttentionCompactSignal(history)", block)
        self.assertIn("decisionAttentionCompactGuidance(signal)", block)

    def test_three_states(self):
        for token in ("BRAK PILNEJ AKCJI", "OBSERWUJ", "WYMAGA UWAGI"):
            self.assertIn(token, JS)

    def test_priorities(self):
        for token in ("priority: 1", "priority: 2", "priority: 3"):
            self.assertIn(token, JS)

    def test_rendered_before_compact(self):
        daily = JS.index("${renderDecisionDailyActionSummary(history)}")
        compact = JS.index("${renderDecisionAttentionCompactSignal(history)}", daily)
        self.assertLess(daily, compact)

    def test_next_step(self):
        self.assertIn("Następny krok", JS)
        self.assertIn("${daily.nextAction}", JS)

    def test_styles(self):
        self.assertIn(".decision-daily-action {", CSS)
        for level in ("INFO", "WATCH", "WARNING"):
            self.assertIn(f'[data-daily-action-level="{level}"]', CSS)

if __name__ == "__main__":
    unittest.main()
