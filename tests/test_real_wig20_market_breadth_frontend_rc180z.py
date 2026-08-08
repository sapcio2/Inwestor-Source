from pathlib import Path
import unittest

class T(unittest.TestCase):
    def test_dashes(self):
        t=Path("app/frontend/ai_advisor.js").read_text(encoding="utf-8")
        self.assertIn('breadth.advancing_pct == null ? "—"',t)
        self.assertIn('breadth.above_ma_pct == null ? "—"',t)

if __name__ == "__main__":
    unittest.main()
