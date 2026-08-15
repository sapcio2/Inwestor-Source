from __future__ import annotations

import sqlite3
import unittest

from app.backend.xtb_import import _assign_new_import_ownership


class XTBImportUserOwnershipRC1140eTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.executescript("""
            CREATE TABLE imports(id INTEGER PRIMARY KEY, source_file TEXT);
            CREATE TABLE trades(id INTEGER PRIMARY KEY, ticker TEXT);
            CREATE TABLE cash_operations(id INTEGER PRIMARY KEY, amount REAL);
            CREATE TABLE import_owners(import_id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL);
            CREATE TABLE trade_owners(trade_id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL);
            CREATE TABLE cash_operation_owners(cash_operation_id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL);
        """)
        self.conn.execute("INSERT INTO imports VALUES(1,'old.xlsx')")
        self.conn.execute("INSERT INTO trades VALUES(10,'ADMIN')")
        self.conn.execute("INSERT INTO cash_operations VALUES(20,100)")
        self.conn.execute("INSERT INTO import_owners VALUES(1,1)")
        self.conn.execute("INSERT INTO trade_owners VALUES(10,1)")
        self.conn.execute("INSERT INTO cash_operation_owners VALUES(20,1)")
        self.conn.execute("INSERT INTO imports VALUES(2,'user2.xlsx')")
        self.conn.execute("INSERT INTO trades VALUES(11,'USER2')")
        self.conn.execute("INSERT INTO cash_operations VALUES(21,250)")
        self.conn.commit()

    def tearDown(self):
        self.conn.close()

    def test_assigns_only_new_rows(self):
        _assign_new_import_ownership(
            self.conn,
            user_id=2,
            baseline={"imports":1,"trades":10,"cash_operations":20},
        )
        self.assertEqual(self.conn.execute("SELECT user_id FROM import_owners WHERE import_id=2").fetchone()[0], 2)
        self.assertEqual(self.conn.execute("SELECT user_id FROM trade_owners WHERE trade_id=11").fetchone()[0], 2)
        self.assertEqual(self.conn.execute("SELECT user_id FROM cash_operation_owners WHERE cash_operation_id=21").fetchone()[0], 2)

    def test_does_not_steal_existing_rows(self):
        _assign_new_import_ownership(
            self.conn,
            user_id=2,
            baseline={"imports":0,"trades":0,"cash_operations":0},
        )
        self.assertEqual(self.conn.execute("SELECT user_id FROM import_owners WHERE import_id=1").fetchone()[0], 1)
        self.assertEqual(self.conn.execute("SELECT user_id FROM trade_owners WHERE trade_id=10").fetchone()[0], 1)
        self.assertEqual(self.conn.execute("SELECT user_id FROM cash_operation_owners WHERE cash_operation_id=20").fetchone()[0], 1)


if __name__ == "__main__":
    unittest.main()
