\
from __future__ import annotations

import sqlite3
import unittest

from app.api.internal import InwestorAPI


class _FakeConnection:
    def close(self):
        pass


class OwnershipBootstrapWiringRC1140cFix2Tests(unittest.TestCase):
    def test_non_sqlite_test_double_does_not_run_bootstrap(self):
        api = InwestorAPI(connection=_FakeConnection(), initialize_schema=False)
        try:
            self.assertIs(api.connection.__class__, _FakeConnection)
        finally:
            api.close()

    def test_real_sqlite_connection_runs_ownership_bootstrap(self):
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        try:
            api = InwestorAPI(connection=conn)
            tables = {
                row[0]
                for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                )
            }
            self.assertIn("investment_accounts", tables)
            api.close()
        finally:
            try:
                conn.close()
            except Exception:
                pass


if __name__ == "__main__":
    unittest.main()
