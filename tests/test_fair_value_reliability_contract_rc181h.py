from pathlib import Path
import unittest

class T(unittest.TestCase):
    def test_production_hook(self):
        text=Path("app/backend/fair_value.py").read_text()
        self.assertIn("def _apply_fair_value_reliability_guard_rc181h(",text)
        self.assertLess(
            text.index("models, warnings, reliability_meta = _apply_fair_value_reliability_guard_rc181h("),
            text.index("valid=[m for m in models if m"),
        )
        self.assertLess(
            text.index('reliability_meta.get("confidence_penalty", 0)'),
            text.index("INSERT INTO fair_value_proposals"),
        )

    def test_no_ticker_specific_rules(self):
        text=Path("app/backend/fair_value.py").read_text()
        s=text.index("def _apply_fair_value_reliability_guard_rc181h(")
        e=text.index("def ",s+5)
        section=text[s:e]
        for ticker in ("GPP","OPM","ATG","PZU"):
            self.assertNotIn(ticker,section)
