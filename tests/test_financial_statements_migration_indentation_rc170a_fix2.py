import sqlite3
import unittest

from app.database.migrations import migrate


class FinancialStatementsMigrationIndentationRC170aFix2Tests(unittest.TestCase):
    def test_empty_database_creates_financial_statements_table(self):
        connection = sqlite3.connect(":memory:")
        try:
            migrate(connection)
            tables = {
                row[0]
                for row in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
            }
            self.assertIn("financial_statements", tables)
        finally:
            connection.close()

    def test_second_run_is_idempotent(self):
        connection = sqlite3.connect(":memory:")
        try:
            first = migrate(connection)
            second = migrate(connection)
            self.assertEqual(first, second)
        finally:
            connection.close()


if __name__ == "__main__":
    unittest.main()
