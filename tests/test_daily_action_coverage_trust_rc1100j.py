import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
CSS = (ROOT / "app/frontend/styles.css").read_text(encoding="utf-8")

class T(unittest.TestCase):
    def test_helper(self):
        self.assertIn("function dailyActionCoverageTrustLevel(summary)", JS)
    def test_levels(self):
        for t in ('level: "HIGH"', 'level: "MEDIUM"', 'level: "LOW"'): self.assertIn(t, JS)
    def test_thresholds(self):
        self.assertIn("pct >= 80", JS); self.assertIn("pct >= 50", JS)
    def test_labels(self):
        for t in ("WYSOKIE", "ŚREDNIE", "NISKIE", "Wiarygodność rankingu"): self.assertIn(t, JS)
    def test_render(self):
        self.assertIn("const trust = dailyActionCoverageTrustLevel(summary);", JS)
        self.assertIn('data-coverage-trust="${trust.level}"', JS)
    def test_styles(self):
        self.assertIn(".daily-action-coverage-summary__trust {", CSS)
        for l in ("HIGH", "MEDIUM", "LOW"): self.assertIn(f'[data-coverage-trust="{l}"]', CSS)

if __name__ == "__main__":
    unittest.main()
