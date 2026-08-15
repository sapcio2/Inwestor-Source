from __future__ import annotations

from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
FRONTEND = ROOT / "app" / "frontend"


class WatchlistHorizontalScrollUXRC1130d2Tests(unittest.TestCase):
    def test_watchlist_has_dedicated_top_scrollbar(self):
        html = (FRONTEND / "index.html").read_text(encoding="utf-8")
        self.assertIn('id="watchlist-scroll-top"', html)
        self.assertIn('id="watchlist-scroll-top-spacer"', html)
        self.assertIn('id="watchlist-table-wrap"', html)

    def test_watchlist_scrollbars_are_synchronized(self):
        js = (FRONTEND / "watchlist.js").read_text(encoding="utf-8")
        self.assertIn("setupHorizontalScroll()", js)
        self.assertIn("syncHorizontalScrollWidth()", js)
        self.assertIn('this.el("watchlist-scroll-top")', js)
        self.assertIn('this.el("watchlist-table-wrap")', js)
        self.assertIn("scrollLeft", js)

    def test_watchlist_scrollbar_css_is_local_to_watchlist(self):
        css = (FRONTEND / "styles.css").read_text(encoding="utf-8")
        self.assertIn(".watchlist-scroll-top", css)
        self.assertIn("overflow-x: auto", css)
        self.assertIn(".watchlist-scroll-top-spacer", css)


if __name__ == "__main__":
    unittest.main()
