from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]

class WatchlistWebAdvancedTests(unittest.TestCase):
    def test_editor_and_advanced_columns_are_present(self):
        html = (ROOT / "app/frontend/index.html").read_text()
        for value in ("RC1.6.0b", "watchlist-editor", "watchlist-edit-buy2", "watchlist-edit-buy3", "watchlist-edit-stop-loss", "watchlist-edit-take-profit", "data-watchlist-sort=\"buy2\""):
            self.assertIn(value, html)

    def test_frontend_uses_patch_endpoint(self):
        api = (ROOT / "app/frontend/api.js").read_text()
        js = (ROOT / "app/frontend/watchlist.js").read_text()
        self.assertIn("updateWatchlistLevels", api)
        self.assertIn('method: "PATCH"', api)
        self.assertIn("openEditor", js)
        self.assertIn("saveEditor", js)

    def test_styles_are_responsive(self):
        css = (ROOT / "app/frontend/styles.css").read_text()
        self.assertIn("watchlist-editor-grid", css)
        self.assertIn("modal-backdrop", css)

if __name__ == "__main__": unittest.main()
