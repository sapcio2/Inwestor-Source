from __future__ import annotations

import subprocess
import sys
import textwrap
import unittest


class DatabaseThreadingTests(unittest.TestCase):
    def test_connection_can_be_used_by_fastapi_worker_thread(self):
        program = textwrap.dedent(
            """
            from concurrent.futures import ThreadPoolExecutor
            from pathlib import Path
            import tempfile
            from unittest.mock import patch

            from app.database.db import connect

            with tempfile.TemporaryDirectory() as directory:
                database_path = Path(directory) / "threading.db"

                with patch("app.database.db.DB_PATH", database_path):
                    connection = connect()

                try:
                    connection.execute(
                        "CREATE TABLE sample(value INTEGER NOT NULL)"
                    )
                    connection.execute(
                        "INSERT INTO sample(value) VALUES(42)"
                    )
                    connection.commit()

                    def read_value():
                        row = connection.execute(
                            "SELECT value FROM sample"
                        ).fetchone()
                        return int(row["value"])

                    with ThreadPoolExecutor(max_workers=1) as executor:
                        result = executor.submit(read_value).result(timeout=5)

                    if result != 42:
                        raise SystemExit(
                            f"Nieoczekiwana wartość: {result!r}"
                        )
                finally:
                    connection.close()
            """
        )

        result = subprocess.run(
            [sys.executable, "-c", program],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )

        self.assertEqual(
            result.returncode,
            0,
            msg=(
                "Test SQLite w procesie izolowanym nie przeszedł.\n"
                f"STDOUT:\n{result.stdout}\n"
                f"STDERR:\n{result.stderr}"
            ),
        )
