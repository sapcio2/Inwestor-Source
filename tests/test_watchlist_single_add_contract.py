from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class WatchlistSingleAddContractTests(unittest.TestCase):
    def read(self, relative: str) -> str:
        return (ROOT / relative).read_text()

    def test_backend_contract_exists(self):
        schemas = self.read("app/backend/schemas.py")
        routes = self.read("app/backend/routes/watchlist.py")
        internal = self.read("app/api/internal.py")
        self.assertIn("class WatchlistCreateRequest(StrictModel):", schemas)
        self.assertIn('operation_id="watchlist.add_item"', routes)
        self.assertIn('api, "watchlist_add_item", identity', routes)
        self.assertIn("def watchlist_add_item(", internal)
        self.assertIn("INSERT OR IGNORE INTO user_watchlist_settings", internal)
        self.assertIn("UPDATE user_watchlist_settings", internal)
        self.assertIn('"watchlist.item_added"', internal)

    def test_frontend_contract_exists(self):
        html = self.read("app/frontend/index.html")
        js = self.read("app/frontend/watchlist.js")
        self.assertIn('id="watchlist-add-form"', html)
        self.assertIn('id="watchlist-add-market"', html)
        self.assertIn('id="watchlist-add-ticker"', html)
        self.assertIn('id="watchlist-add-name"', html)
        self.assertIn("async addItem(event)", js)
        self.assertIn('fetch("/api/v1/watchlist"', js)
        self.assertIn('method: "POST"', js)

    def test_currency_defaults_are_present(self):
        internal = self.read("app/api/internal.py")
        self.assertIn('"GPW": "PLN"', internal)
        self.assertIn('"USA": "USD"', internal)
        self.assertIn('"XETRA": "EUR"', internal)


if __name__ == "__main__":
    unittest.main()
