from pathlib import Path
import unittest
class HA5bSchemaContractTests(unittest.TestCase):
    def test_grant_table_is_bootstrapped_without_schema_version_bump(self):
        text=Path("app/database/db.py").read_text()
        self.assertIn("CREATE TABLE IF NOT EXISTS home_assistant_data_grants",text)
        self.assertIn("reader_user_id INTEGER PRIMARY KEY",text)
        self.assertIn("source_user_id INTEGER NOT NULL",text)
        migrations=Path("app/database/migrations.py").read_text()
        self.assertIn("TARGET_SCHEMA_VERSION = 409", migrations)
if __name__=="__main__": unittest.main()
