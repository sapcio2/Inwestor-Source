import sqlite3
import unittest
from pathlib import Path

from app.database.db import init_schema


class S4dCleanDatabaseBootstrapTests(unittest.TestCase):
    def test_new_database_starts_with_empty_watchlist(self):
        conn = sqlite3.connect(":memory:")
        try:
            init_schema(conn)
            count = conn.execute(
                "SELECT COUNT(*) FROM watchlist"
            ).fetchone()[0]
            self.assertEqual(count, 0)
        finally:
            conn.close()

    def test_existing_watchlist_rows_are_preserved(self):
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        try:
            init_schema(conn)
            conn.execute(
                """
                INSERT INTO watchlist(
                    ticker,name,market,currency,buy1,buy2,buy3,
                    stop_loss,take_profit,target_weight,notes
                ) VALUES(?,?,?,?,?,?,?,?,?,?,?)
                """,
                ("PZU","PZU","GPW","PLN",60,58,56,52,72,10,"USER DATA"),
            )
            conn.commit()

            init_schema(conn)

            row = conn.execute(
                "SELECT * FROM watchlist WHERE market='GPW' AND ticker='PZU'"
            ).fetchone()
            self.assertIsNotNone(row)
            self.assertEqual(row["buy1"], 60.0)
            self.assertEqual(row["notes"], "USER DATA")
            self.assertEqual(
                conn.execute("SELECT COUNT(*) FROM watchlist").fetchone()[0],
                1,
            )
        finally:
            conn.close()

    def test_scanner_universe_stays_independent(self):
        path = Path("data/scanner_universe.csv")
        self.assertTrue(path.is_file())
        text = path.read_text(encoding="utf-8")
        self.assertIn("ALE;Allegro;GPW;PLN;ALE.WA;1", text)
        self.assertIn("NVDA;NVIDIA;USA;USD;NVDA;1", text)


if __name__ == "__main__":
    unittest.main()
