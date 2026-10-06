import sqlite3
import unittest

from app.database.migrations import migrate

FIELDS = (
    "accounts_receivable",
    "gross_profit",
    "property_plant_equipment",
    "depreciation",
    "sga_expense",
    "income_from_continuing_operations",
)


class BeneishDataFieldsMigrationRC170h4a1Tests(unittest.TestCase):
    def test_fresh_database_has_all_fields(self):
        c = sqlite3.connect(":memory:")
        try:
            self.assertEqual(migrate(c), 409)
            columns = {row[1] for row in c.execute("PRAGMA table_info(financial_statements)")}
            for field in FIELDS:
                self.assertIn(field, columns)
        finally:
            c.close()

    def test_migration_is_idempotent(self):
        c = sqlite3.connect(":memory:")
        try:
            self.assertEqual(migrate(c), 409)
            self.assertEqual(migrate(c), 409)
            columns = [row[1] for row in c.execute("PRAGMA table_info(financial_statements)")]
            for field in FIELDS:
                self.assertEqual(columns.count(field), 1)
        finally:
            c.close()


if __name__ == "__main__":
    unittest.main()
