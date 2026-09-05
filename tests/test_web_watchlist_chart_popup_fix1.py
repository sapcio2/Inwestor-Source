from pathlib import Path
import unittest

class WebWatchlistChartPopupFix1Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(__file__).resolve().parents[1]

    def test_fix_changes_only_popup_background_contract(self):
        css = (self.root / "app/frontend/styles.css").read_text(encoding="utf-8")
        self.assertIn("WEB_WATCHLIST_CHART_POPUP_FIX1_BACKGROUND", css)
        block = css.split("/* WEB_WATCHLIST_CHART_POPUP_FIX1_BACKGROUND */", 1)[1]
        block = block.split("/* WEB_WATCHLIST_CHART_POPUP_FIX1_BACKGROUND_END */", 1)[0]
        self.assertIn(".watchlist-chart-popup-card", block)
        self.assertIn("background:", block)
        self.assertNotIn("color:", block)
        self.assertNotIn("border-color:", block)

if __name__ == "__main__":
    unittest.main()
