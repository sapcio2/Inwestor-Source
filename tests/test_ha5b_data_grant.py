from __future__ import annotations
import sqlite3, unittest
from app.api.internal import InwestorAPI

class HA5bGrantTests(unittest.TestCase):
    def setUp(self):
        self.conn=sqlite3.connect(":memory:")
        self.conn.row_factory=sqlite3.Row
        self.conn.executescript("""
        CREATE TABLE auth_users(
          id INTEGER PRIMARY KEY, username TEXT, role TEXT, enabled INTEGER
        );
        CREATE TABLE home_assistant_data_grants(
          reader_user_id INTEGER PRIMARY KEY,
          source_user_id INTEGER NOT NULL,
          created_at TEXT NOT NULL,
          CHECK(reader_user_id <> source_user_id)
        );
        INSERT INTO auth_users VALUES(2,'sapcio2','USER',1);
        INSERT INTO auth_users VALUES(4,'homeassistant','READONLY',1);
        INSERT INTO auth_users VALUES(5,'other','USER',1);
        """)
        self.api=InwestorAPI.__new__(InwestorAPI)
        self.api.connection=self.conn
    def tearDown(self): self.conn.close()

    def test_set_and_resolve_grant(self):
        item=self.api.home_assistant_data_grant_set(reader_user_id=4,source_user_id=2)
        self.assertEqual(item["source_user_id"],2)
        self.assertEqual(self.api.home_assistant_source_user_id(4),2)

    def test_grant_is_one_source_per_reader_and_can_be_changed(self):
        self.api.home_assistant_data_grant_set(reader_user_id=4,source_user_id=2)
        self.api.home_assistant_data_grant_set(reader_user_id=4,source_user_id=5)
        rows=self.conn.execute("SELECT * FROM home_assistant_data_grants").fetchall()
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["source_user_id"],5)

    def test_non_readonly_reader_is_rejected(self):
        with self.assertRaises(ValueError):
            self.api.home_assistant_data_grant_set(reader_user_id=2,source_user_id=5)

    def test_self_grant_is_rejected(self):
        with self.assertRaises(ValueError):
            self.api.home_assistant_data_grant_set(reader_user_id=4,source_user_id=4)

if __name__=="__main__":
    unittest.main()
