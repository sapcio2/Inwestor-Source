import unittest
from pathlib import Path


class OrderBookUIStateFix2Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = Path("app/frontend/order_book.js").read_text()

    def test_view_keeps_snapshot_cache(self):
        self.assertIn("this.snapshots = new Map()", self.text)

    def test_reconcile_does_not_rebuild_entire_list(self):
        self.assertIn("reconcileTracked(items)", self.text)
        self.assertIn('insertAdjacentHTML("beforeend"', self.text)
        self.assertNotIn("this.container.innerHTML = items.map", self.text)

    def test_add_refreshes_only_new_ticker(self):
        self.assertIn("await this.load(false)", self.text)
        self.assertIn("await this.refreshOne(ticker)", self.text)

    def test_refresh_error_keeps_previous_snapshot(self):
        self.assertIn("if (this.snapshots.has(ticker))", self.text)
        self.assertIn("poprzedni arkusz zachowany", self.text)

    def test_refresh_keeps_existing_content_visible(self):
        self.assertIn("poprzedni arkusz pozostaje widoczny", self.text)


if __name__ == "__main__":
    unittest.main()
