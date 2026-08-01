from pathlib import Path
import tempfile
import unittest

from app.ui.backup_center_model import collect_backup_records


class BackupRecordKindTests(unittest.TestCase):
    def test_collect_marks_backup_types(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            exports = root / "exports"
            backups = root / "backup"
            exports.mkdir()
            backups.mkdir()
            (exports / "manual.inv").write_bytes(b"m")
            (backups / "auto.inv").write_bytes(b"a")

            records = collect_backup_records(
                [exports, backups],
                automatic_directory=backups,
            )

        kinds = {item.name: item.kind_label for item in records}
        self.assertEqual(kinds["manual.inv"], "Ręczny")
        self.assertEqual(kinds["auto.inv"], "Automatyczny")


if __name__ == "__main__":
    unittest.main()
