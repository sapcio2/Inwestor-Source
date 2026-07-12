from __future__ import annotations

from pathlib import Path
import unittest


class IntelligentPortfolioRegistrationTests(unittest.TestCase):
    def test_page_is_registered(self):
        source = (
            Path(__file__).resolve().parents[1]
            / "app"
            / "ui"
            / "main_window.py"
        ).read_text(encoding="utf-8")

        self.assertIn('"Inteligentny portfel"', source)
        self.assertIn("self._intelligent_portfolio()", source)
        self.assertIn(
            'self.tabs.get("Inteligentny portfel")',
            source,
        )


if __name__ == "__main__":
    unittest.main()
