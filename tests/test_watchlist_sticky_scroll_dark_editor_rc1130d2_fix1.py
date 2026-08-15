from __future__ import annotations

from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
FRONTEND = ROOT / "app" / "frontend"


class WatchlistStickyScrollAndDarkEditorRC1130d2Fix1Tests(unittest.TestCase):
    def test_top_scrollbar_is_sticky(self):
        css = (FRONTEND / "styles.css").read_text(encoding="utf-8")
        self.assertIn(".watchlist-scroll-top", css)
        self.assertIn("position: sticky", css)

    def test_top_scrollbar_is_outside_scroll_panel(self):
        html = (FRONTEND / "index.html").read_text(encoding="utf-8")
        self.assertLess(
            html.index('id="watchlist-scroll-top"'),
            html.index('class="card watchlist-panel"'),
        )

    def test_watchlist_editor_has_dark_theme(self):
        css = (FRONTEND / "styles.css").read_text(encoding="utf-8")
        self.assertIn(".watchlist-editor-card", css)
        self.assertIn("background: #121a30", css)
        self.assertIn("background: #0f172c", css)


if __name__ == "__main__":
    unittest.main()
