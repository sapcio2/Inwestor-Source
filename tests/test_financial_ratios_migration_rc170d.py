import sqlite3, unittest
from app.database.migrations import migrate
class FinancialRatiosMigrationRC170dTests(unittest.TestCase):
    def test_ratio_columns_and_idempotence(self):
        c=sqlite3.connect(':memory:')
        try:
            migrate(c); cols={r[1] for r in c.execute('PRAGMA table_info(financial_statements)')}
            for name in ('current_assets','current_liabilities','total_debt','cash_and_cash_equivalents','pretax_income','tax_expense'): self.assertIn(name,cols)
            migrate(c)
        finally: c.close()
if __name__ == '__main__': unittest.main()
