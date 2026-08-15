from pathlib import Path
import sqlite3
import unittest

from app.api.internal import InwestorAPI


class OrderListParamsInitializationRC1140dFix3Tests(unittest.TestCase):
    def test_params_initialized_before_owner_filter(self):
        text = Path("app/core/services/pending_order_service.py").read_text(encoding="utf-8")
        start = text.index("    def list_orders(")
        end = text.find("\n    def ", start + 5)
        block = text[start:] if end < 0 else text[start:end]

        self.assertIn("if user_id is not None:", block)
        self.assertIn("params.append(int(user_id))", block)

        params_positions = [
            p for p in (
                block.find("params = []"),
                block.find("params: list[Any] = []"),
            )
            if p >= 0
        ]
        self.assertTrue(params_positions)
        self.assertLess(min(params_positions), block.index("if user_id is not None:"))

    def test_user_scoped_list_executes(self):
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        conn.executescript(
            """
            CREATE TABLE pending_orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                account_number TEXT NOT NULL DEFAULT '',
                account_type TEXT NOT NULL DEFAULT '',
                ticker TEXT NOT NULL,
                side TEXT NOT NULL,
                quantity REAL NOT NULL,
                limit_price REAL NOT NULL,
                reserved_amount REAL NOT NULL DEFAULT 0,
                currency TEXT NOT NULL DEFAULT 'PLN',
                status TEXT NOT NULL,
                source TEXT NOT NULL DEFAULT '',
                note TEXT NOT NULL DEFAULT ''
            );
            CREATE TABLE pending_order_owners (
                pending_order_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                PRIMARY KEY(pending_order_id, user_id)
            );
            """
        )
        conn.execute(
            """
            INSERT INTO pending_orders(
                id, created_at, account_number, account_type, ticker,
                side, quantity, limit_price, reserved_amount,
                currency, status, source, note
            )
            VALUES(1,'2026-08-15','A1','ZWYKŁY','AAA','BUY',1,10,10,'PLN','ACTIVE','TEST','')
            """
        )
        conn.execute(
            "INSERT INTO pending_order_owners(pending_order_id,user_id) VALUES(1,1)"
        )
        conn.commit()

        api = InwestorAPI(connection=conn, initialize_schema=False)
        result = api.order_list(user_id=1)

        tickers = []
        for value in result.values():
            if isinstance(value, list):
                for item in value:
                    if isinstance(item, dict) and item.get("ticker"):
                        tickers.append(item["ticker"])

        self.assertEqual(tickers, ["AAA"])
        conn.close()


if __name__ == "__main__":
    unittest.main()
