import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
CSS = (ROOT / "app/frontend/styles.css").read_text(encoding="utf-8")


class DecisionAttentionCompactSignalRC190STests(unittest.TestCase):
    def test_compact_signal_helpers_exist(self):
        self.assertIn("function decisionAttentionCompactSignal(history)", JS)
        self.assertIn("function renderDecisionAttentionCompactSignal(history)", JS)

    def test_three_user_facing_states_exist(self):
        for token in ("STABILNIE", "OBSERWUJ", "WYMAGA UWAGI"):
            self.assertIn(token, JS)

    def test_signal_uses_existing_trend_and_severity(self):
        start = JS.index("function decisionAttentionCompactSignal(history)")
        end = JS.index("function renderDecisionAttentionCompactSignal", start)
        block = JS[start:end]
        self.assertIn("decisionTimelineTrendSummary(history)", block)
        self.assertIn("decisionTimelineTrendSeverity(summary)", block)

    def test_compact_signal_is_rendered_before_main_signals(self):
        compact = JS.index("${renderDecisionAttentionCompactSignal(history)}")
        signals = JS.index("decision-ux-summary__signals", compact)
        self.assertLess(compact, signals)

    def test_compact_signal_has_level_attribute(self):
        self.assertIn('data-attention-level="${signal.level}"', JS)

    def test_styles_exist(self):
        self.assertIn(".decision-attention-compact {", CSS)
        for level in ("INFO", "WATCH", "WARNING"):
            self.assertIn(f'[data-attention-level="{level}"]', CSS)


if __name__ == "__main__":
    unittest.main()
