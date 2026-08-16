import json
import sqlite3
import unittest

from app.backend.decision_history_timeline import build_decision_history_timeline
from app.backend.decision_snapshot_history import ensure_decision_snapshot_history
from app.backend.decision_recheck_history import ensure_decision_recheck_history
from app.database.db import init_schema
from app.database.migrations import _ensure_multi_user_data_ownership


class T(unittest.TestCase):
    def setUp(self):
        c = sqlite3.connect(":memory:", check_same_thread=False)
        c.row_factory = sqlite3.Row
        init_schema(c)
        self.c = c

        for i, username, role in (
            (1, "webadmin", "ADMIN"),
            (2, "sapcio2", "USER"),
        ):
            c.execute(
                """
                INSERT OR IGNORE INTO auth_users(
                    id,username,display_name,password_hash,role,enabled,
                    must_change_password,created_at,updated_at,last_login_at
                ) VALUES(?,?,?,?,?,1,0,'','','')
                """,
                (i, username, username, "x", role),
            )

        # decision_*_history are lazy-created backend tables and are not part
        # of the minimal init_schema() baseline.
        ensure_decision_snapshot_history(c)
        ensure_decision_recheck_history(c)

        _ensure_multi_user_data_ownership(c)

        c.execute("DELETE FROM decision_snapshot_history_owners")
        c.execute("DELETE FROM decision_recheck_history_owners")
        c.execute("DELETE FROM decision_snapshot_history")
        c.execute("DELETE FROM decision_recheck_history")

        for sid, uid, fingerprint, action in (
            (10, 1, "a", "TOP_PICK"),
            (11, 2, "b", "WAIT"),
        ):
            c.execute(
                """
                INSERT INTO decision_snapshot_history(
                    id,market,ticker,fingerprint,snapshot_json,created_at
                ) VALUES(?, 'GPW','PZU',?,?, '2026-08-16')
                """,
                (
                    sid,
                    fingerprint,
                    json.dumps({"priority_action": action}),
                ),
            )
            c.execute(
                """
                INSERT INTO decision_snapshot_history_owners(
                    snapshot_id,user_id
                ) VALUES(?,?)
                """,
                (sid, uid),
            )

        for rid, uid, label in (
            (20, 1, "ADMIN"),
            (21, 2, "USER"),
        ):
            c.execute(
                """
                INSERT INTO decision_recheck_history(
                    id,market,ticker,action_code,action_label,changed,
                    before_json,after_json,changes_json,created_at
                ) VALUES(
                    ?, 'GPW','PZU','REFRESH',?,0,
                    '{}','{}','[]','2026-08-16'
                )
                """,
                (rid, label),
            )
            c.execute(
                """
                INSERT INTO decision_recheck_history_owners(
                    recheck_id,user_id
                ) VALUES(?,?)
                """,
                (rid, uid),
            )

        c.commit()

    def tearDown(self):
        self.c.close()

    def test_isolation(self):
        admin = build_decision_history_timeline(
            self.c,
            market="GPW",
            ticker="PZU",
            user_id=1,
        )
        user = build_decision_history_timeline(
            self.c,
            market="GPW",
            ticker="PZU",
            user_id=2,
        )

        self.assertEqual([x["id"] for x in admin["items"]], [10])
        self.assertEqual([x["id"] for x in user["items"]], [11])
        self.assertEqual([x["id"] for x in admin["rechecks"]], [20])
        self.assertEqual([x["id"] for x in user["rechecks"]], [21])

    def test_legacy_bootstrap_admin(self):
        self.c.execute(
            """
            INSERT INTO decision_snapshot_history(
                id,market,ticker,fingerprint,snapshot_json,created_at
            ) VALUES(
                30,'GPW','ABC','legacy','{}','2026-08-15'
            )
            """
        )
        self.c.commit()

        _ensure_multi_user_data_ownership(self.c)

        row = self.c.execute(
            """
            SELECT user_id
            FROM decision_snapshot_history_owners
            WHERE snapshot_id=30
            """
        ).fetchone()

        self.assertIsNotNone(row)
        self.assertEqual(row["user_id"], 1)


if __name__ == "__main__":
    unittest.main()
