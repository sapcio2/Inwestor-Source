from __future__ import annotations

from datetime import datetime
from pathlib import Path
import os
import tempfile
import unittest

from app.ui.backup_center_model import (
    collect_backup_records,
    default_backup_filename,
    format_backup_timestamp,
)


class BackupCenterModelTests(unittest.TestCase):
    def test_default_filename_contains_timestamp(self):
        result = default_backup_filename(
            datetime(2026, 8, 1, 14, 5, 7)
        )

        self.assertEqual(
            result,
            "Inwestor_2026-08-01_14-05-07.inv",
        )

    def test_collects_only_inv_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "one.inv").write_bytes(b"1")
            (root / "two.txt").write_bytes(b"2")

            result = collect_backup_records(
                [root]
            )

        self.assertEqual(
            [item.name for item in result],
            ["one.inv"],
        )

    def test_records_are_sorted_newest_first(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            older = root / "older.inv"
            newer = root / "newer.inv"
            older.write_bytes(b"1")
            newer.write_bytes(b"2")

            os.utime(
                older,
                (1000, 1000),
            )
            os.utime(
                newer,
                (2000, 2000),
            )

            result = collect_backup_records(
                [root]
            )

        self.assertEqual(
            [item.name for item in result],
            ["newer.inv", "older.inv"],
        )

    def test_duplicate_path_is_returned_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "profile.inv").write_bytes(
                b"profile"
            )

            result = collect_backup_records(
                [root, root]
            )

        self.assertEqual(len(result), 1)

    def test_limit_is_respected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)

            for index in range(5):
                (root / f"{index}.inv").write_bytes(
                    str(index).encode()
                )

            result = collect_backup_records(
                [root],
                limit=2,
            )

        self.assertEqual(len(result), 2)

    def test_timestamp_format_is_stable(self):
        self.assertEqual(
            format_backup_timestamp(
                datetime(2026, 8, 1, 14, 5, 7)
            ),
            "2026-08-01 14:05:07",
        )


if __name__ == "__main__":
    unittest.main()
