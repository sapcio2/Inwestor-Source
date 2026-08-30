from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
WATCHLIST_JS = (ROOT / "app/frontend/watchlist.js").read_text(encoding="utf-8")
INDEX_HTML = (ROOT / "app/frontend/index.html").read_text(encoding="utf-8")
INTERNAL = (ROOT / "app/api/internal.py").read_text(encoding="utf-8")


def _method_source(source: str, method_name: str, next_method_name: str) -> str:
    pattern = re.compile(
        rf"(?ms)^\s{{2}}async {re.escape(method_name)}\(.*?^\s{{2}}async {re.escape(next_method_name)}\("
    )
    match = pattern.search(source)
    if not match:
        raise AssertionError(f"Nie znaleziono metody {method_name}().")
    text = match.group(0)
    return text.rsplit(f"  async {next_method_name}(", 1)[0]


class WatchlistSingleAddFix3ContractTests(unittest.TestCase):
    def test_add_item_does_not_reload_page(self):
        add_item = _method_source(WATCHLIST_JS, "addItem", "importGroup")
        self.assertNotIn("window.location.reload();", add_item)
        self.assertIn("event.preventDefault();", add_item)

    def test_add_item_updates_items_and_renders_in_place(self):
        add_item = _method_source(WATCHLIST_JS, "addItem", "importGroup")
        self.assertIn("this.items.findIndex", add_item)
        self.assertIn("this.items.push(payload)", add_item)
        self.assertIn("this.render();", add_item)

    def test_add_button_is_non_submit(self):
        self.assertIn('id="watchlist-add-button"', INDEX_HTML)
        self.assertIn('type="button"', INDEX_HTML)

    def test_backend_uses_shared_connection(self):
        self.assertIn("def watchlist_add_item(", INTERNAL)
        self.assertIn("self.connection.execute(", INTERNAL)
        self.assertIn("INSERT INTO watchlist", INTERNAL)
        self.assertIn("INSERT OR", INTERNAL)
        self.assertIn("user_watchlist_settings", INTERNAL)


if __name__ == "__main__":
    unittest.main()
