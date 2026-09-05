from __future__ import annotations

import sqlite3
import unittest

from app.backend.watchlist_user_groups import (
    assign_item_group,
    create_group,
    delete_group,
    list_groups,
    rename_group,
)


class HA7mUserWatchlistGroupsTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript(
            """
            CREATE TABLE auth_users(id INTEGER PRIMARY KEY);
            INSERT INTO auth_users(id) VALUES(1),(2);
            CREATE TABLE watchlist(
                id INTEGER PRIMARY KEY,
                ticker TEXT NOT NULL,
                market TEXT NOT NULL
            );
            CREATE TABLE user_watchlist_settings(
                user_id INTEGER NOT NULL,
                watchlist_id INTEGER NOT NULL,
                enabled INTEGER NOT NULL DEFAULT 1,
                group_name TEXT NOT NULL DEFAULT '',
                PRIMARY KEY(user_id,watchlist_id)
            );
            INSERT INTO watchlist(id,ticker,market) VALUES(1,'11B','GPW'),(2,'NVDA','USA');
            INSERT INTO user_watchlist_settings(user_id,watchlist_id,group_name)
            VALUES(1,1,'Kółka'),(1,2,''),(2,1,'WIG20');
            """
        )

    def tearDown(self):
        self.db.close()

    def test_empty_custom_group_can_exist(self):
        created = create_group(self.db, 1, "Ulubione")
        self.assertEqual(created["name"], "Ulubione")
        self.assertEqual(created["instruments"], 0)

    def test_existing_group_names_bootstrap_per_user(self):
        groups = list_groups(self.db, 1)
        self.assertEqual([g["name"] for g in groups], ["Kółka"])
        self.assertNotIn("WIG20", [g["name"] for g in groups])

    def test_assign_and_unassign_item(self):
        create_group(self.db, 1, "Ulubione")
        self.assertEqual(assign_item_group(self.db, 1, "gpw", "11b", "Ulubione"), "Ulubione")
        value = self.db.execute(
            "SELECT group_name FROM user_watchlist_settings WHERE user_id=1 AND watchlist_id=1"
        ).fetchone()[0]
        self.assertEqual(value, "Ulubione")
        self.assertEqual(assign_item_group(self.db, 1, "GPW", "11B", ""), "")

    def test_rename_moves_members_only_for_current_user(self):
        rename_group(self.db, 1, "Kółka", "Ulubione")
        own = self.db.execute(
            "SELECT group_name FROM user_watchlist_settings WHERE user_id=1 AND watchlist_id=1"
        ).fetchone()[0]
        other = self.db.execute(
            "SELECT group_name FROM user_watchlist_settings WHERE user_id=2 AND watchlist_id=1"
        ).fetchone()[0]
        self.assertEqual(own, "Ulubione")
        self.assertEqual(other, "WIG20")

    def test_nonempty_group_cannot_be_deleted(self):
        with self.assertRaises(ValueError):
            delete_group(self.db, 1, "Kółka")
        assign_item_group(self.db, 1, "GPW", "11B", "")
        delete_group(self.db, 1, "Kółka")
        self.assertEqual(list_groups(self.db, 1), [])


if __name__ == "__main__":
    unittest.main()
