from __future__ import annotations

import sqlite3
import unittest

from app.backend.decision_recheck_history import ensure_decision_recheck_history
from app.backend.decision_snapshot_history import ensure_decision_snapshot_history
from app.database.db import init_schema
from app.database.migrations import _ensure_multi_user_data_ownership


class OwnershipBootstrapHardIsolationRC1140hFix4Tests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:", check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        init_schema(self.conn)

        self.conn.execute(
            """INSERT OR IGNORE INTO auth_users(
                id,username,display_name,password_hash,role,enabled,
                must_change_password,created_at,updated_at,last_login_at
            ) VALUES(1,'webadmin','Admin','x','ADMIN',1,0,'','','')"""
        )
        self.conn.execute(
            """INSERT OR IGNORE INTO auth_users(
                id,username,display_name,password_hash,role,enabled,
                must_change_password,created_at,updated_at,last_login_at
            ) VALUES(2,'sapcio2','Sapcio2','x','USER',1,0,'','','')"""
        )

        ensure_decision_snapshot_history(self.conn)
        ensure_decision_recheck_history(self.conn)
        _ensure_multi_user_data_ownership(self.conn)

        self.conn.execute("DELETE FROM scanner_run_owners")
        self.conn.execute("DELETE FROM decision_snapshot_history_owners")
        self.conn.execute("DELETE FROM decision_recheck_history_owners")
        self.conn.execute("DELETE FROM scanner_runs")
        self.conn.execute("DELETE FROM decision_snapshot_history")
        self.conn.execute("DELETE FROM decision_recheck_history")
        self.conn.commit()

    def tearDown(self):
        self.conn.close()

    def _owners(self, table, id_column, record_id):
        rows = self.conn.execute(
            f"""
            SELECT user_id
            FROM {table}
            WHERE {id_column}=?
            ORDER BY user_id
            """,
            (record_id,),
        ).fetchall()
        return [int(row["user_id"]) for row in rows]

    def test_user_owned_scanner_run_never_gains_admin_on_rebootstrap(self):
        cur = self.conn.execute(
            """INSERT INTO scanner_runs(
                scan_time,period,instrument_count,success_count,failed_count
            ) VALUES('2026-08-16T10:03:17','1y',10,10,0)"""
        )
        run_id = int(cur.lastrowid)
        self.conn.execute(
            """INSERT INTO scanner_run_owners(scanner_run_id,user_id)
               VALUES(?,2)""",
            (run_id,),
        )
        self.conn.commit()

        _ensure_multi_user_data_ownership(self.conn)
        _ensure_multi_user_data_ownership(self.conn)

        self.assertEqual(
            self._owners("scanner_run_owners", "scanner_run_id", run_id),
            [2],
        )

    def test_user_owned_decision_records_never_gain_admin(self):
        self.conn.execute(
            """INSERT INTO decision_snapshot_history(
                id,market,ticker,fingerprint,snapshot_json,created_at
            ) VALUES(
                101,'GPW','PZU','user-fp','{}','2026-08-16T10:00:00'
            )"""
        )
        self.conn.execute(
            """INSERT INTO decision_snapshot_history_owners(
                snapshot_id,user_id
            ) VALUES(101,2)"""
        )

        self.conn.execute(
            """INSERT INTO decision_recheck_history(
                id,market,ticker,action_code,action_label,changed,
                before_json,after_json,changes_json,created_at
            ) VALUES(
                201,'GPW','PZU','REFRESH','User refresh',0,
                '{}','{}','[]','2026-08-16T10:01:00'
            )"""
        )
        self.conn.execute(
            """INSERT INTO decision_recheck_history_owners(
                recheck_id,user_id
            ) VALUES(201,2)"""
        )
        self.conn.commit()

        _ensure_multi_user_data_ownership(self.conn)
        _ensure_multi_user_data_ownership(self.conn)

        self.assertEqual(
            self._owners(
                "decision_snapshot_history_owners",
                "snapshot_id",
                101,
            ),
            [2],
        )
        self.assertEqual(
            self._owners(
                "decision_recheck_history_owners",
                "recheck_id",
                201,
            ),
            [2],
        )

    def test_true_legacy_unowned_records_are_assigned_to_admin(self):
        cur = self.conn.execute(
            """INSERT INTO scanner_runs(
                scan_time,period,instrument_count,success_count,failed_count
            ) VALUES('2026-08-15T09:00:00','1y',5,5,0)"""
        )
        legacy_run_id = int(cur.lastrowid)

        self.conn.execute(
            """INSERT INTO decision_snapshot_history(
                id,market,ticker,fingerprint,snapshot_json,created_at
            ) VALUES(
                102,'GPW','ABC','legacy-fp','{}','2026-08-15T09:00:00'
            )"""
        )
        self.conn.execute(
            """INSERT INTO decision_recheck_history(
                id,market,ticker,action_code,action_label,changed,
                before_json,after_json,changes_json,created_at
            ) VALUES(
                202,'GPW','ABC','REFRESH','Legacy refresh',0,
                '{}','{}','[]','2026-08-15T09:01:00'
            )"""
        )
        self.conn.commit()

        _ensure_multi_user_data_ownership(self.conn)

        self.assertEqual(
            self._owners(
                "scanner_run_owners",
                "scanner_run_id",
                legacy_run_id,
            ),
            [1],
        )
        self.assertEqual(
            self._owners(
                "decision_snapshot_history_owners",
                "snapshot_id",
                102,
            ),
            [1],
        )
        self.assertEqual(
            self._owners(
                "decision_recheck_history_owners",
                "recheck_id",
                202,
            ),
            [1],
        )


if __name__ == "__main__":
    unittest.main()
