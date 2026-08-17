from __future__ import annotations

import sqlite3
import unittest
from unittest.mock import Mock, patch

from app.api.internal import InwestorAPI
from app.backend import application as application_module
from app.backend import startup_automation


class SQLiteStartupConcurrencyRC1130cFix1Tests(unittest.TestCase):
    def test_inwestor_api_can_skip_schema_init_for_runtime_requests(self):
        connection = sqlite3.connect(":memory:")
        connection.row_factory = sqlite3.Row
        try:
            with patch("app.api.internal.init_schema") as init_schema:
                api = InwestorAPI(connection=connection, initialize_schema=False)
            init_schema.assert_not_called()
            api.close()
        finally:
            connection.close()

    def test_default_inwestor_api_still_initializes_schema(self):
        connection = sqlite3.connect(":memory:")
        connection.row_factory = sqlite3.Row
        try:
            with patch("app.api.internal.init_schema") as init_schema:
                api = InwestorAPI(connection=connection)
            init_schema.assert_called_once_with(connection)
            api.close()
        finally:
            connection.close()

    def test_startup_worker_no_longer_initializes_schema(self):
        connection = Mock()
        with patch.object(startup_automation, "connect", return_value=connection), \
             patch.object(startup_automation, "automation_run_full_update", return_value={"status": "SUCCESS"}) as run:
            result = startup_automation.run_startup_full_update()
        self.assertEqual(result["status"], "SUCCESS")
        run.assert_called_once_with(connection)
        connection.close.assert_called_once_with()

    def test_runtime_request_factory_skips_schema_init(self):
        factory = application_module._runtime_api_factory(InwestorAPI)
        with patch("app.backend.application.InwestorAPI") as api_cls:
            api_cls.return_value = Mock()
            factory()
        api_cls.assert_called_once_with(
            initialize_schema=False,
            initialize_ownership=False,
        )


if __name__ == "__main__":
    unittest.main()
